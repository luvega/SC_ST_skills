---
title: "SCST 教材、课程与方法任务映射"
created: 2026-10-03
type: method-note
status: active
topics: [single-cell, spatial, textbook, task-routing]
source_files: [references/scst_chapters.json, references/book_migration_map.md]
related: []
wiki_role: method
source_count: 2
last_reviewed: 2026-10-03
claims: []
relations:
  - type: derived_from
    target: ../../references/scst_chapters.json
---

# SCST 教材、课程与方法任务映射

SC00/SP00 提供课程情境；WorkBuddy 2026 材料增加英文 OSCA/OSTA、Python Best Practices 与补充课程；原12章长正文提供可保留的方法稿。当前教材按研究任务组织25章，公开层保留自有方法叙述与官方引用，课程转录、译文和原始文件保留在本地来源层。

方法卡统一位于 `materials/markdown/code_library/methods/<task>.md`，task ID 与章级 tasks 一致。卡片连接源文件、候选 code unit、适用条件与 validation_status；章节通过 applies_to 指向它们。核心测试只支持指定 PBMC/Kang/Visium case IDs 的状态，专项方法仍需单独实测。

# SCST 25章研究任务映射

批准日期：2026-10-03。机器入口：`references/scst_chapters.json`。核心 R/Python 双入口覆盖基础 post-count、配对 pseudobulk 与空间基础，其余方法依据来源和独立验证状态复用。

| 章 | 研究任务 | active 正文 | 方法卡任务 | 旧稿 |
|:---|:---|:---|:---|:---|
| 01 研究问题、实验设计与统计单位 | 研究设计与数据入口 | `book/chapters/01-research-design/正文.md` | research-design, sample-metadata, statistical-unit | 01-introduction, 10-downstream-statistics |
| 02 从测序到 count：上游流程与三行分析模型 | 研究设计与数据入口 | `book/chapters/02-upstream-count-provenance/正文.md` | fastq-to-count, provenance, three-row-model | 03-three-row-model |
| 03 R/Python 可复现环境与项目组织 | 研究设计与数据入口 | `book/chapters/03-reproducible-environments/正文.md` | environment, reproducibility | 02-environment-objects |
| 04 表达对象、metadata 与 R/Python 互操作 | 研究设计与数据入口 | `book/chapters/04-data-objects-interoperability/正文.md` | object-io, load-data, interoperability | 02-environment-objects |
| 05 单细胞与单核 RNA 数据质量控制 | 单细胞基础分析 | `book/chapters/05-cell-quality-control/正文.md` | qc, doublet, ambient-rna | 04-scrna-core-workflow |
| 06 归一化、变换与高变基因选择 | 单细胞基础分析 | `book/chapters/06-normalization-feature-selection/正文.md` | normalization, feature-selection | 04-scrna-core-workflow |
| 07 降维、图构建与聚类 | 单细胞基础分析 | `book/chapters/07-reduction-clustering/正文.md` | dimensionality-reduction, clustering, visualization | 04-scrna-core-workflow |
| 08 细胞类型注释与标签复核 | 单细胞基础分析 | `book/chapters/08-cell-type-annotation/正文.md` | annotation, reference-mapping | 05-scanpy-anndata |
| 09 多样本与跨批次整合 | 单细胞基础分析 | `book/chapters/09-sample-integration/正文.md` | integration, batch-correction | 05-scanpy-anndata |
| 10 Pseudobulk 与样本层级差异表达 | 条件比较与机制假设 | `book/chapters/10-pseudobulk-differential-expression/正文.md` | pseudobulk, differential, differential-expression | 10-downstream-statistics |
| 11 细胞组成与差异丰度 | 条件比较与机制假设 | `book/chapters/11-differential-abundance/正文.md` | differential-abundance, composition | 10-downstream-statistics |
| 12 通路、基因集评分与基因程序 | 条件比较与机制假设 | `book/chapters/12-pathways-gene-programs/正文.md` | gene-set-scoring, pathway, gene-program | 06-seurat-bioconductor |
| 13 转录调控网络与扰动分析 | 条件比较与机制假设 | `book/chapters/13-grn-perturbation/正文.md` | grn-regulon, perturbation | 06-seurat-bioconductor |
| 14 轨迹、RNA velocity 与谱系证据 | 条件比较与机制假设 | `book/chapters/14-trajectory-velocity-lineage/正文.md` | trajectory-velocity, trajectory, lineage | 06-seurat-bioconductor |
| 15 单细胞配体受体通讯分析 | 条件比较与机制假设 | `book/chapters/15-single-cell-communication/正文.md` | communication, ligand-receptor | 10-downstream-statistics |
| 16 空间平台、观测单位与数据入口 | 空间组学分析 | `book/chapters/16-spatial-platforms-inputs/正文.md` | spatial, platform-selection, data-structure | 07-visium-hd |
| 17 空间 QC、图像、坐标、分割与可视化 | 空间组学分析 | `book/chapters/17-spatial-qc-geometry/正文.md` | spatial-qc, segmentation, image, spatial-visualization | 08-xenium-cosmx-codex, 07-visium-hd |
| 18 空间变异基因与空间 domain | 空间组学分析 | `book/chapters/18-spatial-genes-domains/正文.md` | spatial-variable-genes, spatial-domain | 09-joint-single-cell-spatial |
| 19 空间邻域、niche 与共定位 | 空间组学分析 | `book/chapters/19-spatial-neighborhood-niche/正文.md` | niche, neighborhood, colocalization | 09-joint-single-cell-spatial |
| 20 单细胞空间联合分析与解卷积 | 空间组学分析 | `book/chapters/20-spatial-reference-deconvolution/正文.md` | deconvolution, label-transfer, joint-analysis | 09-joint-single-cell-spatial |
| 21 空间样本层级统计与通讯 | 空间组学分析 | `book/chapters/21-spatial-statistics-communication/正文.md` | spatial-statistics, spatial-communication | 10-downstream-statistics |
| 22 多模态、CNV、ADT、ATAC 与免疫组库衔接 | 完整案例与复用 | `book/chapters/22-multimodal-links/正文.md` | multimodal, cnv, adt, atac, immune-repertoire | 01-introduction, 02-environment-objects |
| 23 多样本单细胞研究案例 | 完整案例与复用 | `book/chapters/23-multisample-case/正文.md` | multisample-case, workflow, case-study | 11-case-library |
| 24 空间与单细胞联合研究案例 | 完整案例与复用 | `book/chapters/24-spatial-joint-case/正文.md` | spatial-case, joint-case, case-study | 11-case-library |
| 25 代码模板、结果记录与分析 skill 使用 | 完整案例与复用 | `book/chapters/25-templates-skill-use/正文.md` | code-pattern, skill-routing, validation, code-promotion | 12-code-patterns-templates, 11-case-library |
