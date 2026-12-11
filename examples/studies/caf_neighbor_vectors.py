"""SCST adaptation of radius-based CAF neighborhood vectors on cell-centroid tables."""

import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


FIELDS = ("section_id", "cell_id", "cell_type", "x_um", "y_um", "is_caf")
OUTPUT_FIELDS = ("section_id", "caf_id", "neighbor_type", "neighbor_n", "total_neighbors",
                 "section_type_n", "section_cells", "neighbor_fraction", "section_fraction",
                 "section_normalized")


def vectors(rows, radius):
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError("Radius must be finite and positive in µm.")
    sections = {}
    for row in rows:
        if any(not (row.get(field) or "").strip() for field in FIELDS):
            raise ValueError(f"Expected nonempty fields {FIELDS}.")
        if row["is_caf"] not in {"0", "1"}:
            raise ValueError("is_caf must be 0 or 1.")
        cells = sections.setdefault(row["section_id"], {})
        if row["cell_id"] in cells:
            raise ValueError(f"Duplicate cell ID {row['cell_id']} in section {row['section_id']}.")
        cells[row["cell_id"]] = row
    if not any(row["is_caf"] == "1" for cells in sections.values() for row in cells.values()):
        raise ValueError("No CAF centers in the input.")

    types = sorted({row["cell_type"] for cells in sections.values() for row in cells.values()})
    type_index = {label: index for index, label in enumerate(types)}
    for section, cells in sections.items():
        cell_ids = list(cells)
        coords = np.asarray([(float(row["x_um"]), float(row["y_um"])) for row in cells.values()])
        if not np.all(np.isfinite(coords)):
            raise ValueError(f"{section}: nonfinite centroid coordinates.")
        coded = np.asarray([type_index[row["cell_type"]] for row in cells.values()], dtype=np.intp)
        centers = [i for i, row in enumerate(cells.values()) if row["is_caf"] == "1"]
        if not centers:
            continue
        background = np.bincount(coded, minlength=len(types))
        tree = cKDTree(coords)
        for center in centers:
            neighbors = [i for i in tree.query_ball_point(coords[center], radius) if i != center]
            counts = np.bincount(coded[neighbors], minlength=len(types))
            for label, count, section_count in zip(types, counts, background, strict=True):
                local_fraction = count / len(neighbors) if neighbors else None
                section_fraction = section_count / len(cells)
                enrichment = local_fraction / section_fraction if local_fraction is not None and section_count else None
                yield (section, cell_ids[center], label, count, len(neighbors), section_count, len(cells),
                       local_fraction, section_fraction, enrichment)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=Path, required=True, help="CSV with calibrated x_um and y_um")
    parser.add_argument("--radius-um", type=float, default=80)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        with args.cells.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            rows = list(vectors(reader, args.radius_um))
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(OUTPUT_FIELDS)
            writer.writerows(rows)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
