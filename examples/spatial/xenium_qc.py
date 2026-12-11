"""Summarize a Xenium Onboard Analysis cell table. Python standard library only."""

import argparse
from collections import Counter
import csv
import gzip
import json
import math
from pathlib import Path
from statistics import median


REQUIRED_COUNTS = ("transcript_counts", "control_probe_counts", "control_codeword_counts", "total_counts")
OPTIONAL_COUNTS = ("genomic_control_counts", "unassigned_codeword_counts", "nucleus_count")
GEOMETRY = ("x_centroid", "y_centroid", "cell_area")
REQUIRED = {"cell_id", *REQUIRED_COUNTS, *GEOMETRY}


def summarize(path):
    if path.suffix.lower() not in {".csv", ".gz"}:
        raise ValueError("Use the Xenium cells.csv.gz or cells.csv export.")
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    seen = set()
    totals = Counter()
    methods = Counter()
    no_transcripts = no_nucleus = total_mismatches = 0
    geometry = {key: [] for key in GEOMETRY}
    transcripts = []
    with opener(path, "rt", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        missing = REQUIRED.difference(header)
        if missing or len(set(header)) != len(header):
            raise ValueError(f"Invalid Xenium cell table header. Missing columns: {', '.join(sorted(missing)) or 'none'}.")
        count_fields = (*REQUIRED_COUNTS, *(key for key in OPTIONAL_COUNTS if key in header))
        for row in reader:
            try:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError("row width differs from the header")
                cell = row["cell_id"].strip()
                if not cell or cell in seen:
                    raise ValueError("empty or duplicate cell_id")
                counts = {key: int(row[key]) for key in count_fields}
                centroid_and_area = {key: float(row[key]) for key in GEOMETRY}
                if min(counts.values()) < 0 or counts["total_counts"] < counts["transcript_counts"]:
                    raise ValueError("invalid counts")
                if not all(map(math.isfinite, centroid_and_area.values())) or centroid_and_area["cell_area"] <= 0:
                    raise ValueError("invalid centroid or cell_area")
            except ValueError as error:
                raise ValueError(f"Line {reader.line_num}: {error}") from error
            seen.add(cell)
            totals.update(counts)
            transcripts.append(counts["transcript_counts"])
            no_transcripts += counts["transcript_counts"] == 0
            no_nucleus += counts.get("nucleus_count") == 0
            documented_total = sum(value for key, value in counts.items()
                                   if key not in {"total_counts", "nucleus_count"})
            total_mismatches += counts["total_counts"] != documented_total
            for key, value in centroid_and_area.items():
                geometry[key].append(value)
            if "segmentation_method" in row:
                methods[row["segmentation_method"] or "(missing)"] += 1
    if not seen:
        raise ValueError("No cell rows.")

    negative = totals["control_probe_counts"] + totals["control_codeword_counts"]
    return {
        "n_cells": len(seen),
        "counts_across_exported_cells": dict(totals),
        "n_zero_transcript_cells": no_transcripts,
        "n_zero_nucleus_cells": no_nucleus if "nucleus_count" in count_fields else None,
        "n_total_count_mismatches": total_mismatches,
        "median_transcripts_per_cell": median(transcripts),
        "negative_controls_fraction_of_exported_total": negative / totals["total_counts"] if totals["total_counts"] else None,
        "median_cell_area_um2": median(geometry["cell_area"]),
        "centroid_bounds_um": {key: [min(geometry[key]), max(geometry[key])] for key in ("x_centroid", "y_centroid")},
        "segmentation_method_cell_counts": dict(methods),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=Path, required=True, help="One Xenium cells.csv.gz or cells.csv export")
    parser.add_argument("--output", type=Path, required=True, help="QC summary JSON")
    args = parser.parse_args()
    try:
        if args.output.exists() and args.cells.samefile(args.output):
            raise ValueError("Output must be separate from the input table.")
        result = summarize(args.cells)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
