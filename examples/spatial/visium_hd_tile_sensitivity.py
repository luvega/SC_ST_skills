"""Compare nearest-nucleus expansion on paired Visium HD H&E crops."""
import argparse
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import numpy as np
from scipy import ndimage, sparse

from visium_hd_bin_to_cell import BIN_DIR, Counts, aggregate, crop_positions, mapping_for, read_counts, write_tsv


RADII = (0, 2, 4, 8)
MODES = ("core", "context_trim", "context")
REGIONS = ("all", "edge", "interior")
SUMMARY_HEADER = (
    "tile", "mode", "radius_um", "region", "n_bins", "input_umi", "assigned_bins", "assigned_umi",
    "unassigned_umi", "n_matrix_columns", "n_count_positive_cells", "sr_in_cell_bins", "sr_in_cell_umi",
    "sr_in_nucleus_bins", "sr_in_nucleus_umi", "sr_cell_jaccard", "sr_nucleus_jaccard",
)
TRANSITION_HEADER = (
    "tile", "radius_um", "comparison", "region", "n_bins", "input_umi",
    "gain_bins", "gain_umi", "loss_bins", "loss_umi", "both_bins", "both_umi",
    "neither_bins", "neither_umi", "changed_identity_bins", "changed_identity_umi",
)


def read_masks(spec, directory, resize, pitch):
    core, context = spec["core_xyxy"], spec["context_xyxy"]
    for box in (core, context):
        if len(box) != 4 or any(type(value) is not int for value in box):
            raise ValueError("Crop coordinates must be four integer hires pixel edges.")
        left, top, right, bottom = box
        if not (0 <= left < right and 0 <= top < bottom):
            raise ValueError("Crop bounds must be nonnegative and have positive width and height.")
    l, t, r, b = core
    cl, ct, cr, cb = context
    margins = (l - cl, t - ct, cr - r, cb - b)
    if min(margins) * pitch < max(RADII):
        raise ValueError("Context must cover the full maximum radius on every side of the core.")
    masks = []
    for box, name in zip((core, context), ("core_mask", "context_mask"), strict=True):
        mask = np.load(directory / spec[name], allow_pickle=False)
        if (mask.shape != ((box[3] - box[1]) * resize, (box[2] - box[0]) * resize)
                or not np.issubdtype(mask.dtype, np.integer) or mask.min() < 0):
            raise ValueError(f"Misaligned or invalid label mask: {spec[name]}")
        masks.append(mask)
    context_core = (slice((t - ct) * resize, (b - ct) * resize),
                    slice((l - cl) * resize, (r - cl) * resize))
    return masks[0], masks[1][context_core], masks[1], context_core


def labels_at_radii(mask, region, rows, cols, spacing):
    if not np.any(mask):
        return np.zeros((len(RADII), len(rows)), dtype=np.int64)
    # One Euclidean distance map per mask; all four radii sample those same nearest seeds.
    distance, nearest = ndimage.distance_transform_edt(mask == 0, sampling=spacing, return_indices=True)
    bins = tuple(axis[region][rows, cols] for axis in nearest)
    return np.where(distance[region][rows, cols] <= np.asarray(RADII)[:, None], mask[bins], 0)


def count_and_save(raw, keep, names, labels, ids, path):
    barcodes = set(names[keep])
    assignment = {barcode: label for barcode, label in zip(names[keep], labels[keep], strict=True) if label}
    matrix = aggregate(raw, assignment, ids)
    active = barcode_membership(raw.barcodes, barcodes)
    selected = barcode_membership(raw.barcodes, assignment)
    assigned = raw.matrix[:, selected].sum(axis=1).A1
    unassigned = raw.matrix[:, active & ~selected].sum(axis=1).A1
    original = raw.matrix[:, active].sum(axis=1).A1
    if (not np.array_equal(matrix.sum(axis=1).A1, assigned)
            or not np.array_equal(assigned + unassigned, original)
            or not np.issubdtype(matrix.dtype, np.integer) or np.any(matrix.data < 0)):
        raise ValueError("Per-feature raw count conservation failed.")
    if path is not None:
        sparse.save_npz(path, matrix)
    return matrix.shape[1], int(np.count_nonzero(matrix.getnnz(axis=0)))


def barcode_membership(barcodes, keys):
    return np.fromiter((barcode in keys for barcode in barcodes), dtype=bool, count=len(barcodes))


def summed(mask, umi):
    return int(mask.sum()), int(umi[mask].sum())


def jaccard(first, second):
    union = (first | second).sum()
    return float((first & second).sum() / union) if union else None


def analyze(tile, masks, bins, raw, vendor, stage, scale, pitch):
    tile_id, core = tile["id"], tile["core_xyxy"]
    l, t, r, b = core
    names, x, y, cols, rows, _ = map(np.asarray, zip(*bins, strict=True))
    full = np.ones(len(names), dtype=bool)
    hx, hy = x * scale + 0.5, y * scale + 0.5
    edge_distance = pitch * np.minimum.reduce((hx - l, r - hx, hy - t, b - hy))
    edge = edge_distance <= max(RADII)
    regions = dict(zip(REGIONS, (full, edge, ~edge), strict=True))
    totals = dict(zip(raw.barcodes, raw.matrix.sum(axis=0).A1, strict=True))
    umi = np.array([totals.get(bc, 0) for bc in names], dtype=np.int64)
    sr_id, sr_nucleus, sr_cell = map(np.asarray, zip(*(vendor[bc] for bc in names), strict=True))
    native, trimmed, context, slice_to_core = masks
    spacing = pitch / (native.shape[0] / (b - t))
    slices = (np.s_[:, :], np.s_[:, :], slice_to_core)
    groups = {mode: labels_at_radii(mask, area, rows, cols, spacing)
              for mode, mask, area in zip(MODES, (native, trimmed, context), slices, strict=True)}
    if not np.array_equal(groups["context_trim"][0], groups["context"][0]):
        raise ValueError("Same-mask comparisons disagree at 0 µm; check pixel alignment.")
    if np.any((groups["context_trim"] > 0) & (groups["context"] == 0)):
        raise ValueError("Adding context dropped an assigned bin in the same-mask comparison.")
    if np.any(groups["context_trim"][:, ~edge] != groups["context"][:, ~edge]):
        raise ValueError("Outside-core nuclei unexpectedly changed a bin beyond the maximum-radius band.")

    folder = stage / tile_id
    folder.mkdir()
    summary, transitions = [], []
    for mode, result in groups.items():
        # Keep a fixed axis within a mode, including labels with only zero-count bins.
        ids = np.unique(result[result > 0]).tolist()
        write_tsv(folder / f"{mode}_labels.tsv", ("label",), ((label,) for label in ids))
        if np.any((result[:-1] > 0) & (result[1:] != result[:-1])):
            raise ValueError(f"Radius changed the nearest label for an already assigned bin: {tile_id}/{mode}")
        for radius, labels in zip(RADII, result, strict=True):
            for region, keep in regions.items():
                path = folder / f"{mode}_r{radius}.npz" if region == "all" else None
                n_columns, n_positive = count_and_save(raw, keep, names, labels, ids, path)
                hit, a_umi = summed(keep & (labels > 0), umi)
                all_bins, all_umi = summed(keep, umi)
                summary.append((tile_id, mode, radius, region, all_bins, all_umi, hit, a_umi, all_umi - a_umi,
                                n_columns, n_positive, *summed(keep & sr_cell, umi), *summed(keep & sr_nucleus, umi),
                                jaccard(labels[keep] > 0, sr_cell[keep]), jaccard(labels[keep] > 0, sr_nucleus[keep])))

    for route, member in (("sr_nucleus", sr_nucleus), ("sr_cell", sr_cell)):
        if any(not cell for cell in sr_id[member]):
            raise ValueError("Assigned Space Ranger bins lack a cell ID.")
        has_id = np.asarray([cell if inside else 0 for cell, inside in zip(sr_id, member, strict=True)], dtype=object)
        ids = sorted(set(sr_id[member]))
        count_and_save(raw, full, names, has_id, ids, folder / f"{route}.npz")
        write_tsv(folder / f"{route}_labels.tsv", ("cell_id",), ((cell,) for cell in ids))

    for comparison, left, right, same_id in (
        ("core_to_context_trim", groups["core"], groups["context_trim"], False),
        ("context_trim_to_context", groups["context_trim"], groups["context"], True),
    ):
        for radius, before, after in zip(RADII, left, right, strict=True):
            p, q = before > 0, after > 0
            for region, keep in regions.items():
                events = (~p & q, p & ~q, p & q, ~p & ~q)
                metrics = [value for event in events for value in summed(keep & event, umi)]
                changes = summed(keep & p & q & (before != after), umi) if same_id else (None, None)
                transitions.append((tile_id, radius, comparison, region, *summed(keep, umi), *metrics, *changes))

    write_tsv(folder / "bins.tsv",
              ("barcode", "x_fullres", "y_fullres", "edge_distance_um", "region", "raw_umi",
               "sr_cell", "sr_in_nucleus", "sr_in_cell",
               *(f"{mode}_r{radius}" for mode in MODES for radius in RADII)),
              zip(names, x, y, edge_distance, np.where(edge, "edge", "interior"), umi, sr_id,
                  sr_nucleus.astype(int), sr_cell.astype(int), *np.concatenate(list(groups.values())), strict=True))
    return summary, transitions


def run(outs, specification, output):
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    config = json.loads(specification.read_text(encoding="utf-8"))
    source = outs / BIN_DIR
    factors = json.loads((source / "spatial/scalefactors_json.json").read_text(encoding="utf-8"))
    scale, mpp = (float(factors[key]) for key in ("tissue_hires_scalef", "microns_per_pixel"))
    if not (factors["bin_size_um"] == 2 and np.isfinite(scale) and np.isfinite(mpp) and min(scale, mpp) > 0):
        raise ValueError("Expected positive pixel scale for Space Ranger 2 µm output.")
    pitch, resize = mpp / scale, config["upsample"]
    tiles = config["tiles"]
    if (type(resize) is not int or resize < 1 or not tiles
            or any(not re.fullmatch(r"[A-Za-z0-9_-]+", item["id"]) for item in tiles)
            or len({tile["id"] for tile in tiles}) != len(tiles)):
        raise ValueError("Expected unique safe tile IDs and a positive integer resize factor.")

    selected, seen, inputs = set(), set(), []
    for tile in tiles:
        masks = read_masks(tile, specification.parent, resize, pitch)
        # ponytail: reuse the existing Parquet scan for each pilot tile; scan once for a larger tile grid.
        positions, _, _ = crop_positions(source / "spatial/tissue_positions.parquet",
                                         tile["core_xyxy"], masks[0].shape, scale)
        crop = {row[0] for row in positions}
        if seen & crop:
            raise ValueError("Overlapping tile cores would count some bin barcodes twice.")
        seen.update(crop)
        bins = [row for row in positions if row[-1]]
        if not bins:
            raise ValueError(f"No in-tissue 2 µm bins in tile {tile['id']}.")
        selected.update(row[0] for row in bins)
        inputs.append((tile, masks, bins))

    raw = read_counts(source / "raw_feature_bc_matrix.h5", crop_barcodes=seen)
    vendor = mapping_for(outs / "barcode_mappings.parquet", selected)
    summaries, transitions = [], []
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "sweep"
        stage.mkdir()
        write_tsv(stage / "features.tsv", ("feature_id", "name", "feature_type"), raw.features)
        for tile, masks, bins in inputs:
            cells = barcode_membership(raw.barcodes, {row[0] for row in bins})
            tile_raw = Counts(raw.matrix[:, cells], raw.barcodes[cells], raw.features)
            metrics, changes = analyze(tile, masks, bins, tile_raw, vendor, stage, scale, pitch)
            summaries.extend(metrics)
            transitions.extend(changes)
        write_tsv(stage / "radius_summary.tsv", SUMMARY_HEADER, summaries)
        write_tsv(stage / "edge_transitions.tsv", TRANSITION_HEADER, transitions)
        result = {"tiles": [{"id": item["id"], "core_xyxy": item["core_xyxy"],
                             "context_xyxy": item["context_xyxy"]} for item in tiles],
                  "radii_um": RADII, "edge_band_um": max(RADII), "upsample": resize, "hires_um_per_pixel": pitch,
                  "in_tissue_bins": len(selected),
                  "input_umi": int(raw.matrix[:, barcode_membership(raw.barcodes, selected)].sum()),
                  "checks": {"paired_zero_radius_same_mask": True, "disjoint_barcode_sets": True,
                             "per_feature_raw_count_conservation": True, "pure_edge_changes_limited_to_band": True}}
        (stage / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outs", required=True, type=Path, help="Space Ranger outs with raw 2 µm counts")
    parser.add_argument("--tiles", required=True, type=Path, help="JSON with paired core/context crop boxes and label-mask paths")
    parser.add_argument("--outdir", required=True, type=Path, help="New directory for TSVs and sparse matrices")
    args = parser.parse_args()
    try:
        result = run(args.outs, args.tiles, args.outdir)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
