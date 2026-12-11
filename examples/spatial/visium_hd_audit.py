"""Audit a whole-slice 2 µm bin assignment against matched Space Ranger output."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
from platform import python_version
from tempfile import TemporaryDirectory

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from scipy import sparse

from visium_hd_bin_to_cell import (
    BIN_DIR, aggregate, binary_overlap, compare_vendor, feature_keys, mapping_for, read_counts, unique, write_tsv,
)


LABELS = ("cell_id", "nucleus_id", "premerge_cell_id", "unstitched_cell_id")
XY = ("x_fullres", "y_fullres")
POSITIONS = ("pxl_col_in_fullres", "pxl_row_in_fullres")


def same_tissue_bins(assignments, positions):
    names = assignments["barcode"].to_pylist()
    unique(names, "assignment barcodes")
    if not names or len(names) != positions.num_rows or any(
        not isinstance(name, str) or not name.startswith("s_002um_") for name in names
    ):
        raise ValueError("Expected one assignment row per native in-tissue 2 µm bin.")
    order = pc.index_in(assignments["barcode"], value_set=positions["barcode"])
    if order.null_count:
        raise ValueError("Assignment barcodes differ from in-tissue positions.")
    for observed, official in zip(XY, POSITIONS, strict=True):
        left = assignments[observed]
        right = pc.take(positions[official], order)
        if not np.isfinite(left.to_numpy()).all() or not left.equals(right):
            raise ValueError(f"Assignment coordinates differ from positions: {observed}.")
    if any(
        assignments[name].null_count or not pa.types.is_integer(assignments[name].type)
        or np.any(assignments[name].to_numpy() < 0)
        for name in LABELS
    ):
        raise ValueError("Expected a nonnegative integer label or zero on every row.")
    owner, inside = assignments["tile"], assignments["inside_image"]
    if owner.null_count or inside.null_count or not pa.types.is_boolean(inside.type):
        raise ValueError("Expected a tile owner and image coverage flag on every row.")
    covered = inside.to_numpy()
    if not np.array_equal(covered, np.asarray([bool(value) for value in owner.to_pylist()])):
        raise ValueError("All and only in-image positions must have a canonical tile owner.")
    if any(np.any(assignments[name].to_numpy()[~covered]) for name in LABELS):
        raise ValueError("Outside-image positions must have zero predicted labels.")
    return names


def canonical_labels(before, after):
    pairs = np.unique(np.column_stack((before, after)), axis=0)
    if np.any((pairs[:, 0] > 0) != (pairs[:, 1] > 0)) or np.any(np.diff(pairs[:, 0]) == 0):
        raise ValueError("Relabeling must leave background intact and map each preliminary ID to one stitched ID.")
    return dict(pairs)


def count_matrix(raw, assignment, selection):
    """Aggregate by sparse projection and check independently using raw CSC entries."""
    ids = sorted(set(assignment.values()))
    matrix = aggregate(raw, assignment, ids)
    presence = dict(zip(ids, range(len(ids)), strict=True))
    columns = np.fromiter((presence.get(assignment.get(name), -1) for name in raw.barcodes), dtype=np.int64)
    entries = np.repeat(columns, np.diff(raw.matrix.indptr))
    genes = raw.matrix.indices
    data = raw.matrix.data
    assigned = entries >= 0
    tissue = np.repeat(selection, np.diff(raw.matrix.indptr))
    if np.any(assigned & ~tissue):
        raise ValueError("Count assignment extends outside the declared tissue scope.")
    direct = sparse.coo_matrix((data[assigned], (genes[assigned], entries[assigned])), shape=matrix.shape).tocsr()
    if (matrix != direct).nnz:
        raise ValueError("Projection and direct independent reconstruction disagree.")
    input_by_gene = np.zeros(matrix.shape[0], dtype=np.int64)
    unassigned_by_gene = np.zeros_like(input_by_gene)
    np.add.at(input_by_gene, genes[tissue], data[tissue])
    omitted = tissue & ~assigned
    np.add.at(unassigned_by_gene, genes[omitted], data[omitted])
    assigned_by_gene = np.asarray(matrix.sum(axis=1)).ravel()
    if not np.array_equal(assigned_by_gene + unassigned_by_gene, input_by_gene):
        raise ValueError("Assigned plus unassigned counts failed per-feature conservation.")
    return ids, matrix, (input_by_gene, assigned_by_gene, unassigned_by_gene)


def points_summary(bins, selection):
    umi = bins["raw_umi"].to_numpy()[selection]
    vendor_nucleus = bins["sr_in_nucleus"].to_numpy()[selection]
    vendor_cell = bins["sr_in_cell"].to_numpy()[selection]
    indicators = {
        "stitched": bins["cell_id"].to_numpy()[selection] > 0,
        "unstitched": bins["unstitched_cell_id"].to_numpy()[selection] > 0,
        "space_ranger": vendor_cell,
    }
    overlaps = {}
    for key, first, second in (
        ("cell_overlap", indicators["stitched"], vendor_cell),
        ("nucleus_overlap", bins["nucleus_id"].to_numpy()[selection] > 0, vendor_nucleus),
        ("unstitched_cell_overlap", indicators["unstitched"], vendor_cell),
    ):
        cases = binary_overlap(first, second)
        union = len(umi) - cases["neither"]
        overlaps[key] = {**cases, "jaccard": cases["both"] / union if union else None}
    return {
        "bins": len(umi),
        "nonzero_bins": int(np.count_nonzero(umi)),
        "input_umi": int(umi.sum()),
        **{f"{method}_assigned_bins": int(mask.sum()) for method, mask in indicators.items()},
        **{f"{method}_assigned_umi": int(umi[mask].sum()) for method, mask in indicators.items()},
        "stitched_only_vs_unstitched_bins": int((indicators["stitched"] & ~indicators["unstitched"]).sum()),
        "unstitched_only_vs_stitched_bins": int((indicators["unstitched"] & ~indicators["stitched"]).sum()),
        **overlaps,
    }


def cross_core(bins, covered, near_seam):
    tile = bins["tile"].to_pylist()
    observed = bins["raw_umi"].to_numpy() > 0
    result = {}
    for key, column in (
        ("stitched", "cell_id"), ("premerge", "premerge_cell_id"),
        ("unstitched", "unstitched_cell_id"), ("space_ranger", "sr_cell_id"),
    ):
        labels = bins[column].to_pylist()
        result[key] = {}
        for suffix, mask in (
            ("", covered), ("_within_seam_band", near_seam),
            ("_nonzero", covered & observed), ("_nonzero_within_seam_band", observed & near_seam),
        ):
            first_owner = {}
            multiple = set()
            for index in np.flatnonzero(mask):
                cell, owner = labels[index], tile[index]
                if cell and first_owner.setdefault(cell, owner) != owner:
                    multiple.add(cell)
            result[key][f"with_bins{suffix}"] = len(first_owner)
            result[key][f"owners_gt1{suffix}"] = len(multiple)
    return result


def run(outs, assignment_path, output, seam_um):
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    if not np.isfinite(seam_um) or seam_um <= 0:
        raise ValueError("Use a positive, finite seam distance in µm.")
    source = outs / BIN_DIR
    tissue_path = source / "spatial/tissue_positions.parquet"
    tissue = pq.read_table(tissue_path, columns=["barcode", *POSITIONS], filters=[("in_tissue", "=", 1)])
    assignments = pq.read_table(
        assignment_path, columns=["barcode", *LABELS, *XY, "seam_distance_um", "tile", "inside_image"]
    )
    names = same_tissue_bins(assignments, tissue)
    canonical = canonical_labels(assignments["premerge_cell_id"].to_numpy(), assignments["cell_id"].to_numpy())
    covered = assignments["inside_image"].to_numpy()
    seam_distance = assignments["seam_distance_um"].to_numpy()
    if np.any(np.isnan(seam_distance[covered]) | (seam_distance[covered] < 0)):
        raise ValueError("In-image distances must be nonnegative, or infinity when there is no seam.")
    near_seam = covered & (seam_distance <= seam_um)
    barcodes = set(names)
    raw = read_counts(source / "raw_feature_bc_matrix.h5", crop_barcodes=barcodes)
    filtered = read_counts(source / "filtered_feature_bc_matrix.h5")
    vendor = mapping_for(outs / "barcode_mappings.parquet", barcodes | set(raw.barcodes))
    sr_cells = {name: cell for name, (cell, _, inside) in vendor.items() if inside}
    raw_by_bin = dict(zip(raw.barcodes, np.asarray(raw.matrix.sum(axis=0)).ravel(), strict=True))
    bins = assignments.append_column("sr_cell_id", pa.array([sr_cells.get(name, "") for name in names]))
    bins = bins.append_column("sr_in_cell", pa.array([vendor[name][2] for name in names]))
    bins = bins.append_column("sr_in_nucleus", pa.array([vendor[name][1] for name in names]))
    bins = bins.append_column("raw_umi", pa.array([raw_by_bin.get(name, 0) for name in names], type=pa.int64()))
    bins = bins.append_column("region", pa.array(np.where(covered, np.where(near_seam, "seam", "interior"),
                                                       "outside_image")))

    selection = np.fromiter((name in barcodes for name in raw.barcodes), dtype=bool)
    filtered_compare = compare_vendor(raw, {name: name for name in names}, filtered)
    if barcodes != set(filtered.barcodes) or filtered_compare["different_gene_cell_entries"]:
        raise ValueError("Raw in-tissue counts and the official filtered 2 µm matrix differ.")

    comparison = {}
    for scope in ("raw", "filtered"):
        official = read_counts(outs / f"segmented_outputs/{scope}_feature_cell_matrix.h5")
        comparison[scope] = {"shape": official.matrix.shape, "umi": int(official.matrix.sum()),
                             **compare_vendor(raw, sr_cells, official)}
    regions = {
        name: points_summary(bins, subset) for name, subset in (
            ("all", covered), ("seam", near_seam), ("interior", covered & ~near_seam),
            ("outside_image", ~covered),
        )
    }
    summary = {
        "environment": {"python": python_version(),
                        **{name: version(name) for name in ("numpy", "scipy", "h5py", "pyarrow")}},
        "scope": {
            "all_positions": pq.ParquetFile(tissue_path).metadata.num_rows,
            "in_tissue_bins": len(bins),
            "in_tissue_barcodes_unique_and_exact": True,
            "inside_image_in_tissue_bins": int(covered.sum()),
            "outside_image_in_tissue_bins": int((~covered).sum()),
            "outside_tissue_positions": pq.ParquetFile(tissue_path).metadata.num_rows - len(bins),
            "raw_h5_total_umi": int(raw.matrix.sum()),
            "raw_h5_outside_tissue_umi": int(raw.matrix[:, ~selection].sum()),
            "filtered_2um_reconstruction": filtered_compare,
        },
        "seam_um": seam_um,
        "regions": regions,
        "cross_core_cells": cross_core(bins, covered, near_seam),
        "vendor_reconstruction_from_slide_wide_raw_bins": comparison,
        "relabeling": {
            "preliminary_nonzero_labels": len([label for label in canonical if label > 0]),
            "canonical_nonzero_labels": len({label for label in canonical.values() if label > 0}),
            "preserves_assigned_bin_footprint": True,
        },
        "matrices": {},
    }
    labels = {
        "stitched": {name: int(cell) for name, cell in zip(names, bins["cell_id"].to_numpy(), strict=True) if cell},
        "premerge": {name: int(cell) for name, cell in zip(names, bins["premerge_cell_id"].to_numpy(), strict=True) if cell},
        "unstitched": {name: int(cell) for name, cell in zip(names, bins["unstitched_cell_id"].to_numpy(), strict=True) if cell},
        "space_ranger": {name: sr_cells[name] for name in names if name in sr_cells},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "audit"
        stage.mkdir()
        pq.write_table(bins, stage / "bins.parquet")
        write_tsv(stage / "features.tsv", ("feature_id", "name", "feature_type"), raw.features)
        columns = []
        products = {}
        for method, label in labels.items():
            ids, matrix, (inputs, assigned, omitted) = count_matrix(raw, label, selection)
            products[method] = (ids, matrix)
            sparse.save_npz(stage / f"{method}.npz", matrix)
            write_tsv(stage / f"{method}_cells.tsv", ("cell_id",), ((cell,) for cell in ids))
            columns.append((assigned, omitted))
            summary["matrices"][method] = {
                "shape": matrix.shape, "assigned_umi": int(assigned.sum()), "unassigned_umi": int(omitted.sum()),
                "nonzero_cells": int(np.count_nonzero(matrix.getnnz(axis=0))),
                "independent_matrix_reconstruction_exact": True, "per_feature_conservation_exact": True,
            }
        preliminary_ids, preliminary = products["premerge"]
        final_ids, final = products["stitched"]
        final_index = {cell: index for index, cell in enumerate(final_ids)}
        target_columns = np.fromiter((final_index[canonical[cell]] for cell in preliminary_ids), dtype=np.int64)
        projection = sparse.csr_matrix(
            (np.ones(len(target_columns), dtype=np.int64), (np.arange(len(target_columns)), target_columns)),
            shape=(len(target_columns), len(final_ids)),
        )
        if (preliminary @ projection != final).nnz:
            raise ValueError("Merging preliminary count columns did not reproduce the stitched matrix.")
        summary["relabeling"]["merging_preliminary_counts_reproduces_stitched_matrix_exactly"] = True
        keys = feature_keys(raw.features)
        full_raw = np.asarray(raw.matrix.sum(axis=1)).ravel()
        raw_outside_tissue = np.asarray(raw.matrix[:, ~selection].sum(axis=1)).ravel()
        if not np.array_equal(full_raw, inputs + raw_outside_tissue):
            raise ValueError("Full raw matrix failed tissue versus outside-tissue conservation.")
        summary["scope"]["full_raw_per_feature_equals_tissue_plus_outside_tissue"] = True
        header = ["feature_id", "feature_type", "raw_umi", "outside_tissue_umi", "input_umi"]
        for name in labels:
            header.extend((f"{name}_assigned_umi", f"{name}_unassigned_umi"))
        write_tsv(stage / "feature_conservation.tsv", header,
                  ((key[0], key[1], *values) for key, *values in zip(
                      keys, full_raw, raw_outside_tissue, inputs,
                      *(array for pair in columns for array in pair), strict=True
                  )))
        (stage / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        stage.rename(output)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outs", type=Path, required=True, help="Space Ranger outs directory")
    parser.add_argument("--assignments", type=Path, required=True, help="Whole-slice assignment parquet")
    parser.add_argument("--outdir", type=Path, required=True, help="New directory for matrices and audit tables")
    parser.add_argument("--seam-um", type=float, default=8, help="Distance from an internal tile border")
    args = parser.parse_args()
    print(json.dumps(run(args.outs, args.assignments, args.outdir, args.seam_um), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
