---
title: 第10章Kang八供体配对pseudobulk运行说明
created: 2026-10-03
type: example-case
status: active
topics: [kang, teaching, R, Python]
source_files: [kang_pseudobulk.R, kang_pseudobulk.py, common.R, common.py]
related: [validation.md]
wiki_role: example
source_count: 4
last_reviewed: 2026-10-03
claims: []
relations: []
---

# 第10章Kang八供体配对pseudobulk运行说明

这套脚本与教材分步操作配套，使用固定输入做可重复的小实例。R/Python维护脚本分别实际运行，页面中的主路线代码另外在新会话连续运行。数据、完整对象、日志和源文件留在本地；下载包只提供代码、说明与小型实测记录。

## 先准备环境和输入

两种语言各选一条完整路线。Python使用独立环境，依赖见SCST仓库`environments/core-python/requirements.lock.txt`；R使用项目renv库，版本见`environments/core-r/renv.lock`。下载代码不会安装软件或数据，其他项目也必须显式指定输入/输出。

脚本和对应的common.py/common.R必须放在同一目录。不要改文件名后继续依赖helper的入口识别。输出目录应为新目录，重跑同一路径会覆盖对应生成结果，输入不会改写。

在SCST仓库根目录，固定数据可由`outputs/core_validation/python/.venv/Scripts/python.exe scripts/validation/prepare_core_data.py --dataset kang`明确下载/导出。此准备工具有自己依赖和source_manifest；在其他项目可直接提供满足契约的文件，并先核对版本/hash。

输入目录包含counts.mtx（gene×cell原始整数counts）、genes.csv（gene_id与symbol）和cell_metadata.csv（cell_id索引、replicate、label、cell_type）。三者顺序必须来自同一次导出；固定源h5ad为24673 cells×15706 genes，Lamin key为conditions/differential_gene_expression.h5ad，UID osmtqcMMwXHulZL10000。源版本变化应先审查，不能为了通过断言随意改维度。

主路线选择CD14+ Monocytes且每cell至少200检出gene，按供体×ctrl/stim求和，保留全部8个完整配对。每聚合至少10 cells、1000 counts；gene过滤为>=10 counts且在>=8样本出现。设计为~replicate+label，比较stim/ctrl。源字段在这个数据中使用gene symbols作为gene_id，不能推断它是通用Ensembl ID。

## 从其他项目运行

以下路径为示意，替换为自己的独立环境、文件和项目库；把Python或R中的一条命令作为完整路线。

```powershell
& 'E:/my-project/.venv/Scripts/python.exe' 'E:/my-project/scripts/kang_pseudobulk.py' --input 'E:/shared-data/kang' --output 'E:/my-project/outputs/ch10_python'
& 'C:/Program Files/R/R-4.6.0/bin/Rscript.exe' --vanilla 'E:/my-project/scripts/kang_pseudobulk.R' --input 'E:/shared-data/kang' --output 'E:/my-project/outputs/ch10_r' --r-library 'E:/my-project/renv/library/windows/R-4.6/x86_64-w64-mingw32'
```

## 产物与检查

输出包括pseudobulk_counts.mtx、两轴ID、design.csv、model_matrix.csv、size_factors.csv、normalized_counts.csv、gene_diagnostics.csv、differential_expression.csv、拟合对象和validation_manifest.json。R另保留sessionInfo/warnings；运行器记录退出码和脚本/helper/输出hash。

检查8配对、16样本、模型秩9和count守恒，再读结果列与图。完整脚本本身不自动生成教材全部诊断图；仓库`build_calibration_figures.py`用已经记录的结果绘制图并写provenance。下载包里的validation-record.md/json描述实际运行和两语言差异，不宣称其他细胞类型或OSCA来源例已验证。

## 来源与范围

[Kang等原始研究](https://doi.org/10.1038/nbt.4042)、[Single-cell best practices DGE](https://www.sc-best-practices.org/conditions/differential-gene-expression/)、[DESeq2](https://bioconductor.org/packages/DESeq2/)与[PyDESeq2官方接口](https://pydeseq2.readthedocs.io/en/stable/auto_examples/plot_minimal_pydeseq2_pipeline.html)。

维护脚本为SCST原创教学适配，代码遵循仓库MIT边界；原数据保留来源要求，未随包再分发。没有执行效应收缩、其他cell types、OSCA嵌合小鼠或Zeisel来源专题。少供体、注释不确定性、细胞组成和模型假设仍影响推断。
