---
title: 第6章PBMC归一化与特征选择示例
created: 2026-10-03
type: example-case
status: needs_review
topics: [normalization, feature-selection, Seurat, Scanpy, scran, SCTransform]
source_files:
  - ../../book/chapters/06-normalization-feature-selection/正文.md
  - normalization.R
  - normalization.py
related: [validation.md]
wiki_role: example
source_count: 3
last_reviewed: 2026-10-03
claims: []
relations:
  - type: applies_to
    target: ../../book/chapters/06-normalization-feature-selection/正文.md
---

# 第6章PBMC归一化与特征选择示例

先按教材共同原理理解计算，再选择R或Python操作。两份完整脚本从同一份10x PBMC3k counts读取，执行固定教程QC、总量缩放、log1p、HVG选择和对象保存。R还运行scran与SCTransform，Python另算解析Pearson HVG表。

数据：[10x PBMC3k filtered matrix，v1/hg19](https://cf.10xgenomics.com/samples/cell-exp/1.1.0/pbmc3k/pbmc3k_filtered_gene_bc_matrices.tar.gz)。解压后，输入目录应含matrix.mtx、genes.tsv、barcodes.tsv。输入校验值在validation.md中。数据留在自己的项目；本书不分发数据和RDS/h5ad。

## 环境

- R实测：R 4.6.0、Seurat 5.5.0、Matrix 1.7.5、SingleCellExperiment 1.34.0、scran 1.40.0、scuttle 1.22.0、sctransform 0.4.3；另需BiocParallel、jsonlite和digest。
- Python实测：Scanpy 1.12.4、AnnData 0.13.2、NumPy 2.5.3、SciPy 1.18.1；另需pandas。pandas和Python完整运行版本见validation-record.json。
- 使用独立环境；版本记录对应这次固定输入，换版本后应重新检查。仓库的环境记录在environments/core-r和environments/core-python。
- R的glmGamPoi未安装，本例使用原生拟合；scran/scuttle有API弃用提示，S4Vectors提示其构建R补丁版本不同。SCT拟合产生迭代上限、交替优化上限及NaN警告：最终残差有限，模型收敛仍待核验。Python没有scikit-misc，本例未运行seurat_v3。各方法检查范围分别保留。

## 运行

在自己的研究项目建立数据和结果目录，按实际路径修改input；每条命令的output独立。下面的两个命令使用已在PATH中的Rscript/python；未加入PATH时，替换成各自独立环境的可执行文件完整路径。

```powershell
# source_path: examples/chapter06/normalization.R
# data_source: archived 10x PBMC3k v1/hg19
# input_object: three 10x files in --input
# expected_output: R objects, tables, matrices and validation.json in --output
# validation_status: local-run; adjust executable and data paths
Rscript normalization.R --input "data/pbmc3k/filtered_gene_bc_matrices/hg19" --output "results/ch06_r"
```

```powershell
# source_path: examples/chapter06/normalization.py
# data_source: archived 10x PBMC3k v1/hg19
# input_object: three 10x files in --input
# expected_output: h5ad, tables, matrices and validation.json in --output
# validation_status: local-run; adjust executable and data paths
python normalization.py --input "data/pbmc3k/filtered_gene_bc_matrices/hg19" --output "results/ch06_python"
```

R脚本可用--r-library显式指定已经准备好的项目库。它不会自动下载数据、安装包或清理目录。两份脚本按固定原矩阵32738基因×2700细胞检查输入；其他数据需要另存适配候选，并重新确定QC、设计和预期结果。

仓库维护者可运行scripts/validation/run_ch06_normalization.py打印两语言命令；加--execute才执行，加--collect才核对已有记录。输出默认为outputs/teaching_rewrite/ch06，均为本地产物。R/Python ID、counts及表达值一致性在收集阶段核对；正文中的HVG算法不同，名单不要求完全一致。

## 输出与使用

| 输出 | 作用 |
|:---|:---|
| counts_qc.mtx、genes.tsv、cells.tsv | 同一QC后原始counts及明确顺序；矩阵导出统一为基因×细胞 |
| normalized.mtx、log_normalized.mtx | 总量缩放阶段和自然log1p阶段，用于数值核对 |
| metadata.csv、cell_metrics.csv | metadata与本章真正使用的归一化分母 |
| hvg.csv | 主路线HVG标记和算法统计量 |
| pbmc3k_normalization.rds / .h5ad | 主路线完整基因对象 |
| pbmc3k_scran.rds、scran_factors.csv、scran_variance.csv | R扩展因子、log2表达及方差分解 |
| pbmc3k_sct.rds、sct_residual_summary.csv | R扩展SCT对象；RNA原始counts仍保留 |
| pearson_hvg.csv | Python解析Pearson扩展表，主路线X和HVG标记不被覆盖 |
| validation.json、R warnings.txt | 本次脚本、输入和输出hash、版本、参数、检查结果及具体警告 |

本次结果为2638细胞、13656基因，主路线各选2000个HVG；原始counts一致，缩放/log1p在数值精度内一致。HVG交集1508，仅描述两种算法的集合重合。

PBMC是单份捕获样本，没有供体层级比较。本例没有执行PCA、聚类、细胞注释、批次校正或组间DE。Zeisel、Richard、416B、Segerstolpe、CellBench、scry和seurat_v3来源专题不在通过项内。教学理解及专业人工审阅待样章反馈。

## 维护与许可

两份脚本为本项目自行组织的教学实现，保留所依据的OSCA、Single-cell Best Practices及官方函数入口；原始第三方片段仍受其自身许可约束。原创代码按仓库MIT范围，原创教材说明按CC BY-NC 4.0范围。原始数据按10x条款使用。原书图像没有复制到样章。

随书代码由scripts/book/stage_ch06_assets.py从本目录复制，核对已执行脚本hash，并为下载文件生成清单。改脚本后必须重新运行；只改说明不会改变已记录的数值验证范围。

