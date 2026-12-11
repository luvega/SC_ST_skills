"""Create chapter 6 teaching figures from verified PBMC runs and explicit examples.

No upstream book image is copied. Toy matrices and theoretical curves are labeled
source-backed schematics; PBMC panels are local-run output with input hashes.
"""
from __future__ import annotations
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "outputs/teaching_rewrite/ch06"
OUT = ROOT / "book/assets/figures/ch06"
BLUE, ORANGE, TEAL, GREY = "#315c83", "#ca6e32", "#238b83", "#b8c1c8"


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def relative(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def main():
    record = json.loads((RUN / "validation.json").read_text(encoding="utf-8"))
    if record.get("status") != "passed":
        raise ValueError("Run the chapter 6 examples and comparison before plotting")
    for item in record["cases"]:
        language = "r" if item["case_id"].endswith("-r") else "python"
        for artifact in item["artifacts"]:
            if sha256(RUN / language / artifact["name"]) != artifact["sha256"]:
                raise ValueError(f"Changed input artifact: {artifact['name']}")
    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font)).get_name()
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
        "axes.spines.right": False, "axes.unicode_minus": False, "savefig.facecolor": "white"})
    OUT.mkdir(parents=True, exist_ok=True)
    provenance = []

    def save(fig, name, label, inputs, meaning, parameters=None):
        path = OUT / f"{name}.png"
        fig.tight_layout()
        fig.savefig(path, dpi=165, bbox_inches="tight")
        plt.close(fig)
        metadata = {"figure_source_label": label, "asset": relative(path),
            "sha256": sha256(path), "bytes": path.stat().st_size,
            "generator": relative(Path(__file__)), "code_sha256": sha256(__file__),
            "command_relative_to_repository_root": ["outputs/core_validation/python/.venv/Scripts/python.exe",
                "scripts/book/build_ch06_figures.py"],
            "environment": {x: importlib.metadata.version(x) for x in ["matplotlib", "numpy", "pandas"]},
            "source_inputs": [{"path": relative(p), "sha256": sha256(p)} for p in inputs],
            "parameters": parameters or {}, "meaning": meaning,
            "contains_real_data": label == "local-run output", "date": "2026-10-03",
            "human_review_status": "pending user sample review",
            "limitations": ["Illustrates this chapter's stated calculations; no biological inference validated"],
            "source_data": "Archived 10x PBMC3k used by SCST core examples" if inputs else "Explicit mathematical teaching example; no experiment",
            "asset_license": "SCST authored figure; repository prose/asset license boundary"}
        path.with_suffix(".provenance.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        provenance.append(metadata)

    toy = np.array([[10, 20, 10], [20, 40, 20], [0, 0, 0], [70, 140, 270]], dtype=float)
    toy_scaled = toy / toy.sum(axis=0) * 100
    toy_log = np.log1p(toy_scaled)
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.5))
    for ax, data, title in zip(axes, [toy, toy_scaled, toy_log],
                              ["原始示意counts", "统一到100（取对数前）", "自然对数 log(1+x)"]):
        ax.imshow(data, cmap="Blues", aspect="auto")
        ax.set_xticks(range(3), ["细胞A", "细胞B", "细胞C"])
        ax.set_yticks(range(4), ["基因1", "基因2", "基因3", "基因4"])
        ax.set_title(title)
        for i in range(4):
            for j in range(3):
                ax.text(j, i, f"{data[i,j]:.2f}".rstrip("0").rstrip("."), ha="center", va="center",
                        color="white" if data[i,j] > data.max() * .6 else "#243a4f")
    save(fig, "toy-normalization", "source-backed schematic", [],
         "Four genes and three invented cells show scaling, a composition change and log1p",
         {"toy_counts_genes_by_cells": toy.tolist(), "target_sum": 100, "log_base": "natural"})

    x = np.geomspace(.01, 1000, 400)
    fig, ax = plt.subplots(figsize=(7.4, 3.5))
    for pseudocount, color in [(.1, TEAL), (1, BLUE), (10, ORANGE)]:
        ax.plot(x, np.log((2*x + pseudocount)/(x + pseudocount)),
                color=color, label=f"伪计数 a={pseudocount:g}")
    ax.axhline(np.log(2), color=GREY, ls="--", label="无伪计数时 ln(2)")
    ax.set_xscale("log")
    ax.set_xlabel("参照表达 x（示意归一化值）")
    ax.set_ylabel("log(2x+a) − log(x+a)")
    ax.set_title("同为两倍差异，低表达区域受伪计数影响更大（数学示意）")
    ax.legend(frameon=False)
    save(fig, "pseudocount-effect", "source-backed schematic", [],
         "Theoretical change in a twofold log difference as pseudocount and abundance change",
         {"pseudocounts": [.1, 1, 10], "fold": 2, "x_min": .01, "x_max": 1000})

    cells_path = RUN / "python/cell_metrics.csv"
    cells = pd.read_csv(cells_path, index_col=0)
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4))
    axes[0].hist(cells.normalization_library_size, bins=55, color=BLUE)
    axes[0].set(xlabel="QC及基因筛选后原始UMI总量", ylabel="细胞数", title="每个细胞有多少counts")
    axes[1].scatter(cells.normalization_library_size, cells.scaled_sum, s=5, alpha=.35, color=TEAL)
    axes[1].set(xlabel="归一化前的UMI总量", ylabel="归一化后数值之和", title="总量缩放到10,000（未取对数）", ylim=(9900, 10100))
    axes[2].hist(cells.log1p_sum, bins=55, color=ORANGE)
    axes[2].set(xlabel="所有基因log1p值之和", ylabel="细胞数", title="取对数后的和仍有分布")
    save(fig, "pbmc-normalization-distributions", "local-run output", [cells_path],
         "Raw retained-count depth, fixed scaled totals, and non-fixed sums of log1p values across 2638 cells")

    moments_path = RUN / "python/gene_moments.csv"
    moments = pd.read_csv(moments_path, index_col=0)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    keep = (moments.raw_mean > 0) & (moments.raw_variance > 0)
    axes[0].scatter(moments.loc[keep, "raw_mean"], moments.loc[keep, "raw_variance"], s=4, alpha=.25, color=BLUE)
    bound = [moments.loc[keep, "raw_mean"].min(), moments.raw_mean.max()]
    axes[0].plot(bound, bound, color=ORANGE, ls="--", label="方差=均值：Poisson参照")
    axes[0].set(xscale="log", yscale="log", xlabel="基因原始平均counts", ylabel="跨细胞样本方差", title="原始计数的均值—方差")
    axes[0].legend(frameon=False, fontsize=8)
    axes[1].scatter(moments.log_mean, moments.log_variance, s=4, alpha=.3, color=TEAL)
    axes[1].set(xlabel="平均log1p归一化表达", ylabel="跨细胞log1p样本方差", title="log1p后仍存在均值—方差结构")
    save(fig, "pbmc-mean-variance", "local-run output", [moments_path],
         "Gene-level mean-variance structure before and after log normalization; dashed line is a theoretical reference, not a fitted technical noise model")

    r_hvg_path, py_hvg_path = RUN / "r/hvg.csv", RUN / "python/hvg.csv"
    r_hvg, py_hvg = pd.read_csv(r_hvg_path, index_col=0), pd.read_csv(py_hvg_path, index_col=0)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, frame, xkey, ykey, title in [
        (axes[0], r_hvg, "mean", "variance.standardized", "R：Seurat VST，输入counts"),
        (axes[1], py_hvg, "means", "dispersions_norm", "Python：seurat分箱，输入log1p")]:
        selected = frame.highly_variable.astype(bool)
        valid = np.isfinite(frame[xkey]) & np.isfinite(frame[ykey])
        for flag, color, label in [(False, GREY, "其余基因"), (True, ORANGE, "本方法选择的2,000基因")]:
            mask = valid & (selected == flag)
            ax.scatter(frame.loc[mask, xkey], frame.loc[mask, ykey], s=4, alpha=.4, color=color, label=label)
        ax.set_title(title)
        ax.set_xlabel("原始平均counts" if ax is axes[0] else "Scanpy报告的means")
        ax.set_ylabel("标准化方差" if ax is axes[0] else "同均值分箱内的标准化dispersion")
        if ax is axes[0]:
            ax.set_xscale("log")
        ax.legend(frameon=False, fontsize=8)
    save(fig, "pbmc-hvg-selection", "local-run output", [r_hvg_path, py_hvg_path],
         "Different algorithms select features from the same cells and genes; the two vertical axes are different statistics",
         {"hvg_per_route": 2000, "intersection": record["comparison"]["hvg_intersection"]})

    factors_path, variance_path = RUN / "r/scran_factors.csv", RUN / "r/scran_variance.csv"
    factors, variance = pd.read_csv(factors_path, index_col=0), pd.read_csv(variance_path, index_col=0)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9))
    image = axes[0].scatter(factors.library_size_factor, factors.scran_size_factor,
        c=factors.initial_group, cmap="tab20", s=5, alpha=.6)
    lo = min(factors.library_size_factor.min(), factors.scran_size_factor.min())
    hi = max(factors.library_size_factor.max(), factors.scran_size_factor.max())
    axes[0].plot([lo, hi], [lo, hi], color=ORANGE, ls="--")
    axes[0].set(xscale="log", yscale="log", xlabel="library-size factor（均值为1）",
        ylabel="scran factor（均值为1）", title="每点是一个细胞；颜色为初步分组")
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter
    for axis in [axes[0].xaxis, axes[0].yaxis]:
        axis.set_major_locator(FixedLocator([.2, .5, 1, 2, 4]))
        axis.set_major_formatter(FuncFormatter(lambda value, position: f"{value:g}"))
        axis.set_minor_formatter(NullFormatter())
    fig.colorbar(image, ax=axes[0], label="quickCluster分组编号")
    axes[1].scatter(variance["mean"], variance.total, s=4, alpha=.25, color=GREY, label="观测总方差")
    order = np.argsort(variance["mean"].to_numpy())
    axes[1].plot(variance["mean"].iloc[order], variance.tech.iloc[order], color=BLUE, lw=1.5, label="拟合的背景趋势")
    axes[1].set(xlabel="平均log2表达（scuttle）", ylabel="log2表达的跨细胞方差", title="bio = total − tech")
    axes[1].legend(frameon=False, fontsize=8)
    save(fig, "pbmc-scran-diagnostics", "local-run output", [factors_path, variance_path],
         "Library/deconvolution size factor comparison and scran variance decomposition; initial groups are not cell-type annotations")

    pearson_path = RUN / "python/pearson_hvg.csv"
    pearson = pd.read_csv(pearson_path, index_col=0)
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for flag, color, label in [(False, GREY, "其余基因"), (True, ORANGE, "残差方差选择的2,000基因")]:
        mask = (pearson.highly_variable == flag) & (pearson.means > 0)
        ax.scatter(pearson.loc[mask, "means"], pearson.loc[mask, "residual_variances"],
                   s=5, alpha=.5, color=color, label=label)
    ax.axhline(1, color=ORANGE, ls="--", label="单位方差参照（非显著性阈值）")
    ax.set(xscale="log", xlabel="原始平均counts", ylabel="裁剪后Pearson residual的方差",
           title="解析Pearson特征选择：偏离恒定比例模型的程度")
    ax.legend(frameon=False, fontsize=8)
    save(fig, "pbmc-pearson-features", "local-run output", [pearson_path],
         "Analytic Pearson residual variance at theta=100, clipped at sqrt(2638); variance 1 is a model reference, not a gene significance test")

    summary = {"cells": len(cells), "genes": len(moments),
        "library_size_quantiles": cells.normalization_library_size.quantile([0, .25, .5, .75, 1]).to_dict(),
        "log1p_sum_range": [float(cells.log1p_sum.min()), float(cells.log1p_sum.max())],
        "scran_factor_range": [float(factors.scran_size_factor.min()), float(factors.scran_size_factor.max())],
        "quick_cluster_groups": int(factors.initial_group.nunique()),
        "comparison": record["comparison"], "figures": [x["asset"] for x in provenance]}
    (RUN / "figure_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "manifest.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
