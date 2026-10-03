---
title: "SCST 六项固定数据核心验证登记"
created: 2026-10-03
type: example-case
status: active
topics: [Seurat, Scanpy, DESeq2, PyDESeq2, SpatialExperiment, AnnData, paired-design]
source_files:
  - examples/core/pbmc3k.R
  - examples/core/pbmc3k.py
  - examples/core/kang_pseudobulk.R
  - examples/core/kang_pseudobulk.py
  - examples/core/visium.R
  - examples/core/visium.py
related: [examples/core/README.md, examples/core/validation_record.json]
wiki_role: example
source_count: 3
last_reviewed: 2026-10-03
claims:
  - "六项固定数据实例及三组跨语言输入契约通过本地运行；不覆盖专项方法或生物结论"
relations:
  - type: derived_from
    target: examples/core/validation_record.json
---

# SCST 六项固定数据核心验证登记

2026-10-03 在独立 Windows Python/R 环境完成六项真实运行，三组跨语言检查均通过。可下载的代码为 SCST 原创适配；原始数据、分析对象与日志留在本地 outputs。每次更新需先重新执行并通过输入/产物SHA、代码/helper SHA、全部检查项和跨语言契约核验，才可更新本登记。

## 实测结果

| Case ID | 脚本 | 本次范围与输出 | 状态 |
|---|---|---|---|
| `scst-core-pbmc-r` | [pbmc3k.R](core/pbmc3k.R) | 原始2700×32738；QC后2638细胞、13656基因、9个计算聚类；marker支持、原始counts保存 | 本地运行通过 |
| `scst-core-pbmc-python` | [pbmc3k.py](core/pbmc3k.py) | 原始2700×32738；QC后2638细胞、13656基因、7个计算聚类；marker支持、原始counts保存 | 本地运行通过 |
| `scst-core-pseudobulk-r` | [kang_pseudobulk.R](core/kang_pseudobulk.R) | 5696个CD14+ Monocytes；16个pseudobulk、全部8供体配对；3765建模基因 | 本地运行通过 |
| `scst-core-pseudobulk-python` | [kang_pseudobulk.py](core/kang_pseudobulk.py) | 5696个CD14+ Monocytes；16个pseudobulk、全部8供体配对；3765建模基因 | 本地运行通过 |
| `scst-core-visium-r` | [visium.R](core/visium.R) | 4992 spots×18085 genes；计数、坐标、图像、scalefactors、QC与空间图 | 本地运行通过 |
| `scst-core-visium-python` | [visium.py](core/visium.py) | 4992 spots×18085 genes；计数、坐标、图像、scalefactors、QC与空间图 | 本地运行通过 |

## 一致性与解释边界

- PBMC：R/Python原始计数每个元素、gene/cell ID、QC指标、QC标记、保留细胞均一致。两语言各保留2638细胞。R运行scDblFinder并保存标记，Python连接同一标记；没有把标记当成新增删除规则。教程阈值不推广到其他组织或snRNA。
- Kang：按供体×条件×细胞类型独立求和，完整15706基因×16样本计数及样本metadata一致，总计13052326 UMIs。过滤后3765基因使用 `~ replicate + label`、`stim` 对 `ctrl`；未以细胞数作为生物学重复。
- Kang数值核对：R/Python log2FC Pearson=0.99996821，绝对差中位数=0.00146037。数值差异保留，不能据此要求两种DESeq2实现的显著基因列表完全一致。
- Visium：18085×4992计数逐元素相同，总计115297808 UMIs；spot ID与坐标完全相同；QC数值在浮点精度范围一致。scalefactors序列化比较容限为 rtol=1e-12、atol=1e-12。R已修正jsonlite默认小数精度截断。
- PBMC注释仅提供粗粒度marker支持，仍需人工复核。已过滤数据没有空液滴矩阵，ambient RNA定量/校正未验证。单供体PBMC、单切片Visium不能支持条件差异或多样本空间统计。
- 本次未验证trajectory、velocity、GRN、cell communication、deconvolution、registration、niche、Xenium、CosMx、Visium HD或多模态专项方法。

## 环境、输入和重新运行

独立环境：Windows x64，Python 3.12.13 / Scanpy 1.12.4 / AnnData 0.13.2 / PyDESeq2 0.5.4；R 4.6.0 / Seurat 5.5.0 / DESeq2 1.52.0 / SpatialExperiment 1.22.0 / scDblFinder 1.26.7 / hdf5r 1.3.16。完整依赖见 [Python锁文件](../environments/core-python/requirements.lock.txt) 与 [renv锁文件](../environments/core-r/renv.lock)。R的S4Vectors二进制构建版本提示保留在运行日志。

[使用说明](core/README.md) 给出初次安装、显式取数、单项重试和跨项目参数。`run_core_validation.py` 不传 `--execute` 时只打印命令，skill不会自动启动分析。`--collect` 只核验现有结果。中心库与书籍若复制代码，必须保持维护源SHA一致。

机器可读且可公开的 [验证记录](core/validation_record.json) 保存源版本、每个输入SHA、环境、参数、代码/helper SHA和检查结论；含命令、输出SHA及完整日志的本地详情在 `outputs/core_validation/summary.json` 与各case的 `validation_manifest.json`。

## 官方来源与许可

- PBMC3k：[Seurat官方教程](https://satijalab.org/seurat/articles/pbmc3k_tutorial)、[Scanpy官方原矩阵与SHA](https://scanpy.scverse.org/en/stable/tutorials/experimental/pearson_residuals.html)。固定10x归档SHA256：`847d6ebd9a1ec9a768f2be7e40ca42cbfe75ebeb6d76a4c24167041699dc28b5`。
- Kang：[Single-cell best practices](https://www.sc-best-practices.org/conditions/differential-gene-expression/) 公共Lamin实例 `theislab/sc-best-practices`，artifact `conditions/differential_gene_expression.h5ad`、UID `osmtqcMMwXHulZL10000`；原始24673×15706，h5ad SHA256 `229d767ff229cda5b8ec335ead831ef9eee3908bd763055515ce25874428deff`。需引用Kang et al. 2018及所用DESeq2实现。
- Visium：[OSTA.data](https://bioconductor.org/packages/OSTA.data/) 与[官方OSF节点](https://osf.io/5n4q3/)，目录 `Visium_HumanBreast_Janesick`、GEO GSM7782699；逐个官方下载文件及SHA见验证记录。官方OSTA.data实现本身也是递归获取OSF文件后在本地打ZIP，本次使用相同目录及文件。原 `LICENSE.txt` 指明10x数据CC BY并要求原来源署名。

原创代码遵守仓库MIT许可边界；文字遵守仓库CC BY-NC 4.0说明；第三方数据和方法保留原许可、引用义务，不因本次运行而转换许可。

## Skill来源记录

本次由本地 `ngs-analysis:ngs-scrna-seq` 与 `ngs-analysis:scrna-seq-qc` 的guidance辅助明确raw counts、metadata、doublet/ambient RNA检查和marker注释边界；日期2026-10-03，来源 `C:/Users/xsui/.codex/plugins/cache/openai-curated-remote/ngs-analysis/1.0.3/skills/`（对应SKILL.md与QC启发式参考）。它们仅影响代码与说明的边界，未复制完整skill、脚本或图，也未作为分析结果验证来源。
