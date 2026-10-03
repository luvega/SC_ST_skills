---
title: "R/Python 六项固定数据基础实例"
created: 2026-10-03
type: example-case
status: active
topics: [Seurat, Scanpy, DESeq2, PyDESeq2, SpatialExperiment, AnnData, paired-design]
source_files: [scripts/validation/prepare_core_data.py]
related: [examples/scst_core_validation_registry.md]
wiki_role: example
source_count: 3
last_reviewed: 2026-10-03
claims: ["验证记录只覆盖对应固定数据与运行路径"]
relations:
  - type: derived_from
    target: scripts/validation/prepare_core_data.py
---

# R/Python 六项固定数据基础实例

本目录为 SCST 原创适配代码。原始输入、完整运行对象和日志保留在 `outputs/core_validation/`。脚本不会覆盖输入数据；仅有成功运行并通过检查的实例才会在运行 manifest 中标记 `passed`。这些小实例是固定数据的流程验证，不构成适用于其他数据的完整科研分析。

| 数据与目标 | R 脚本 | Python 脚本 | 必须保留的前提 |
|---|---|---|---|
| PBMC3k 基础 QC、降维、聚类、marker 支持 | `pbmc3k.R` | `pbmc3k.py` | 同一10x原始计数文件；单供体；注释仍需复核 |
| Kang CD14+ Monocytes pseudobulk | `kang_pseudobulk.R` | `kang_pseudobulk.py` | 8个供体ctrl/stim成对；`~ replicate + label`；原始计数求和 |
| Janesick breast Visium 导入与QC图 | `visium.R` | `visium.py` | 计数、spot条码、坐标、图像、scalefactors来自同一官方目录 |

## 从仓库运行

在仓库根目录创建独立 Python 环境，用锁文件安装依赖；R 用项目 `renv` 库，不修改全局库：

```powershell
uv venv --python 3.12 outputs/core_validation/python/.venv
uv pip sync --python outputs/core_validation/python/.venv/Scripts/python.exe environments/core-python/requirements.lock.txt
Rscript environments/core-r/setup.R
outputs/core_validation/python/.venv/Scripts/python.exe scripts/validation/run_core_validation.py --execute --prepare
```

`--prepare` 明确授权下载三个公开数据源；已有输入时去掉该参数。运行器默认只打印命令，只有 `--execute` 才运行分析。`--dataset pbmc|kang|visium` 可以单独重试；`--collect` 仅校验已有结果和一致性。

## 在其他项目使用下载的脚本

Python 脚本与 `common.py`、R 脚本与 `common.R` 必须在同一目录。R 根据脚本自身路径加载 helper；Python 根据脚本所在目录加载 helper，不依赖中心仓库工作目录。显式提供输入/输出绝对路径，并使用独立环境中的解释器。例如：

```powershell
& 'E:/my-project/.venv/Scripts/python.exe' 'E:/my-project/scripts/pbmc3k.py' --input 'E:/shared-data/pbmc' --output 'E:/my-project/outputs/pbmc_python'
Rscript 'E:/my-project/scripts/visium.R' --input 'E:/shared-data/visium' --output 'E:/my-project/outputs/visium_r' --r-library 'E:/my-project/renv/library/windows/R-4.6/x86_64-w64-mingw32'
```

下载脚本不会替您安装环境。R `--r-library` 必须指向包含实际包目录的项目库；不传时仓库内脚本发现自己的 SCST 环境，否则使用您当前的 R 库。PBMC Python 会读取相邻已完成 R 结果中的 `doublet_flags.csv`（如果存在），并记录是否连接该检查；双细胞列仅作为审核标记，未追加删除规则。已过滤 PBMC3k 缺少空液滴矩阵，不能完成 ambient RNA 定量或校正。教程 cutoffs 仅用于固定 PBMC 数据，不能直接用于其他组织或 snRNA。

## 输入目录契约

- PBMC：`filtered_gene_bc_matrices/hg19/` 中的原始 `matrix.mtx`、`genes.tsv`、`barcodes.tsv`。
- Kang：`counts.mtx` 为 gene × cell，`genes.csv` 和 `cell_metadata.csv` 为与矩阵顺序一致的ID/metadata；源 h5ad、Lamin UID和校验值另存。每种语言独立聚合。
- Visium：`Visium_HumanBreast_Janesick/outs/filtered_feature_bc_matrix.h5` 与 `outs/spatial/` 原文件；此处为标准 Visium，未覆盖 Visium HD、Xenium或CosMx。

主要产物包括原始计数审计文件、metadata、图、分析对象、`validation_manifest.json`；汇总位于 `outputs/core_validation/summary.json`。跨语言比较要求计数每个元素和ID顺序完全一致，Kang还检查配对设计与细胞数，Visium还检查坐标、比例和QC。聚类编号、UMAP形状和R/Python差异表达数值不要求完全相同。

## 来源与许可

代码按仓库原创代码 MIT 许可边界复用；文字按仓库许可说明。原始数据保持其来源许可，下载及引用时保留原作者信息：

- [Seurat PBMC3k guided tutorial](https://satijalab.org/seurat/articles/pbmc3k_tutorial)；[Scanpy 官方示例与10x矩阵SHA](https://scanpy.scverse.org/en/stable/tutorials/experimental/pearson_residuals.html)。
- [Single-cell best practices DGE](https://www.sc-best-practices.org/conditions/differential-gene-expression/)；[PyDESeq2](https://pydeseq2.readthedocs.io/)；[DESeq2](https://bioconductor.org/packages/DESeq2/)；Kang et al. 2018 数据原文需一并引用。
- [OSTA.data](https://bioconductor.org/packages/OSTA.data/)；[OSTA.data 官方OSF](https://osf.io/5n4q3/)；Janesick et al. 2023、GEO GSM7782699。OSF `LICENSE.txt` 说明10x数据使用CC BY且要求来源署名；完整原数据不进入书籍下载层。

这些脚本是基于方法文档的原创简化适配，没有复制整篇教程或完整外部skill。验证不能证明生物结论、临床效果或其他平台可用性。
