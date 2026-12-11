"""Shared helpers for SCST-authored examples; raw matrices remain untouched."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import numpy as np
import pandas as pd
from scipy.io import mmwrite

ROOT = Path(__file__).resolve().parents[2]

def arguments(case):
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, default=ROOT / "outputs/core_validation/data" / case)
    p.add_argument("--output", type=Path, default=ROOT / "outputs/core_validation" / f"../teaching_rewrite/ch17/python")
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    return args

def write_counts(matrix, gene_ids, cell_ids, folder, prefix="input"):
    """Write gene-by-observation counts plus IDs for exact cross-language checks."""
    mmwrite(folder / f"{prefix}_counts.mtx", matrix.T.astype("int64"))
    pd.Series(gene_ids).to_csv(folder / f"{prefix}_genes.tsv", index=False, header=False, sep="\t")
    pd.Series(cell_ids).to_csv(folder / f"{prefix}_cells.tsv", index=False, header=False, sep="\t")

def manifest(folder, case_id, shape, **details):
    content = {"case_id": case_id, "language": "Python", "status": "passed", "completed_at": datetime.now(timezone.utc).isoformat(), "input_shape_cells_by_genes": list(shape), "environment": {"python": platform.python_version(), **{p: version(p) for p in ["scanpy", "anndata", "numpy", "scipy", "pandas", "pydeseq2"]}}, **details}
    def scalar(value):
        if isinstance(value, np.generic): return value.item()
        raise TypeError(f"Unsupported manifest value {type(value)}")
    (folder / "validation_manifest.json").write_text(json.dumps(content, indent=2, ensure_ascii=False, default=scalar), encoding="utf-8")

def assert_integer_counts(matrix):
    values = matrix.data if hasattr(matrix, "data") else np.asarray(matrix).ravel()
    if not np.array_equal(values, np.round(values)) or np.any(values < 0):
        raise ValueError("Nonnegative raw integer counts are required")
