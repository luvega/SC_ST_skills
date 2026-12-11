---
title: Nature 2026｜跨器官和跨物种的肿瘤微环境图谱
created: 2026-12-12
type: method-note
status: active
topics: [scTME, TME, pan-cancer, orthologs, reference-mapping]
source_files:
  - https://doi.org/10.1038/s41586-026-11270-4
  - https://doi.org/10.5281/zenodo.23027610
  - https://doi.org/10.5281/zenodo.23029384
related: [workflow-routing.md]
wiki_role: method
source_count: 3
last_reviewed: 2026-12-12
claims: []
relations: []
---

# 跨器官和跨物种的肿瘤微环境图谱

Januszyk、Lu 等将人和小鼠的公开实体瘤单细胞数据分别构建为 TME 图谱。最终纳入 258 个数据集、3,381 个样本，涉及 42 种癌症。最容易移用的部分有两类。一类是用 `scTME` 给自己的 Seurat/SCE 对象做参考注释。另一类是借用作者的分层设计，先按父谱系整理图谱，再在样本层比较亚群构成或在谱系内比较跨物种同源。判断“保守”时，要分别问亚群标志是否相似、亚群比例方向是否一致、功能是否有独立验证。[原文及 Methods](https://doi.org/10.1038/s41586-026-11270-4) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/43052431/)

## 原始输入和代码版本

- **已有图谱。** 图谱归档提供人与小鼠分开的 10x HDF5 原始计数、feature/barcode、逐细胞 metadata 与 Harmony/UMAP 坐标。先看各物种的 MANIFEST，记录压缩分卷顺序与校验值。读取后用 cell ID 对齐 counts、metadata、embeddings，再查标签和样本键。可先用 R 包附带的小例子或[网页图谱](https://tmeatlas.stanford.edu)，无需先下载 33.9 GB 的全量归档。[数据归档](https://doi.org/10.5281/zenodo.23029384)
- **研究代码。** 论文把正式研究快照指向 Zenodo。该记录的元数据和 GitHub 发布标签均为 `v1.1.1`。本条目核查的 GitHub commit 为 `0e08397f36a3170618eb3c62c20795a70879da3f`，未逐文件比对 Zenodo ZIP。代码许可证为 MIT，重用实质代码时保留声明，各外部数据和先验模型按各自许可取用。[研究代码快照](https://doi.org/10.5281/zenodo.23027610) · [固定 GitHub 源树](https://github.com/michaeljanuszyk/scTME/tree/0e08397f36a3170618eb3c62c20795a70879da3f) · [MIT 许可证](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/LICENSE.md)
- **自己的项目。** 构建图谱需要每样本的原始整数 counts 和可连接的 `donor_id`、`sample_id`、`study_id`、`species`、器官、癌种、`site`、分选方式与可得的分期/疗效。小鼠另保留模型与处理；比较肿瘤、癌旁和非肿瘤时保留三种身份，经设计核对后再决定是否合并。只做参考注释至少需要可追溯的基因 ID 和细胞 ID。作者代码涉及 R、Seurat/SeuratWrappers、BPCells、SingleR、zellkonverter 及 Python Scrublet、scVI、scIB；具体依赖随模块变化。论文 Methods 与仓库 README 对部分包（如 biomaRt）的版本记录不同，复现时为所选分支单独锁版本。[环境说明](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/README.md)

## 拆分可复用的分析

| 任务 | 论文的做法与输出 | 源码入口及适配点 |
|:---|:---|:---|
| 大规模图谱整合 | 样本级 QC 和 Scrublet 后按 study 建 BPCells 磁盘矩阵。作者以 leverage score 按数据集抽 1,000 个 sketch 细胞，比较 Harmony、FastMNN 和 scVI，批次键为 study，把降维和标签投影回全量。 | [人图谱脚本](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_generate_atlas/tmeMetaAnalysis_human.R) · [小样本准备](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_generate_atlas/exampleSetup.R)。先用 2–3 个研究做 dry run，核对 counts 是否仍为整数、投影后 cell ID 是否对齐，以及 donor/study 混合与已知谱系标志是否同时保留。大规模后端及 v5 layers 在包版本间可能变动。 |
| 父谱系注释和亚群纯化 | 结合标志、SingleR、scATOMIC 和 inferCNV 等做初筛。取三个整合结果中命中某谱系的细胞并集，再只在该谱系内反复归一化、重聚类和移除混入簇，最后写回全图谱。保留局部的 `parent_lineage` 和 `subpopulation` 两级标签。 | [`code/tmeCore.R`](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/tmeCore.R) 的 `combineIntegration()`、`iterativeFilter()` 和 [`runInferCnv.R`](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_analyze_atlas/runInferCnv.R)。保留各方法原标签及每轮排除原因；inferCNV 给拷贝数变化证据，肿瘤身份还须核对参考细胞、标志与独立证据。 |
| 构成与临床分组 | 在每个样本先算“某亚群数 ÷ 该样本父谱系细胞数”。进入分析的样本有超过 30 个该谱系细胞，纳入样本中没检出的亚群按 0 计。原分析用该分母平方根加权的 Welch 检验，并按父谱系做 BH。 | [`calculate_enrichment()`](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_analyze_atlas/subpopulationEnrichment.R) 接受 Seurat 或细胞 metadata，输出各组有效样本数、加权均值、fold、区间和 P 值。该脚本带顶层出图/读数流程，先读输入设置。患者有配对样本或多切片时，保留 `donor_id` 并以配对或患者层模型做主分析。癌种、study、组织部位和分选可以混杂构成；检查留一研究、癌种分层和最少细胞阈值的敏感性。 |
| 跨物种映射 | 按父谱系将小鼠基因转换为人同源基因，共享特征上再整合，并用物种间标签共现及锚点转移复核。适合检验共享状态候选。 | [`runCombineIntegrationBetweenSpecies()`](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_analyze_atlas/runCombineIntegrationBetweenSpecies.R) 读取两个 Seurat 的 RNA counts，输出带物种信息的合并对象。发布版会保留每个重复人同源符号的第一行。移用时记录一对多或多对一、保留比例和失去的标志，优先核对高置信一对一映射。论文的 Harmony 和 `FindTransferAnchors()`/`TransferData()` 需另接，比较同谱系内的原始标记、study 支持度及匹配方向。 |
| 通路、调控、通讯 | SCENIC 从转录数据估计 regulon AUC，scMetabolism 基于 KEGG/AUCell 评分。CellChat 用亚群标签先筛网络，NicheNet 再从指定 sender/receiver 优先排序配体与接收群靶基因。 | [SCENIC](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_analyze_atlas/runScenic.R) · [scMetabolism](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_analyze_atlas/runScMetabolism.R) · [CellChat](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_analyze_atlas/runCellChat.R) · [NicheNet](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_analyze_atlas/runNicheNet.R)。NicheNet 还需 `degs`、两份先验 RDS 和明确的细胞标签列；在自己的研究中以样本层比较形成 receiver 基因集，先检查表达、先验覆盖和 donor 稳定性。调控 AUC、通路分数与通讯优先级保留为模型输出。 |
| 外部空间核对 | 用带本研究 CAF 亚群的 scRNA 参考对公开胰腺癌 Xenium 切片做标签转移。使用谱系和面板共享基因，先建立锚点，再检查标记转录本与细胞标注的空间分布。 | 来源为论文 Methods 的 **Analysis of publicly available Xenium data**，发布版 scTME 树中未定位到对应分析笔记本。作者报告 NiCo 1.1.0、Leiden 0.7、空间离散度 cutoff 0.15，函数为 `find_anchor_cells_between_ref_and_query()` 和 `nico_based_annotation()`。先核对 panel 标志覆盖、低置信标签和绝对坐标。Scanpy 归一化步骤以实际版本接口为准，论文所写 “SCTransform from Scanpy” 不应直接作函数调用。[NiCo 教程](https://github.com/ankitbioinfo/nico_tutorial) · [10x Xenium 数据](https://www.10xgenomics.com/datasets/pancreatic-cancer-with-xenium-human-multi-tissue-and-cancer-panel-1-standard) |
| 外部 bulk 和临床关联 | TCGA 模块先用单细胞亚群作为 CIBERSORTx 参考，按癌种解卷积，再以 Cox 估计关联并跨癌种汇总。 | 依据 Methods 与补表 9，发布版源码树未定位到完整 TCGA runner。自有数据分析需保存 deconvolution 与 endpoint 表、核对 patient ID、事件与删失、癌种、协变量及模型假设。单细胞捕获构成、bulk 解卷积估计和组织空间富集各有分母。 |

## 先试参考注释

下面的入口使用作者包接口，假设 `query.rds` 是一个小型 Seurat 或 SingleCellExperiment 对象。单细胞注释需要共同的基因符号和 RNA log 表达。Seurat 先设置 `RNA` assay，若没有 log data 则准备好再转换，尤其检查多 samples 的 layers。SCE 明确准备 `logcounts`，函数对 SCE 直接读取该层。控制输入不超 50,000 个细胞，或按明确规则先行取样并记录 ID。需要按簇预测时，可把 `clusters = NULL` 换成一个 metadata 列名。`return.details = TRUE` 同时留存 SingleR 的分数与剪枝信息，便于把低置信、参考未覆盖的细胞留待审核。[作者函数源码](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/R/predictions.R) · [作者注释示例](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/vignettes/scTME_vignette_v2.Rmd)

```r
# 在独立的 R / Bioconductor 环境准备依赖和固定版 scTME。
# BiocManager::install(c("SingleR", "SingleCellExperiment"))
# remotes::install_github("michaeljanuszyk/scTME@0e08397f36a3170618eb3c62c20795a70879da3f")

query <- readRDS("query.rds")
stopifnot(inherits(query, "Seurat") || inherits(query, "SingleCellExperiment"))
if (inherits(query, "Seurat")) {
  query <- SeuratObject::`DefaultAssay<-`(query, value = "RNA")
  query <- Seurat::NormalizeData(query, verbose = FALSE)
}
if (inherits(query, "SingleCellExperiment")) {
  stopifnot("logcounts" %in% SummarizedExperiment::assayNames(query))
}
stopifnot(!anyDuplicated(colnames(query)), ncol(query) <= 50000L)
set.seed(2026)
result <- scTME::scTME(obj = query, clusters = NULL, level = 2L,
                      return.details = TRUE)
predictions <- result$cluster.level.details
stopifnot(identical(rownames(predictions), colnames(query)))
saveRDS(predictions, "sctme_prediction_scores.rds")
write.csv(data.frame(cell_id = rownames(predictions), label = predictions$labels,
                     pruned_label = predictions$pruned.labels),
          "sctme_predictions.csv", row.names = FALSE)
```

## 核对边界

- `validation_status: source-reviewed-not-run`。固定提交的 13 份 R 源码和上面的入口完成 R `parse()`。本机当前环境缺少 scTME、SingleR 和 SingleCellExperiment，未运行原论文图谱、包推断、NiCo 或 TCGA 模型。
- 冻结版鼠图谱脚本调用 `source('tmeFunctions.R')`，而该提交提供的共用文件为 `code/tmeCore.R`。移用前核对函数依赖和运行目录，保留自己的补丁与环境。图谱构建和附带例子需要的时间、存储和输入与已下载 atlas 的查询不同。发布版的预测在超过 `max.cells` 时实际只保留抽中的查询列，先以 cell ID 核对再回填，避免把短向量贴给全对象。[鼠图谱源文件](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/code/code_to_generate_atlas/tmeMetaAnalysis_mouse.R) · [注释源码](https://github.com/michaeljanuszyk/scTME/blob/0e08397f36a3170618eb3c62c20795a70879da3f/R/predictions.R)
- 公开 Xenium 资料的供体数是 1。空间上的标签和标记共现只说明该切片中的分布。论文的免疫荧光、CODEX、基质和扰动是单独的外部证据；其中 CAF bulk 的九个文库来自一个供体细胞池分装，供体层重复数为 1。不要把染色共现作为直接通讯证据，或把培养孔数当独立供体数。[10x 样本范围](https://www.10xgenomics.com/datasets/pancreatic-cancer-with-xenium-human-multi-tissue-and-cancer-panel-1-standard) · [Nature Methods](https://doi.org/10.1038/s41586-026-11270-4)
- 公开原始流程排除了血液和中枢神经系统肿瘤，并受到公开数据的技术、组织和分选选择影响。罕见细胞、未知状态和参考外组织应保留待定标签。跨癌种与跨物种的对应结论优先看分层复核和样本覆盖。
