"""Summarize matched CosMx SMI RNA flat files from one flow cell by cell and FOV."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
import math
from pathlib import Path
import re
from statistics import median
import sys


KEY = ("fov", "cell_ID")
COORDS = ("CenterX_global_px", "CenterY_global_px")
NEGATIVE = re.compile(r"(?:NegPrb|Negative)[0-9]+", re.IGNORECASE)
SYSTEM = re.compile(r"(?:SystemControl|FalseCode)[0-9]+", re.IGNORECASE)


def open_csv(path):
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    return opener(path, "rt", encoding="utf-8-sig", newline="")


def read_header(reader, required):
    header = next(reader, [])
    if header.count("FOV") == 1 and "fov" not in header:
        header[header.index("FOV")] = "fov"
    if len(header) != len(set(header)) or not set(required).issubset(header):
        raise ValueError(f"Expected unique columns including {', '.join(required)}")
    return header


def cell_key(row, id_columns):
    fov, cell_id = (int(row[i]) for i in id_columns)
    if fov < 0 or cell_id < 0:
        raise ValueError("FOV and cell_ID must be nonnegative integers")
    return fov, cell_id


def read_centroids(path, assume_rna):
    centroids = {}
    with open_csv(path) as handle:
        reader = csv.reader(handle, strict=True)
        header = read_header(reader, (*KEY, *COORDS))
        id_columns = [header.index(name) for name in KEY]
        xy_columns = [header.index(name) for name in COORDS]
        assay = header.index("assay_type") if "assay_type" in header else None
        if assay is None and not assume_rna:
            raise ValueError("No metadata assay_type; verify RNA provenance and pass --assume-rna")
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"Metadata row {reader.line_num} has the wrong number of columns")
            key = cell_key(row, id_columns)
            if key[1] == 0:
                continue
            if assay is not None and row[assay].strip().casefold() != "rna":
                raise ValueError(f"Expected RNA assay_type for cell {key}, got {row[assay]!r}")
            if key in centroids:
                raise ValueError(f"Duplicate metadata key {key}")
            values = (row[i].strip() for i in xy_columns)
            xy = tuple(float(value) if value.upper() not in {"", "NA"} else math.nan for value in values)
            centroids[key] = xy if all(map(math.isfinite, xy)) else (None, None)
    return centroids


def qc(counts_path, metadata_path, assume_rna, excluded_features):
    centroids = read_centroids(metadata_path, assume_rna)
    cells, seen = defaultdict(list), set()
    unassigned = Counter()
    with open_csv(counts_path) as handle:
        reader = csv.reader(handle, strict=True)
        header = read_header(reader, KEY)
        id_columns = [header.index(name) for name in KEY]
        feature_names = set(header) - {*KEY, ""}
        if missing := excluded_features - feature_names:
            raise ValueError(f"Requested excluded feature columns not found: {', '.join(sorted(missing))}")
        feature_names -= excluded_features
        feature_columns = [i for i, name in enumerate(header) if name in feature_names]
        negative = [i for i in feature_columns if NEGATIVE.fullmatch(header[i])]
        system = [i for i in feature_columns if SYSTEM.fullmatch(header[i])]
        control_columns = negative + system
        targets = [i for i in feature_columns if i not in set(control_columns)]
        if not targets:
            raise ValueError("Expression matrix has no RNA target columns")
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"Counts row {reader.line_num} has the wrong number of columns")
            key = cell_key(row, id_columns)
            if key in seen:
                raise ValueError(f"Duplicate expression key {key}")
            seen.add(key)
            if key[1] == 0:
                unassigned[key[0]] += 1
                continue
            values = [int(row[i]) for i in targets]
            controls = [int(row[i]) for i in control_columns]
            if any(n < 0 for n in values) or any(n < 0 for n in controls):
                raise ValueError(f"Negative count for cell {key}")
            total, neg = sum(values), sum(controls[:len(negative)])
            fraction = neg / (total + neg) if negative and total + neg else None
            x, y = centroids.get(key, (None, None))
            cells[key[0]].append((key[0], key[1], total, sum(n > 0 for n in values),
                                  neg if negative else None,
                                  sum(controls[len(negative):]) if system else None,
                                  fraction, key in centroids, x, y))
    if not centroids.keys() & seen:
        raise ValueError("No segmented cell keys overlap between expression and metadata")
    return cells, Counter(fov for fov, _ in centroids), unassigned


def write_reports(cells_path, fov_path, cells, metadata, unassigned):
    with cells_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([*KEY, "target_counts", "detected_targets", "negative_probe_counts",
                         "system_control_counts", "negative_probe_fraction", "metadata_matched", *COORDS])
        for rows in cells.values():
            writer.writerows(rows)
    with fov_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["fov", "expression_cells", "metadata_cells", "metadata_matched",
                         "expression_only", "metadata_only", "finite_global_centroids",
                         "unassigned_count_rows", "median_target_counts", "median_detected_targets",
                         "median_negative_probe_fraction"])
        for fov in sorted(cells.keys() | metadata.keys() | unassigned.keys()):
            rows = cells.get(fov, [])
            matched = sum(row[7] for row in rows)
            spatial = sum(row[8] is not None for row in rows)
            fractions = [row[6] for row in rows if row[6] is not None]
            writer.writerow([fov, len(rows), metadata[fov], matched, len(rows) - matched,
                             metadata[fov] - matched, spatial, unassigned[fov],
                             median(row[2] for row in rows) if rows else None,
                             median(row[3] for row in rows) if rows else None,
                             median(fractions) if fractions else None])
            if len(rows) != matched or metadata[fov] != matched:
                print(f"FOV {fov}: expression and metadata cell sets differ. See fov_qc.csv.", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counts", type=Path, required=True, help="*_exprMat_file.csv[.gz]")
    parser.add_argument("--metadata", type=Path, required=True, help="*_metadata_file.csv[.gz] with global pixel centroids")
    parser.add_argument("--outdir", type=Path, required=True, help="directory for cells_qc.csv and fov_qc.csv")
    parser.add_argument("--assume-rna", action="store_true", help="confirm RNA provenance for older metadata without assay_type")
    parser.add_argument("--exclude-feature", action="append", default=[], metavar="COLUMN",
                        help="omit a verified non-target column omitted by the default control names; repeat if needed")
    args = parser.parse_args()
    cells_path = args.outdir / "cells_qc.csv"
    fov_path = args.outdir / "fov_qc.csv"
    try:
        pairs = [(output, source) for output in (cells_path, fov_path) for source in (args.counts, args.metadata)]
        for left, right in [*pairs, (cells_path, fov_path)]:
            if left.resolve() == right.resolve() or (left.exists() and right.exists() and left.samefile(right)):
                raise ValueError(f"Report would overwrite an input or another report: {left}")
        for path in (cells_path, fov_path):
            if path.is_dir():
                raise ValueError(f"Report path is a directory: {path}")
        cells, metadata, unassigned = qc(args.counts, args.metadata, args.assume_rna, set(args.exclude_feature))
        args.outdir.mkdir(parents=True, exist_ok=True)
        write_reports(cells_path, fov_path, cells, metadata, unassigned)
    except (OSError, ValueError, csv.Error, EOFError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
