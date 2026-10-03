---
title: G Bioinform 代码逻辑模式种子
created: 2026-06-22
type: code-pattern
status: generated
topics: [bioinform-code, code-patterns, single-cell, spatial-transcriptomics]
source_files: [materials/markdown/bioinform_code_logic/logic_units.jsonl]
related: [../knowledge/methods/bioinform_code_logic_method_map.md]
wiki_role: code
source_count: 12
last_reviewed: 2026-06-22
claims: []
relations:
  - type: derived_from
    target: ../materials/markdown/bioinform_code_logic/logic_units.jsonl
---

# G Bioinform 代码逻辑模式种子

这些条目是去重后的流程/模块级 pattern seeds，不是 runner-backed workflow。`validation_status` 未达到 smoke test 前保持 `generated` 或 `needs_review`。

## `fastq-to-count`

- analysis_row: `FASTQ-to-count`
- language: `notebook, python, r`
- frameworks: `STARsolo, Scanpy/AnnData, Seurat, scVelo`
- canonical_source: `SC00/04_GZ_STARsolo/GZ_scrna-upstream/R/IO.R`
- source_count: 10
- validation_status: `generated`
- required_inputs: FASTQ files, chemistry or whitelist, reference genome
- core_steps: 配置 barcode/UMI 和参考基因组 -> 生成 count matrix -> 保留 feature/barcode metadata
- outputs: count matrix, feature/barcode tables, run manifest

## `post-count-qc`

- analysis_row: `Post-count QC/annotation/UMAP`
- language: `notebook, python, r, rmd`
- frameworks: `CellChat, CosMx, Harmony, LIANA, ProjectSVR, RCTD, SCENIC/pySCENIC, STARsolo, Scanpy/AnnData, Seurat, SingleCellExperiment, Symphony, Visium, cell2location, scIB, scVI/totalVI, scVelo`
- canonical_source: `SP00-CellNiche-2025/utils/R/qc.R`
- source_count: 140
- validation_status: `generated`
- required_inputs: count matrix, sample metadata, raw counts
- core_steps: 读取对象 -> 计算 QC 指标 -> 归一化和高变基因 -> PCA/UMAP/聚类
- outputs: QC-passed object, cluster labels, UMAP coordinates

## `annotation-integration`

- analysis_row: `Post-count QC/annotation/UMAP`
- language: `notebook, python, r, rmd`
- frameworks: `CellChat, CosMx, Harmony, LIANA, NicheNet, ProjectSVR, RCTD, SCENIC/pySCENIC, STARsolo, Scanpy/AnnData, Seurat, SingleCellExperiment, Symphony, Visium, cell2location, scIB, scVI/totalVI, scVelo`
- canonical_source: `SC00_RM/R/symphony_utils.R`
- source_count: 159
- validation_status: `generated`
- required_inputs: QC-passed object, reference labels or marker genes, batch/sample metadata
- core_steps: 寻找 marker 或参考标签 -> 执行 batch correction/reference mapping -> 回写 cell type 和整合 embedding
- outputs: annotated object, integration embedding, marker table

## `trajectory-velocity`

- analysis_row: `Downstream statistics`
- language: `notebook, python, r, rmd`
- frameworks: `Harmony, SCENIC/pySCENIC, STARsolo, Scanpy/AnnData, Seurat, scIB, scVelo`
- canonical_source: `SC00_TA/R/lineage.R`
- source_count: 53
- validation_status: `generated`
- required_inputs: QC-passed object, cluster/cell type labels, spliced/unspliced or lineage features
- core_steps: 构建轨迹或 velocity 对象 -> 推断 pseudotime/lineage -> 识别动态基因
- outputs: pseudotime vector, lineage assignment, dynamic gene table

## `grn-regulon`

- analysis_row: `Downstream statistics`
- language: `notebook, python, r, rmd`
- frameworks: `Harmony, LIANA, ProjectSVR, SCENIC/pySCENIC, Scanpy/AnnData, Seurat, SingleCellExperiment, scVelo`
- canonical_source: `SC00_GRN/R/IO.R`
- source_count: 99
- validation_status: `generated`
- required_inputs: expression matrix, TF/regulon database, cell metadata
- core_steps: 构建 metacell 或表达输入 -> 推断 regulon/TF module -> 计算 regulon activity/specificity
- outputs: regulon activity matrix, TF module table, network plot

## `gene-set-scoring`

- analysis_row: `Downstream statistics`
- language: `notebook, python, r, rmd`
- frameworks: `Harmony, LIANA, ProjectSVR, SCENIC/pySCENIC, STARsolo, Scanpy/AnnData, Seurat, SingleCellExperiment, Symphony, Visium, cell2location, scVI/totalVI, scVelo`
- canonical_source: `GZ/GZ06_GSEA/06_GSVA.R`
- source_count: 107
- validation_status: `generated`
- required_inputs: expression object, gene sets or signatures, cell/sample labels
- core_steps: 准备 gene set -> 计算 signature score -> 比较 cell type/sample/condition
- outputs: score matrix, enrichment table, signature plots

## `downstream-statistics`

- analysis_row: `Downstream statistics`
- language: `notebook, r, rmd`
- frameworks: `Harmony, LIANA, NicheNet, ProjectSVR, SCENIC/pySCENIC, Scanpy/AnnData, Seurat, SingleCellExperiment, Symphony, scVI/totalVI, scVelo`
- canonical_source: `GZ/GZ06_GSEA/11_ESCC_RS_edgeR_GSEA.R`
- source_count: 59
- validation_status: `generated`
- required_inputs: QC-passed object, condition labels, sample/donor statistical unit
- core_steps: 定义比较设计 -> 构建 pseudobulk 或邻域统计对象 -> 执行差异表达/差异丰度
- outputs: DE table, DA table, comparison plots

## `spatial-io-qc`

- analysis_row: `Post-count QC/annotation/UMAP`
- language: `notebook, python, r, rmd`
- frameworks: `CellChat, CosMx, Harmony, LIANA, ProjectSVR, RCTD, SCENIC/pySCENIC, Scanpy/AnnData, Seurat, SingleCellExperiment, Symphony, Visium, cell2location, scVI/totalVI`
- canonical_source: `SP00-CellNiche-2025/utils/R/io.R`
- source_count: 50
- validation_status: `generated`
- required_inputs: spatial count matrix, coordinates, image or segmentation metadata
- core_steps: 读取空间对象 -> 校验坐标和图像 -> 执行空间 QC 和基础可视化
- outputs: spatial object, coordinate table, QC plots

## `spatial-deconvolution`

- analysis_row: `Downstream statistics`
- language: `notebook, r, rmd`
- frameworks: `CosMx, Harmony, ProjectSVR, RCTD, Scanpy/AnnData, Seurat, SingleCellExperiment, Symphony, Visium, cell2location, scVI/totalVI`
- canonical_source: `SC00/GZ_ST/scripts/04-deconv_RCTD.R`
- source_count: 21
- validation_status: `generated`
- required_inputs: spatial object, single-cell reference, cell type labels
- core_steps: 准备 reference 和 spatial query -> 估计 spot/bin cell type composition -> 回写比例或 label
- outputs: cell type proportion matrix, deconvolution plots, mapped spatial object

## `spatial-niche-domain`

- analysis_row: `Downstream statistics`
- language: `notebook, python, r, rmd`
- frameworks: `CellChat, CosMx, Harmony, LIANA, NicheNet, RCTD, Scanpy/AnnData, Seurat, SingleCellExperiment, Symphony, Visium, scVI/totalVI`
- canonical_source: `SP00-CellNiche-2025/utils/R/io.R`
- source_count: 38
- validation_status: `generated`
- required_inputs: spatial object, coordinates, cell type or expression features
- core_steps: 构建空间邻接/域模型 -> 识别 niche/domain/hotspot -> 比较跨 slide 或 condition 的空间结构
- outputs: niche/domain labels, co-occurrence table, spatial domain plots

## `spatial-communication`

- analysis_row: `Downstream statistics`
- language: `notebook, r, rmd`
- frameworks: `CellChat, CosMx, LIANA, NicheNet, SCENIC/pySCENIC, Scanpy/AnnData, Seurat, SingleCellExperiment, Symphony`
- canonical_source: `SC00/GZ_CCC/project/liana_tutotrial/environ.ipynb`
- source_count: 21
- validation_status: `generated`
- required_inputs: annotated single-cell or spatial object, ligand-receptor database, sender/receiver labels
- core_steps: 构建 communication 输入 -> 筛选 ligand-receptor/pathway -> 比较条件或空间邻近关系
- outputs: LR pair table, pathway activity table, communication network plot

## `visualization`

- analysis_row: `Auxiliary visualization`
- language: `notebook, python, r, rmd`
- frameworks: `CellChat, CosMx, Harmony, LIANA, NicheNet, ProjectSVR, RCTD, SCENIC/pySCENIC, STARsolo, Scanpy/AnnData, Seurat, SingleCellExperiment, Symphony, Visium, cell2location, scIB, scVI/totalVI, scVelo`
- canonical_source: `SC00_GRN/R/vd_plot.R`
- source_count: 223
- validation_status: `generated`
- required_inputs: analysis object, feature/label metadata
- core_steps: 选择展示变量 -> 绘制 embedding/spatial/heatmap/network -> 导出图形
- outputs: figures, plot-ready tables
