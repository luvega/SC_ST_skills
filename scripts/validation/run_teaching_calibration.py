"""Run or verify the chapter 10/17 fixed-input teaching routes explicitly.

Large objects, inputs and console output remain local. This runner records the
maintained script/helper bytes and numerical contracts; it does not approve
teaching quality, annotation truth or imaging-platform segmentation.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "outputs/teaching_rewrite"
CASES = {"10": ("kang", "kang_pseudobulk"), "17": ("visium", "visium")}


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""): h.update(block)
    return h.hexdigest()


def specifications(python, rscript):
    library = ROOT / "environments/core-r/renv/library/windows/R-4.6/x86_64-w64-mingw32"
    result = []
    for chapter, (dataset, stem) in CASES.items():
        for language, extension in [("r", "R"), ("python", "py")]:
            script = ROOT / f"examples/chapter{chapter}/{stem}.{extension}"
            helper = script.parent / f"common.{extension}"
            folder = BASE / f"ch{chapter}" / language
            command = ([str(rscript), "--vanilla", str(script)] if language == "r" else [str(python), str(script)])
            command += ["--input", str(ROOT / f"outputs/core_validation/data/{dataset}"), "--output", str(folder)]
            if language == "r": command += ["--r-library", str(library)]
            result.append({"chapter": chapter, "dataset": dataset, "language": language,
                           "script": script, "helper": helper, "folder": folder, "command": command})
    return result


def execute(case):
    folder = case["folder"]
    folder.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("LC_")}
    env.update({"PYTHONUTF8": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"})
    record = {"command": case["command"], "started_at": datetime.now(timezone.utc).isoformat(),
              "script_sha256": sha(case["script"]), "helper_sha256": sha(case["helper"])}
    with (folder / "run.log").open("w", encoding="utf-8") as stream:
        run = subprocess.run(case["command"], cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    record.update(exit_code=run.returncode, completed_at=datetime.now(timezone.utc).isoformat())
    (folder / "command.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"chapter {case['chapter']} {case['language']}: exit {run.returncode}", flush=True)


def collect(cases):
    import numpy as np
    import pandas as pd
    from scipy.io import mmread
    from scipy.sparse import csr_matrix
    from PIL import Image
    for chapter, (dataset, stem) in CASES.items():
        selected = [c for c in cases if c["chapter"] == chapter]
        records = []
        for case in selected:
            folder = case["folder"]
            command = json.loads((folder / "command.json").read_text(encoding="utf-8"))
            assert command["exit_code"] == 0
            assert sha(case["script"]) == command["script_sha256"]
            assert sha(case["helper"]) == command["helper_sha256"]
            manifest = json.loads((folder / "validation_manifest.json").read_text(encoding="utf-8"))
            warning_file = folder / "warnings.txt"
            manifest["warnings"] = warning_file.read_text(encoding="utf-8").splitlines() if warning_file.exists() else []
            manifest["command"] = command
            manifest["artifacts"] = [{"file": p.name, "sha256": sha(p)} for p in sorted(folder.iterdir())
                                     if p.is_file() and p.name != "command.json"]
            records.append(manifest)
        r, py = [c["folder"] for c in selected]
        prefix = "pseudobulk" if chapter == "10" else "input"
        for axis in ["genes", "cells"]:
            left, right = [(f / f"{prefix}_{axis}.tsv").read_text(encoding="utf-8").splitlines() for f in [r, py]]
            assert left == right and len(left) == len(set(left))
        matrices = [csr_matrix(mmread(f / f"{prefix}_counts.mtx")) for f in [r, py]]
        difference = matrices[0] - matrices[1]
        assert difference.nnz == 0
        comparison = {"ids_order_identical": True, "counts_max_difference": 0,
                      "shape_genes_by_observations": list(matrices[0].shape), "total_counts": int(matrices[0].sum())}
        if chapter == "10":
            designs = [pd.read_csv(f / "design.csv", index_col=0, dtype={"replicate": str}) for f in [r, py]]
            assert designs[0].equals(designs[1])
            models = [pd.read_csv(f / "model_matrix.csv", index_col=0) for f in [r, py]]
            assert all(np.linalg.matrix_rank(m) == 9 and len(m) == 16 for m in models)
            fits = [pd.read_csv(f / "differential_expression.csv", index_col=0) for f in [r, py]]
            assert fits[0].index.equals(fits[1].index)
            comparison.update(paired_samples=16, donors=8, rank=9, residual_dimension=7,
                              modeled_genes=len(fits[0]),
                              log2fc_pearson=float(np.corrcoef(fits[0].log2FoldChange, fits[1].log2FoldChange)[0, 1]),
                              log2fc_median_absolute_difference=float(np.median(abs(fits[0].log2FoldChange-fits[1].log2FoldChange))),
                              significant_genes=[int((f.padj < .05).sum()) for f in fits])
        else:
            positions = [pd.read_csv(f / "coordinates.csv", index_col=0) for f in [r, py]]
            assert positions[0].equals(positions[1])
            scales = [json.loads((f / "scalefactors.json").read_text()) for f in [r, py]]
            assert scales[0].keys() == scales[1].keys()
            assert all(np.isclose(scales[0][k],scales[1][k],rtol=1e-12,atol=1e-12) for k in scales[0])
            metrics = [pd.read_csv(f / "metadata.csv", index_col=0) for f in [r, py]]
            for column in ["total_counts", "n_genes_by_counts", "pct_counts_mt"]:
                assert np.allclose(metrics[0][column], metrics[1][column])
            image_path = ROOT / "outputs/core_validation/data/visium/Visium_HumanBreast_Janesick/outs/spatial/tissue_lowres_image.png"
            with Image.open(image_path) as im: image_size = list(im.size)
            comparison.update(coordinates_identical=True, qc_metrics_agree=True,
                              scalefactors_tolerance="1e-12", image_sha256=sha(image_path), image_size_xy=image_size)
        input_root = ROOT / f"outputs/core_validation/data/{dataset}"
        input_paths = ([input_root / n for n in ["counts.mtx", "cell_metadata.csv", "genes.csv"]] if chapter == "10"
                       else [input_root / "Visium_HumanBreast_Janesick/outs" / n for n in
                             ["filtered_feature_bc_matrix.h5", "spatial/tissue_positions.csv", "spatial/scalefactors_json.json", "spatial/tissue_lowres_image.png"]])
        result = {"status": "passed", "completed_at": datetime.now(timezone.utc).isoformat(), "cases": records,
                  "input_files": [{"path": p.relative_to(ROOT).as_posix(), "sha256": sha(p)} for p in input_paths],
                  "comparison": comparison, "scope": "fixed-input numerical/object checks; source extensions and biological conclusions not validated"}
        (BASE / f"ch{chapter}" / "validation.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(f"chapter {chapter} cross-language collection passed", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--collect",action="store_true")
    parser.add_argument("--python",default=str(ROOT/"outputs/core_validation/python/.venv/Scripts/python.exe"))
    parser.add_argument("--rscript",default="C:/Program Files/R/R-4.6.0/bin/Rscript.exe")
    args=parser.parse_args(); cases=specifications(args.python,args.rscript)
    if not (args.execute or args.collect):
        for case in cases: print(subprocess.list2cmdline(case["command"]))
        return
    if args.execute:
        with ThreadPoolExecutor(max_workers=4) as pool: list(pool.map(execute,cases))
    if args.collect: collect(cases)


if __name__ == "__main__": main()
