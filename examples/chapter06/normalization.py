"""SCST chapter 6: inspect, normalize and select features from archived PBMC3k.

Original teaching implementation, informed by Scanpy's PBMC tutorial, OSCA and
Single-cell Best Practices. Input is the 10x hg19 directory containing matrix.mtx,
genes.tsv and barcodes.tsv. This fixed teaching QC is not a universal threshold.
No analysis runs on import. The output preserves all QC-retained genes.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scanpy as sc
from scipy.io import mmread, mmwrite
from scipy.sparse import csr_matrix, issparse


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def gene_moments(matrix):
    matrix = csr_matrix(matrix, dtype=np.float64)
    mean = np.asarray(matrix.mean(axis=0)).ravel()
    second = np.asarray(matrix.multiply(matrix).sum(axis=0)).ravel()
    variance = np.maximum((second - matrix.shape[0] * mean**2) / (matrix.shape[0] - 1), 0)
    return mean, variance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="10x hg19 directory")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    input_dir, output_dir = args.input.resolve(), args.output.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    # region read
    genes = pd.read_csv(input_dir / "genes.tsv", sep="\t", header=None,
                        names=["gene_id", "symbol"], dtype=str)
    barcodes = pd.read_csv(input_dir / "barcodes.tsv", header=None, dtype=str)[0]
    counts = csr_matrix(mmread(input_dir / "matrix.mtx").T, dtype=np.float64)
    adata = sc.AnnData(counts,
        obs=pd.DataFrame(index=pd.Index(barcodes, name="cell_id")),
        var=genes.set_index("gene_id"))
    assert adata.obs_names.is_unique and adata.var_names.is_unique
    assert counts.shape == (2700, 32738), "This runner is pinned to archived PBMC3k"
    assert np.isfinite(counts.data).all() and (counts.data >= 0).all()
    assert np.array_equal(counts.data, np.round(counts.data))
    adata.obs["sample_id"] = "PBMC3k"
    adata.layers["counts"] = adata.X.copy()
    # endregion read

    # region qc
    adata.var["mt"] = adata.var["symbol"].str.startswith("MT-")
    sc.pp.calculate_qc_metrics(adata, qc_vars=["mt"], percent_top=None,
                               log1p=False, inplace=True)
    keep = ((adata.obs.n_genes_by_counts > 200)
            & (adata.obs.n_genes_by_counts < 2500)
            & (adata.obs.pct_counts_mt < 5))
    adata = adata[keep].copy()
    sc.pp.filter_genes(adata, min_cells=3)
    counts_before = adata.layers["counts"].copy()
    adata.obs["normalization_library_size"] = np.asarray(counts_before.sum(axis=1)).ravel()
    assert (adata.obs.normalization_library_size > 0).all()
    # endregion qc

    # region normalize
    sc.pp.normalize_total(adata, target_sum=10000)
    adata.layers["library_size_normalized"] = adata.X.copy()
    assert np.allclose(np.asarray(adata.X.sum(axis=1)).ravel(), 10000)
    sc.pp.log1p(adata)
    adata.layers["log1p_normalized"] = adata.X.copy()
    assert (adata.layers["counts"] != counts_before).nnz == 0
    assert np.isfinite(adata.X.data).all()
    # endregion normalize

    # region hvg
    sc.pp.highly_variable_genes(adata, flavor="seurat", n_top_genes=2000,
                                subset=False)
    adata.var["hvg_method"] = "Scanpy seurat dispersion bins on log1p"
    hvg_table = adata.var[["symbol", "highly_variable", "means",
                           "dispersions", "dispersions_norm"]].copy()
    hvg_table.to_csv(output_dir / "hvg.csv", index_label="gene_id")
    assert adata.n_vars == counts_before.shape[1]
    assert int(adata.var.highly_variable.sum()) == 2000
    # endregion hvg

    # region pearson
    pearson_table = sc.experimental.pp.highly_variable_genes(
        adata, layer="counts", flavor="pearson_residuals",
        theta=100, clip=None, n_top_genes=2000, inplace=False)
    pearson_table.to_csv(output_dir / "pearson_hvg.csv", index_label="gene_id")
    assert np.isfinite(pearson_table["residual_variances"]).all()
    assert int(pearson_table.highly_variable.sum()) == 2000
    # endregion pearson

    raw_mean, raw_var = gene_moments(counts_before)
    log_mean, log_var = gene_moments(adata.X)
    pd.DataFrame({"symbol": adata.var.symbol, "raw_mean": raw_mean,
        "raw_variance": raw_var, "log_mean": log_mean, "log_variance": log_var,
        "highly_variable": adata.var.highly_variable}, index=adata.var_names
        ).to_csv(output_dir / "gene_moments.csv", index_label="gene_id")
    pd.DataFrame({"normalization_library_size": adata.obs.normalization_library_size,
        "scaled_sum": np.asarray(adata.layers["library_size_normalized"].sum(axis=1)).ravel(),
        "log1p_sum": np.asarray(adata.X.sum(axis=1)).ravel(),
        "detected_genes_retained": np.asarray((counts_before > 0).sum(axis=1)).ravel()},
        index=adata.obs_names).to_csv(output_dir / "cell_metrics.csv", index_label="cell_id")
    adata.obs.to_csv(output_dir / "metadata.csv", index_label="cell_id")
    (output_dir / "genes.tsv").write_text("\n".join(adata.var_names) + "\n", encoding="utf-8")
    (output_dir / "cells.tsv").write_text("\n".join(adata.obs_names) + "\n", encoding="utf-8")
    for name, matrix in [("counts_qc", counts_before),
                         ("normalized", adata.layers["library_size_normalized"]),
                         ("log_normalized", adata.X)]:
        mmwrite(output_dir / f"{name}.mtx", matrix.T)

    # region save
    adata.uns["normalization_record"] = {
        "method": "library-size + natural log1p", "target_sum": 10000,
        "counts_layer": "counts", "hvg_flavor": "seurat",
        "hvg_input": "log1p X", "n_top_genes": 2000,
        "sample_id": "PBMC3k", "batch_key": "not used: one capture sample"}
    adata.write_h5ad(output_dir / "pbmc3k_normalization.h5ad", compression="gzip")
    # endregion save

    record = {"case_id": "scst-ch06-normalization-python", "status": "passed",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "script_sha256": sha256(__file__), "input_shape_cells_by_genes": list(counts.shape),
        "output_shape_cells_by_genes": list(adata.shape),
        "input_files": [{"name": name, "sha256": sha256(input_dir / name)}
                        for name in ["matrix.mtx", "genes.tsv", "barcodes.tsv"]],
        "environment": {x: importlib.metadata.version(x)
                        for x in ["scanpy", "anndata", "numpy", "scipy"]},
        "checks": {"unique_ids": True, "counts_unchanged_after_normalization": True,
            "finite_log_values": True, "target_sum_before_log": True,
            "all_qc_genes_retained": True, "hvg_count": True,
            "analytic_pearson_hvg_finite": True},
        "parameters": {"target_sum": 10000, "n_hvg": 2000,
            "qc": "200 < detected genes < 2500; mt < 5%; then min_cells=3",
            "pearson_theta": 100, "pearson_clip": "sqrt(n_cells)"},
        "limitations": ["One fixed PBMC3k dataset; no batch or biological DE validation",
            "Seurat R VST and Scanpy seurat flavor use different feature selection algorithms",
            "Analytic Pearson selection is not an SCTransform equivalence test"]}
    record["artifacts"] = [{"name": p.name, "sha256": sha256(p)}
        for p in sorted(output_dir.iterdir()) if p.is_file() and p.name != "validation.json"]
    (output_dir / "validation.json").write_text(json.dumps(record, ensure_ascii=False, indent=2)
                                                + "\n", encoding="utf-8")
    print(json.dumps({"case_id": record["case_id"], "status": "passed",
        "cells": adata.n_obs, "genes": adata.n_vars,
        "hvg": int(adata.var.highly_variable.sum())}))


if __name__ == "__main__":
    main()
