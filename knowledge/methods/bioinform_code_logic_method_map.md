---
title: G Bioinform 代码逻辑方法图谱
created: 2026-06-22
type: method-note
status: generated
topics: [bioinform-code, method-map, single-cell, spatial-transcriptomics]
source_files: [materials/markdown/bioinform_code_logic/logic_units.jsonl]
related: [../sources/G_Bioinform_code_logic.md, ../../patterns/bioinform_code_logic_patterns.md]
wiki_role: method
source_count: 12
last_reviewed: 2026-06-22
claims: []
relations:
  - type: derived_from
    target: ../../materials/markdown/bioinform_code_logic/logic_units.jsonl
---

# G Bioinform 代码逻辑方法图谱

按 SCIO 三行模型和空间下游模块整理。此页描述分析步骤，不复现具体项目案例。

## FASTQ-to-count

| Module | Core Steps | Canonical Source | Sources |
|:---|:---|:---|---:|
| `fastq-to-count` | 配置 barcode/UMI 和参考基因组<br>生成 count matrix<br>保留 feature/barcode metadata | `SC00/04_GZ_STARsolo/GZ_scrna-upstream/R/IO.R` | 10 |

## Post-count QC/annotation/UMAP

| Module | Core Steps | Canonical Source | Sources |
|:---|:---|:---|---:|
| `annotation-integration` | 寻找 marker 或参考标签<br>执行 batch correction/reference mapping<br>回写 cell type 和整合 embedding | `SC00_RM/R/symphony_utils.R` | 159 |
| `post-count-qc` | 读取对象<br>计算 QC 指标<br>归一化和高变基因<br>PCA/UMAP/聚类 | `SP00-CellNiche-2025/utils/R/qc.R` | 140 |
| `spatial-io-qc` | 读取空间对象<br>校验坐标和图像<br>执行空间 QC 和基础可视化 | `SP00-CellNiche-2025/utils/R/io.R` | 50 |

## Downstream statistics

| Module | Core Steps | Canonical Source | Sources |
|:---|:---|:---|---:|
| `downstream-statistics` | 定义比较设计<br>构建 pseudobulk 或邻域统计对象<br>执行差异表达/差异丰度 | `GZ/GZ06_GSEA/11_ESCC_RS_edgeR_GSEA.R` | 59 |
| `gene-set-scoring` | 准备 gene set<br>计算 signature score<br>比较 cell type/sample/condition | `GZ/GZ06_GSEA/06_GSVA.R` | 107 |
| `grn-regulon` | 构建 metacell 或表达输入<br>推断 regulon/TF module<br>计算 regulon activity/specificity | `SC00_GRN/R/IO.R` | 99 |
| `spatial-communication` | 构建 communication 输入<br>筛选 ligand-receptor/pathway<br>比较条件或空间邻近关系 | `SC00/GZ_CCC/project/liana_tutotrial/environ.ipynb` | 21 |
| `spatial-deconvolution` | 准备 reference 和 spatial query<br>估计 spot/bin cell type composition<br>回写比例或 label | `SC00/GZ_ST/scripts/04-deconv_RCTD.R` | 21 |
| `spatial-niche-domain` | 构建空间邻接/域模型<br>识别 niche/domain/hotspot<br>比较跨 slide 或 condition 的空间结构 | `SP00-CellNiche-2025/utils/R/io.R` | 38 |
| `trajectory-velocity` | 构建轨迹或 velocity 对象<br>推断 pseudotime/lineage<br>识别动态基因 | `SC00_TA/R/lineage.R` | 53 |

## Auxiliary visualization

| Module | Core Steps | Canonical Source | Sources |
|:---|:---|:---|---:|
| `visualization` | 选择展示变量<br>绘制 embedding/spatial/heatmap/network<br>导出图形 | `SC00_GRN/R/vd_plot.R` | 223 |
