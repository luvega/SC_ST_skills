"""Map native Visium HD 2 µm bin centers to a StarDist H&E crop and sum raw counts."""

import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import h5py
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from scipy import ndimage, sparse


BIN_DIR = Path("binned_outputs/square_002um")
POSITIONS = ("barcode", "in_tissue", "pxl_col_in_fullres", "pxl_row_in_fullres")
MAPPING = ("square_002um", "cell_id", "in_nucleus", "in_cell")


@dataclass
class Counts:
    matrix: sparse.csc_matrix
    barcodes: np.ndarray
    features: list


def unique(items, label):
    if len(set(items)) != len(items):
        raise ValueError(f"Duplicate {label}.")


def read_counts(path, *, crop_barcodes=None):
    with h5py.File(path) as handle:
        matrix = handle["matrix"]
        barcodes = matrix["barcodes"].asstr()
        indptr = matrix["indptr"][:]
        height, width = map(int, matrix["shape"][:])
        data, indices = matrix["data"][:], matrix["indices"][:]
        if (barcodes.shape != (width,) or indptr.shape != (width + 1,) or
                indptr[0] != 0 or indptr[-1] != len(data) or len(data) != len(indices) or
                np.any(indptr[1:] < indptr[:-1]) or
                not np.issubdtype(data.dtype, np.integer) or np.any(data < 0)):
            raise ValueError(f"Invalid raw 10x HDF5 count matrix: {path}")
        if crop_barcodes is not None:
            # ponytail: scan IDs in chunks and retain only crop matches and active columns.
            active = np.flatnonzero(np.diff(indptr))
            step = 262144
            needed = pa.array(list(crop_barcodes), type=pa.string())
            matches = []
            parts = []
            for start in range(0, width, step):
                ids = barcodes[start:start + step]
                names = pa.array(ids, type=pa.string())
                matches.extend(names.filter(pc.is_in(names, value_set=needed)).to_pylist())
                offsets = active[slice(*np.searchsorted(active, [start, start + step]))] - start
                if offsets.size:
                    parts.append(ids[offsets])
            unique(matches, "crop barcodes in the raw HDF5")
            if crop_barcodes != set(matches):
                raise ValueError("Some crop bin barcodes are absent from the raw 2 µm HDF5 matrix.")
            barcodes = np.concatenate(parts) if parts else np.array([], dtype=str)
            indptr = np.r_[indptr[active], indptr[-1]]
        else:
            barcodes = barcodes[:]
        features = list(zip(*(matrix[f"features/{field}"].asstr()[:] for field in ("id", "name", "feature_type")), strict=True))
    keys = feature_keys(features)
    unique(keys, "feature ID and type pairs")
    unique(barcodes, "barcodes")
    if height != len(features) or np.any(indices < 0) or np.any(indices >= height):
        raise ValueError(f"Invalid feature axis: {path}")
    values = sparse.csc_matrix((data.astype(np.int64), indices, indptr), shape=(height, len(barcodes)))
    values.eliminate_zeros()
    return Counts(values, barcodes, features)


def feature_keys(features):
    return [(feature, kind) for feature, _, kind in features]


def crop_positions(path, crop, shape, hires_scale):
    left, top, right, bottom = crop
    height, width = shape
    rx, ry = width / (right - left), height / (bottom - top)
    rows = []
    for batch in pq.ParquetFile(path).iter_batches(columns=POSITIONS, batch_size=262144):
        tissue, x, y = [batch.column(i).to_numpy(zero_copy_only=False) for i in range(1, 4)]
        # Space Ranger x/y are pixel-center coordinates. Pillow resize uses pixel edges.
        u, v = (x * hires_scale + 0.5 - left) * rx, (y * hires_scale + 0.5 - top) * ry
        keep = np.flatnonzero((u >= 0) & (u < width) & (v >= 0) & (v < height))
        names = pc.take(batch.column(0), pa.array(keep)).to_pylist()
        rows.extend(zip(names, x[keep], y[keep], np.floor(u[keep]).astype(int),
                        np.floor(v[keep]).astype(int), tissue[keep].astype(bool), strict=True))
    unique([row[0] for row in rows], "positions selected in the crop")
    if not rows or not all(str(row[0]).startswith("s_002um_") for row in rows):
        raise ValueError("No 2 µm bin positions in the specified image crop.")
    return rows, rx, ry


def mapping_for(path, wanted):
    # The 4.0.1 archive uses lower-case field names. Some documentation shows title case.
    parquet = pq.ParquetFile(path)
    actual = {name.casefold(): name for name in parquet.schema_arrow.names}
    columns = [actual[key] for key in MAPPING]
    result = {}
    keys = pa.array(list(wanted), type=parquet.schema_arrow.field(columns[0]).type)
    for batch in parquet.iter_batches(columns=columns, batch_size=262144):
        rows = batch.filter(pc.is_in(batch.column(0), value_set=keys)).to_pydict()
        for barcode, cell, nucleus, inside in zip(*(rows[column] for column in columns), strict=True):
            if barcode in result or nucleus is None or inside is None or (inside and not cell):
                raise ValueError(f"Invalid or duplicate Space Ranger mapping for {barcode}.")
            result[barcode] = (cell, nucleus, inside)
    if wanted != result.keys():
        raise ValueError(f"Space Ranger map is missing {len(wanted - result.keys())} requested barcodes.")
    return result


def aggregate(counts, assignment, output_ids):
    lookup = {label: i for i, label in enumerate(output_ids)}
    pairs = [(column, lookup[cell]) for column, barcode in enumerate(counts.barcodes)
             if (cell := assignment.get(barcode)) in lookup]
    bins, cells = zip(*pairs) if pairs else ([], [])
    projection = sparse.csr_matrix((np.ones(len(bins), dtype=np.int64), (bins, cells)),
                                   shape=(len(counts.barcodes), len(output_ids)))
    result = (counts.matrix @ projection).tocsr()
    if int(result.sum()) != int(counts.matrix[:, list(bins)].sum()):
        raise ValueError("Aggregated counts differ from the sum of assigned bins.")
    return result


def compare_vendor(counts, assignment, official):
    indices = {key: i for i, key in enumerate(feature_keys(counts.features))}
    official_keys = feature_keys(official.features)
    if set(indices) != set(official_keys):
        raise ValueError("Bin and official cell matrices differ in feature ID/type sets.")
    result = aggregate(counts, assignment, official.barcodes)
    delta = (result[[indices[key] for key in official_keys]] - official.matrix).tocsc()
    official_ids = set(official.barcodes)
    return {"assigned_nonzero_bins": sum(assignment.get(barcode) in official_ids
                                         for barcode in counts.barcodes[np.diff(counts.matrix.indptr) > 0]),
            "aggregated_umi": int(result.sum()), "different_gene_cell_entries": delta.nnz,
            "absolute_umi_difference": int(abs(delta.data).sum()),
            "different_cells": int(np.count_nonzero(np.diff(delta.indptr)))}


def binary_overlap(predicted, reference):
    counts = Counter(zip(predicted, reference, strict=True))
    return {name: counts[key] for name, key in (
        ("both", (True, True)), ("predicted_only", (True, False)),
        ("space_ranger_only", (False, True)), ("neither", (False, False)),
    )}


def write_tsv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def run(outs, mask_file, crop, expand_um, output):
    left, top, right, bottom = crop
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    if not (0 <= left < right and 0 <= top < bottom and np.isfinite(expand_um) and expand_um >= 0):
        raise ValueError("Use a nonempty crop box and a finite, nonnegative expansion distance.")
    mask = np.load(mask_file, allow_pickle=False)
    if (mask.ndim != 2 or not np.issubdtype(mask.dtype, np.integer) or
            mask.size == 0 or mask.min() < 0 or mask.max() == 0):
        raise ValueError("Expected a 2D integer mask with 0 background and positive nucleus labels.")
    source = outs / BIN_DIR
    factors = json.loads((source / "spatial/scalefactors_json.json").read_text(encoding="utf-8"))
    scale, mpp = (float(factors[key]) for key in ("tissue_hires_scalef", "microns_per_pixel"))
    if not (np.isfinite(scale) and np.isfinite(mpp) and scale > 0 and mpp > 0 and factors["bin_size_um"] == 2):
        raise ValueError("Expected positive image scale and pixel size for 2 µm bins.")
    crop_bins, rx, ry = crop_positions(source / "spatial/tissue_positions.parquet", crop, mask.shape, scale)
    expanded = mask
    if expand_um > 0:
        distances, nearest = ndimage.distance_transform_edt(
            mask == 0, sampling=(mpp / (scale * ry), mpp / (scale * rx)), return_indices=True,
        )
        expanded = np.where(distances <= expand_um, mask[tuple(nearest)], 0)

    crop_barcodes = {row[0] for row in crop_bins}
    raw = read_counts(source / "raw_feature_bc_matrix.h5", crop_barcodes=crop_barcodes)
    filtered = read_counts(source / "filtered_feature_bc_matrix.h5")
    official = read_counts(outs / "segmented_outputs/filtered_feature_cell_matrix.h5")
    active_filtered = np.diff(filtered.matrix.indptr) > 0
    filtered_index = set(filtered.barcodes)
    filtered_active = Counts(filtered.matrix[:, active_filtered], filtered.barcodes[active_filtered], filtered.features)
    wanted = set(raw.barcodes) | set(filtered_active.barcodes) | crop_barcodes
    vendor = mapping_for(outs / "barcode_mappings.parquet", wanted)
    vendor_cells = {barcode: cell for barcode, (cell, _, inside) in vendor.items() if inside}
    labels = np.unique(mask[mask > 0]).tolist()
    raw_totals = dict(zip(raw.barcodes, raw.matrix.sum(axis=0).A1, strict=True))

    data = []
    for barcode, x, y, col, row, tissue in crop_bins:
        sr_cell, sr_nucleus, sr_inside = vendor[barcode]
        data.append((barcode, x, y, col, row, int(tissue), int(raw_totals.get(barcode, 0)),
                     int(barcode in filtered_index), int(mask[row, col]), int(expanded[row, col]),
                     sr_cell, int(sr_nucleus), int(sr_inside)))
    tissue_data = [row for row in data if row[5]]
    if not tissue_data:
        raise ValueError("No in-tissue bins in the specified crop.")
    identities = list(official.barcodes)
    official_ids = set(identities)
    crop_vendor_ids = sorted({row[10] for row in tissue_data if row[12]})
    crop_cells = {row[0]: row[10] for row in tissue_data if row[12]}
    matrices = {
        "predicted_nucleus": aggregate(raw, {row[0]: row[8] for row in tissue_data}, labels),
        "predicted_cell": aggregate(raw, {row[0]: row[9] for row in tissue_data}, labels),
        "space_ranger_crop": aggregate(raw, crop_cells, crop_vendor_ids),
    }
    footprints = {
        "nucleus": binary_overlap((row[8] > 0 for row in tissue_data), (bool(row[11]) for row in tissue_data)),
        "cell": binary_overlap((row[9] > 0 for row in tissue_data), (bool(row[12]) for row in tissue_data)),
    }
    predicted_sizes = Counter(row[9] for row in tissue_data if row[9])
    reference_sizes = Counter(row[10] for row in tissue_data if row[12])
    overlaps = Counter((row[9], row[10]) for row in tissue_data if row[9] and row[12])
    summary = {
        "crop_xyxy_hires": crop, "mask_shape_yx": mask.shape, "hires_scale": scale, "fullres_um_per_pixel": mpp,
        "mask_pixels_per_hires_pixel_xy": [rx, ry], "expand_um": expand_um,
        "crop_bins": len(data), "crop_in_tissue_bins": len(tissue_data),
        "crop_in_tissue_nonzero_bins": sum(row[6] > 0 for row in tissue_data),
        "crop_in_tissue_umi": sum(row[6] for row in tissue_data),
        "mask_nuclei": len(labels), "crop_space_ranger_cells": len(crop_vendor_ids),
        "crop_space_ranger_nucleus_umi": sum(row[6] for row in tissue_data if row[11]),
        "crop_space_ranger_cells_in_full_filtered_matrix": sum(cell in official_ids for cell in crop_vendor_ids),
        "in_tissue_bin_overlap": footprints,
        "crop_matrices": {name: {"shape": matrix.shape, "umi": int(matrix.sum()),
                                 "nonzero_cells": int(np.count_nonzero(matrix.getnnz(axis=0)))}
                          for name, matrix in matrices.items()},
        "space_ranger_full_filtered_cells": {"shape": official.matrix.shape, "umi": int(official.matrix.sum()),
                                               "raw_bins": compare_vendor(raw, vendor_cells, official),
                                               "filtered_bins": compare_vendor(filtered_active, vendor_cells, official)},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "counts"
        stage.mkdir()
        for name, matrix in matrices.items():
            sparse.save_npz(stage / f"{name}.npz", matrix)
        write_tsv(stage / "features.tsv", ("feature_id", "name", "feature_type"), raw.features)
        write_tsv(stage / "predicted_cells.tsv", ("label",), ((label,) for label in labels))
        write_tsv(stage / "space_ranger_crop_cells.tsv", ("cell_id",), ((cell,) for cell in crop_vendor_ids))
        write_tsv(stage / "bins.tsv", (
            "barcode", "x_fullres", "y_fullres", "mask_col", "mask_row", "in_tissue", "raw_umi",
            "in_filtered_bin_matrix", "predicted_nucleus", "predicted_cell", "sr_cell", "sr_in_nucleus", "sr_in_cell",
        ), data)
        write_tsv(stage / "cell_overlap.tsv", ("predicted_label", "sr_cell", "shared_bins", "predicted_bins",
                                               "sr_bins", "bin_iou"),
                  ((pred, ref, n, predicted_sizes[pred], reference_sizes[ref],
                    n / (predicted_sizes[pred] + reference_sizes[ref] - n))
                   for (pred, ref), n in sorted(overlaps.items())))
        (stage / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outs", type=Path, required=True, help="Extracted Space Ranger output directory")
    parser.add_argument("--labels", type=Path, required=True, help="StarDist .npy from the specified H&E crop")
    parser.add_argument("--crop", type=int, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"), required=True,
                        help="Pillow crop box in tissue_hires_image.png, exclusive right and bottom")
    parser.add_argument("--expand-um", type=float, default=2.0, help="Maximum distance from a nucleus mask")
    parser.add_argument("--outdir", type=Path, required=True, help="New directory for counts and audit tables")
    args = parser.parse_args()
    try:
        summary = run(args.outs, args.labels, args.crop, args.expand_um, args.outdir)
    except (OSError, KeyError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
