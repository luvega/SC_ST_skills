"""Explicit fixed-input runner for the chapter 6 teaching example.

Without --execute or --collect, print commands only. Collection verifies current
scripts, input hashes, saved artifacts and cross-language normalization values.
It does not validate biological conclusions or the unexecuted source cases.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "outputs/teaching_rewrite/ch06"
DATA = ROOT / "outputs/core_validation/data/pbmc/filtered_gene_bc_matrices/hg19"


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def collect(base, data):
    import numpy as np
    import pandas as pd
    from scipy.io import mmread
    from scipy.sparse import csr_matrix
    records = []
    for language, suffix in [("r", "R"), ("python", "py")]:
        folder = base / language
        record = json.loads((folder / "validation.json").read_text(encoding="utf-8"))
        if record.get("status") != "passed" or not record.get("checks") or not all(record["checks"].values()):
            raise ValueError(f"{language}: required checks have not passed")
        if record["script_sha256"] != sha256(ROOT / f"examples/chapter06/normalization.{suffix}"):
            raise ValueError(f"{language}: teaching script changed after execution")
        for item in record["input_files"]:
            if item["sha256"] != sha256(data / item["name"]):
                raise ValueError(f"{language}: input changed: {item['name']}")
        for item in record["artifacts"]:
            if item["sha256"] != sha256(folder / item["name"]):
                raise ValueError(f"{language}: artifact changed: {item['name']}")
        records.append(record)
    r, py = base / "r", base / "python"
    for axis in ["genes", "cells"]:
        left = (r / f"{axis}.tsv").read_text(encoding="utf-8").splitlines()
        right = (py / f"{axis}.tsv").read_text(encoding="utf-8").splitlines()
        if left != right or len(set(left)) != len(left):
            raise ValueError(f"{axis}: ID order or uniqueness differs")
    differences = {}
    for name in ["counts_qc", "normalized", "log_normalized"]:
        left = csr_matrix(mmread(r / f"{name}.mtx"))
        right = csr_matrix(mmread(py / f"{name}.mtx"))
        if left.shape != right.shape:
            raise ValueError(f"{name}: matrix dimensions differ")
        diff = left - right
        largest = float(np.max(np.abs(diff.data))) if diff.nnz else 0.0
        tolerance = 0 if name == "counts_qc" else 1e-7
        if largest > tolerance:
            raise ValueError(f"{name}: maximum difference {largest} exceeds {tolerance}")
        if name == "counts_qc" and not np.array_equal(left.data, np.round(left.data)):
            raise ValueError("Counts are no longer integers")
        differences[name] = {"shape_genes_by_cells": list(left.shape),
            "max_absolute_difference": largest, "tolerance": tolerance}
    metrics_r = pd.read_csv(r / "cell_metrics.csv", index_col=0)
    metrics_py = pd.read_csv(py / "cell_metrics.csv", index_col=0)
    if not metrics_r.index.equals(metrics_py.index) or not np.allclose(metrics_r, metrics_py, atol=1e-7):
        raise ValueError("Cell metrics differ")
    hr = pd.read_csv(r / "hvg.csv", index_col=0)
    hp = pd.read_csv(py / "hvg.csv", index_col=0)
    vr, vp = set(hr.index[hr.highly_variable]), set(hp.index[hp.highly_variable])
    if len(vr) != 2000 or len(vp) != 2000:
        raise ValueError("The requested number of HVGs was not produced")
    result = {"status": "passed", "completed_at": datetime.now(timezone.utc).isoformat(),
        "cases": records, "comparison": {"id_order_identical": True,
            "matrices": differences, "cell_metrics_agree": True,
            "hvg_r": len(vr), "hvg_python": len(vp), "hvg_intersection": len(vr & vp),
            "hvg_jaccard": len(vr & vp) / len(vr | vp),
            "hvg_note": "Seurat VST and Scanpy seurat dispersion bins differ; overlap is descriptive"},
        "scope": "Two chapter 6 fixed PBMC3k teaching routes, R scran/SCT and Python analytic Pearson HVG; no DE/batch validation"}
    (base / "validation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)
                                          + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--python", type=Path, default=ROOT / "outputs/core_validation/python/.venv/Scripts/python.exe")
    parser.add_argument("--rscript", default=shutil.which("Rscript") or "Rscript")
    parser.add_argument("--input", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, default=BASE)
    args = parser.parse_args()
    libraries = list((ROOT / "environments/core-r/renv/library").glob("**/Seurat/DESCRIPTION"))
    if not libraries:
        raise FileNotFoundError("Seurat project library not found")
    r_library = libraries[0].parent.parent
    cases = [
        ("r", [args.rscript, str(ROOT / "examples/chapter06/normalization.R"),
            "--input", str(args.input), "--output", str(args.output / "r"), "--r-library", str(r_library)]),
        ("python", [str(args.python), str(ROOT / "examples/chapter06/normalization.py"),
            "--input", str(args.input), "--output", str(args.output / "python")])]
    if not args.execute and not args.collect:
        for name, command in cases:
            print(name, subprocess.list2cmdline(command))
        return
    if args.execute:
        args.output.mkdir(parents=True, exist_ok=True)
        def run(case):
            name, command = case
            env = os.environ.copy()
            if name == "r":
                for key in list(env):
                    if key.startswith("LC_"):
                        env.pop(key)
                env["LANGUAGE"] = "en"
            env["OMP_NUM_THREADS"] = "2"
            env["OPENBLAS_NUM_THREADS"] = "2"
            with (args.output / f"{name}.log").open("w", encoding="utf-8") as log:
                completed = subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            info = {"language": name, "command": command, "exit_code": completed.returncode}
            print(name, "exit", completed.returncode, flush=True)
            return info
        with ThreadPoolExecutor(max_workers=2) as pool:
            executions = list(pool.map(run, cases))
        (args.output / "commands.json").write_text(json.dumps(executions, indent=2) + "\n", encoding="utf-8")
        if any(x["exit_code"] for x in executions):
            raise SystemExit("Teaching runner failed; inspect per-language logs")
    result = collect(args.output, args.input)
    print(json.dumps({"status": result["status"], "comparison": result["comparison"]}, indent=2))


if __name__ == "__main__":
    main()
