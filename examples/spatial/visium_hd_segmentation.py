"""Audit existing Visium HD cell segmentation from Space Ranger 4.x.

Use cell_segmentations.geojson and filtered_feature_cell_matrix.h5 from
the same segmented_outputs directory of one spaceranger count run.
Requires h5py. Reports shape and cell-ID concordance without running segmentation.
Source: https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/segmented-outputs
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

import h5py


def read_cell_shapes(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("type") != "FeatureCollection" or not data.get("features"):
        raise ValueError("Expected a non-empty cell segmentation GeoJSON FeatureCollection.")
    shapes = {}
    for feature in data["features"]:
        cell_id = feature["properties"]["cell_id"]
        geometry = feature["geometry"]
        if type(cell_id) is not int or cell_id <= 0 or cell_id in shapes:
            raise ValueError(f"Missing, duplicate or invalid cell_id: {cell_id!r}")
        if geometry["type"] not in {"Polygon", "MultiPolygon"} or not geometry["coordinates"]:
            raise ValueError(f"Expected a polygon for cell_id {cell_id}.")
        shapes[cell_id] = geometry["type"]
    return shapes


def audit(folder):
    shapes = read_cell_shapes(folder / "cell_segmentations.geojson")
    with h5py.File(folder / "filtered_feature_cell_matrix.h5") as handle:
        matrix = handle["matrix"]
        barcodes = matrix["barcodes"].asstr()[:]
        n_features, n_cells = map(int, matrix["shape"][:])
    if n_features < 1 or n_cells < 1 or n_cells != len(barcodes):
        raise ValueError("Expected valid features and one barcode per matrix column.")
    ids = set()
    for barcode in barcodes:
        match = re.fullmatch(r"cellid_(\d{9})-1", barcode)
        if not match or int(match[1]) == 0:
            raise ValueError(f"Expected a Space Ranger cell barcode, found {barcode!r}.")
        ids.add(int(match[1]))
    if len(ids) != n_cells:
        raise ValueError("The filtered matrix contains duplicate cell barcodes.")
    missing = ids.difference(shapes)
    if missing:
        raise ValueError(f"{len(missing)} filtered cells lack a boundary, e.g. {sorted(missing)[:5]}.")
    return {
        "matrix_features": n_features,
        "matrix_cells": n_cells,
        "segmentation_features": len(shapes),
        "matched_matrix_cells": len(ids),
        "segmentation_features_outside_filtered_matrix": len(shapes) - len(ids),
        "segmentation_geometry_types": dict(Counter(shapes.values())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("segmented_outputs", type=Path)
    parser.add_argument("--output", required=True, type=Path, help="Write a JSON audit report.")
    args = parser.parse_args()
    input_paths = (
        args.segmented_outputs / "cell_segmentations.geojson",
        args.segmented_outputs / "filtered_feature_cell_matrix.h5",
    )
    if args.output.exists() and any(path.exists() and args.output.samefile(path) for path in input_paths):
        parser.error("Choose a report path separate from the input files.")
    try:
        report = audit(args.segmented_outputs)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
