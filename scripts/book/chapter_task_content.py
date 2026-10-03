"""Authored research-task prose and source routing for the 2026 SCST edition.

Only short method examples are authored here; external books stay in provenance.
The migration tool reuses the existing chapter prose in addition to these sections.
"""

from __future__ import annotations

BEST = "sc-best-practices_ebook/"
OSTA = "OSTA_Book/"

SOURCES = {
    "01": [BEST + "01_Introduction/02_Single-cell_RNA_sequencing.md", BEST + "05_Dealing_with_conditions/01_Differential_gene_expression_analysis.md"],
    "02": [BEST + "01_Introduction/03_Raw_data_processing.md", OSTA + "02_Sequencing_based_Platforms/02_Reads_to_Counts.md"],
    "03": [BEST + "01_Introduction/06_Interoperability.md", "课程素材/wolai导入/整理/00_预备课｜构建可复现分析环境：Agent 时代的 pixi 工作流.md"],
    "04": [BEST + "01_Introduction/04_Fundamental_data_structures_and_frameworks.md", BEST + "01_Introduction/06_Interoperability.md", OSTA + "01_Background/08_Python_Interoperability.md"],
    "05": [BEST + "02_Preprocessing_and_visualization/01_Quality_Control.md"],
    "06": [BEST + "02_Preprocessing_and_visualization/02_Normalization.md", BEST + "02_Preprocessing_and_visualization/03_Feature_selection.md"],
    "07": [BEST + "02_Preprocessing_and_visualization/04_Dimensionality_Reduction.md", BEST + "03_Identifying_cellular_structure/01_Clustering.md"],
    "08": [BEST + "03_Identifying_cellular_structure/02_Annotation.md"],
    "09": [BEST + "03_Identifying_cellular_structure/03_Data_integration.md"],
    "10": [BEST + "05_Dealing_with_conditions/01_Differential_gene_expression_analysis.md"],
    "11": [BEST + "05_Dealing_with_conditions/02_Compositional_analysis.md"],
    "12": [BEST + "05_Dealing_with_conditions/03_Gene_set_enrichment_and_pathway_analysis.md"],
    "13": [BEST + "06_Modeling_mechanisms/01_Gene_regulatory_networks.md", BEST + "05_Dealing_with_conditions/04_Perturbation_modeling.md"],
    "14": [BEST + "04_Inferring_trajectories/01_Pseudotemporal_ordering.md", BEST + "04_Inferring_trajectories/02_RNA_velocity.md", BEST + "04_Inferring_trajectories/03_Lineage_tracing.md"],
    "15": [BEST + "06_Modeling_mechanisms/02_Cell-cell_communication.md"],
    "16": [OSTA + "01_Background/07_Example_Datasets.md", OSTA + "02_Sequencing_based_Platforms/01_Introduction.md"],
    "17": [OSTA + "01_Background/08_Python_Interoperability.md", OSTA + "03_Imaging_based_Platforms/02_Segmentation.md", OSTA + "03_Imaging_based_Platforms/03_Quality_Control.md"],
    "18": [BEST + "09_Spatial_omics/04_Spatially_variable_genes.md", BEST + "09_Spatial_omics/03_Spatial_domains.md", OSTA + "04_Platform_Independent_Analyses/04_Feature_Selection_Testing.md"],
    "19": [BEST + "09_Spatial_omics/02_Neighborhood_analysis.md", OSTA + "03_Imaging_based_Platforms/05_Neighborhood_Analysis.md"],
    "20": [BEST + "09_Spatial_omics/05_Spatial_deconvolution.md", OSTA + "02_Sequencing_based_Platforms/05_Deconvolution.md"],
    "21": [OSTA + "04_Platform_Independent_Analyses/06_Spatial_Statistics.md", OSTA + "05_Multiple_Sample_Analyses/01_Differential_Spatial_Patterns.md", OSTA + "05_Multiple_Sample_Analyses/02_Differential_Colocalization.md"],
    "22": [BEST + "12_Multimodal_integration/01_Paired_integration.md", BEST + "08_Chromatin_Accessibility/02_Quality_Control.md", BEST + "10_Surface_protein/02_Normalization.md", BEST + "11_Adaptive_immune_receptor_repertoire/02_Clonotype_analysis.md"],
    "23": [BEST + "05_Dealing_with_conditions/01_Differential_gene_expression_analysis.md", BEST + "03_Identifying_cellular_structure/03_Data_integration.md"],
    "24": [OSTA + "01_Background/07_Example_Datasets.md", OSTA + "06_Cross_Platform_Analyses/03_Workflow_Xenium_Visium.md", BEST + "09_Spatial_omics/05_Spatial_deconvolution.md"],
    "25": [BEST + "01_Introduction/06_Interoperability.md"],
}

# (old chapter slug, numbered source-section prefixes); copied from the immutable
# pre-migration snapshot and kept in the original legacy directories as well.
INHERITED = {
    "01": [("10-downstream-statistics", ["10.1"])],
    "02": [("03-three-row-model", ["3.1", "3.2", "3.3", "3.8", "3.9"])],
    "03": [("02-environment-objects", ["2.1"])],
    "04": [("02-environment-objects", ["2.2", "2.3", "2.4", "2.5"])],
    "05": [("04-scrna-core-workflow", ["4.1", "4.2", "4.3", "4.5", "4.6"])],
    "06": [("04-scrna-core-workflow", ["4.4"])],
    "07": [],
    "08": [("05-scanpy-anndata", ["5.1", "5.2", "5.3"]), ("10-downstream-statistics", ["10.2"])],
    "09": [("05-scanpy-anndata", ["5.4"])],
    "10": [("10-downstream-statistics", ["10.3"])],
    "11": [("10-downstream-statistics", ["10.4"])],
    "12": [("06-seurat-bioconductor", ["6.1", "6.2", "6.3"])],
    "13": [("06-seurat-bioconductor", ["6.4"])],
    "14": [("06-seurat-bioconductor", ["6.5"])],
    "15": [],
    "16": [("07-visium-hd", ["7.1", "7.2", "7.4", "7.5"])],
    "17": [("08-xenium-cosmx-codex", ["8.1", "8.2", "8.3", "8.4", "8.5", "8.6", "8.7"])],
    "18": [("09-joint-single-cell-spatial", ["9.7"])],
    "19": [("09-joint-single-cell-spatial", ["9.6"])],
    "20": [("09-joint-single-cell-spatial", ["9.1", "9.2", "9.3", "9.4", "9.5", "9.8"])],
    "21": [("10-downstream-statistics", ["10.5", "10.6"])],
    "22": [("01-introduction", ["1.5"])],
    "23": [("11-case-library", ["11.1", "11.4", "11.6", "11.7"])],
    "24": [("11-case-library", ["11.5"])],
    "25": [],
}

# Each chapter has task-specific original prose, rather than a shared thin stub.
NOTES = {}

NOTES["01"] = {
"lead": "研究设计决定单细胞和空间分析能够回答哪一类问题。开始写代码前，先把目标写成可检验的比较：比较对象是谁，条件如何定义，哪些样本提供独立重复，表达、组成、位置或谱系中的哪一种变化是主要结果。平台、包名和可视化形式应在这些条件明确后选择。",
"sections": [
("把研究问题转成可分析的对象", "同一组数据可以用于构建细胞图谱，也可以用于研究条件差异，两种用途需要不同的证据。图谱任务先描述细胞类型和状态；条件比较需要多个独立供体或样本，并保存处理、疾病、时间和批次信息。若目标是寻找候选互作或调控机制，应说明输入支持的是表达关联、空间接近、动态方向还是扰动响应。\n\n输入清单至少包括 count matrix、gene identifiers、cell/spot identifiers、sample metadata 和原始数据来源。metadata 中的 sample_id 表示具体实验样本，donor_id 表示生物个体，condition 表示比较条件，batch 表示技术处理批次。切片、FOV 和技术重复应另列。一个 donor 可以贡献多个 sample；把两者合并会破坏配对关系或高估样本量。"),
("独立重复、配对设计与混杂", "生物学重复由研究设计定义。一个切片中的多个 ROI、一名患者中的许多细胞和连续组织切片可以提供空间或细胞分辨率，但不能直接算成许多个体。条件与批次完全重合时，整合模型可以改变表示空间，却不能补出缺失的条件内重复。此时需要缩小结论范围或补实验，而不能用批次混合的 UMAP 解除混杂。\n\nKang 教学数据是 8 个供体在未刺激和 IFN-β 刺激条件下的配对测量，形成 16 个供体条件样本。它适合讲解 sample=donor×condition 和配对 pseudobulk；PBMC3K 是单供体基础流程案例，不适合承担条件差异推断。空间基础案例中的一个 Visium capture area 同样只能演示对象审计和描述性空间分析。"),
("先确定主结果，再安排分析顺序", "若主要结果是表达差异，先规定 cell type、contrast、原始 counts 聚合和统计模型；若主要结果是组成差异，先规定样本中的细胞计数及其分母；若主要结果是空间邻域，先规定距离尺度、组织窗口和跨切片比较方式。探索性结果可以改变后续假设，但应记录提出假设的过程，避免把探索后挑出的最强结果写成预先指定的验证。\n\n建议先做 sample×condition 交叉表，检查各条件中的供体数，再检查 cell type 在每个样本中的覆盖。配对设计检查同一供体是否拥有两条件；空间设计检查 patient→section→ROI/FOV 的层级。保存比较设计表、纳入排除规则和预期输出表名，随后分别进入 QC、注释和样本层级统计。"),
("设计审查的输出与停止条件", "设计审查输出应包含 sample sheet、对照与比较条件、独立重复单位、技术批次、配对变量、主要终点和允许解释。缺 donor/condition、只有一组独立样本、条件与 batch 完全混杂、或者 raw counts 无法恢复时，仍可完成对象与来源审计，但不能给出可靠的条件效应检验。\n\n模型拟合前还应检查 design matrix 是否满秩。使用 sample_id 固定效应并同时检验与它一一对应的 condition 往往会使设计不可估计。配对设计通常保留 donor 因子并检验 condition；具体模型仍需根据真实重复和缺失情况审核。"),
],
"goal": ["区分 cell/spot 观测与生物学重复。", "把研究目标写成 contrast 和 metadata 要求。", "识别配对、层级与条件批次混杂。"],
"boundary": "条件比较需要真实独立重复；更多细胞、更多 spots 或更漂亮的整合图不能替代它们。候选机制需由扰动、组织学或其他实验继续验证。",
}

NOTES["02"] = {
"lead": "FASTQ-to-count 处理测序读段、barcode、UMI 和参考注释，输出 count matrix。post-count 层处理 QC、表示空间和标签；downstream statistics 层处理样本之间的差异与解释。三个层级的输入、输出和验收应分列。",
"sections": [
("上游入口需要哪些材料", "上游入口包括 FASTQ 清单、read layout、chemistry、barcode whitelist、参考基因组、gene annotation 和 sample sheet。scRNA 与 snRNA 对 intronic reads 的处理可以不同；记录 aligner/quantifier、软件版本、参考构建版本和 count 配置，才能解释下游对象中 counts 的含义。公开数据只有矩阵时，应把上游状态写成来源提供，不能补写本地 FASTQ 处理。"),
("选择上游路线与检查输出", "10x 数据可以从平台提供的 Cell Ranger/Space Ranger 输出进入；其他体系需要与建库方案匹配的 barcode/UMI 提取和定量流程。Visium 的读段到矩阵还连接组织图像、spot/bin 地址和 scale factors；成像空间平台则常从 molecules、segmentation 与 cell-feature table 开始，不能强制套成同一 FASTQ 工作流。\n\n最小上游验收包括样本名称、读段配对、参考注释、映射及 barcode/UMI 指标、raw/filtered matrix 路径和 feature/barcode 一致性。filtered matrix 是平台细胞判定的结果；需要 empty-droplet 或 ambient 分析时，必须确认 unfiltered matrix 仍可获得。"),
("在三个层级之间交接", "Row 1 的交接物是 counts 与 provenance；Row 2 的交接物是保留 counts 的 QC 对象、标签和参数记录；Row 3 的交接物是样本层级的设计和结果表。修改 QC 阈值、标签或批次表示后，应记录哪些下游结果需要重算。不能用一个 final.rds/final.h5ad 覆盖所有中间对象后仍声称可以追踪每一步。\n\n目录中分别保留输入清单、参数、对象检查和运行日志。后续章节的代码默认从矩阵层开始，PBMC、Kang、Visium 核心小数据测试并不执行本章完整 FASTQ 路线。它们验证 Row 2 或 Row 3 的特定入口，不能自动晋级 Row 1。"),
("来源追踪与失败处理", "FASTQ 缺失、对象参考版本不明、barcodes 在合并后重复、genes 在不同注释间无法对应时，应先生成问题清单。参考版本不一致不宜通过简单字符串截断解决；需要记录 ID 映射来源和一对多处理规则。数据下载失败时保留 URL、时间和错误信息，不用另一个同名案例替换后沿用原 case_id。"),
],
"goal": ["明确三行模型的输入输出。", "区分 raw/filtered counts 与上游技术来源。", "为 count 对象建立 provenance record。"],
"boundary": "计数正确性、细胞质量与生物解释分别验收。post-count smoke test 不证明 FASTQ 处理、参考构建或成像分割正确。",
}

NOTES["03"] = {
"lead": "可复现环境需要把依赖、版本、平台和执行入口放在同一项目记录中。R 与 Python 可以分别运行，再通过稳定文件格式交换对象；复杂的 R/Python 互操作应在基础入口跑通后加入。",
"sections": [
("项目环境与语言分工", "本书以 Seurat 作为 R 基础教学入口，以 Scanpy/AnnData 作为 Python 基础入口；SingleCellExperiment、SpatialExperiment、edgeR、DESeq2 等用于对象和统计专项。选择语言时先看任务、对象和已验证素材，不要求每个算法都翻译成两种语言。对照案例中的两语言实现应共享底层 counts 和 metadata。"),
("锁定依赖、平台与随机性", "Python 的环境记录应包含 Python、Scanpy、AnnData、numpy、scipy、pandas 和图/聚类依赖；R 应记录 R、Bioconductor、Seurat 及实际统计包版本。锁文件描述可重建依赖，sessionInfo 和 package versions 描述本次实际运行。两者不能相互代替。\n\npixi 课程中的 linux-64/osx-arm64 示例不能直接认定适用于当前 Windows。平台相关依赖、外部编译工具、GPU/CUDA 和 R/Python 桥接需要独立检查。UMAP、图聚类、神经网络和抽样步骤记录 seed、线程及设备；相同 seed 也不保证不同语言得到完全相同的坐标或 cluster ID。"),
("让运行入口与分析对象解耦", "把 input、metadata、output_dir 和参数作为入口，而不是在脚本中写死私人盘符。数据和输出留在本地 outputs，脚本、环境说明和小型参数文件保留在可追踪层。执行前检查文件存在、可写目录和关键包；执行失败应写出 blocker 和非零退出状态，而不是生成空结果表表示成功。\n\n第一次运行先验收数据读取和对象审计，再运行 QC 和统计。下载、环境、矩阵读取、模型拟合与结果写出是不同的失败阶段，应在日志中明确。图像渲染失败也不能掩盖已有表格，统计失败也不能通过只输出 UMAP 视为流程完成。"),
("核心案例的环境验收", "PBMC 基础、配对 pseudobulk、Visium 对象审计各自列出最小依赖。基础环境不应默认安装所有轨迹、GRN、空间解卷积和 GPU 包。验收时保存实际命令、版本、数据来源、输出文件和退出码；旧记录只说明当时的环境，不能直接推断新环境状态。"),
],
"goal": ["记录依赖锁定与本次实际版本。", "建立独立的 R/Python 运行入口。", "把失败定位到环境、数据或方法阶段。"],
"boundary": "包安装成功不等于案例已跑通；案例已跑通不等于可在任意平台、任何数据或所有算法中复用。",
}

NOTES["04"] = {
"lead": "表达对象把矩阵、观测 metadata、feature metadata 和派生结果组织在一起。复用代码时先审计这些字段的语义，再决定是否转换对象或进入特定算法。",
"sections": [
("矩阵方向与 assay/layer 语义", "Seurat、SingleCellExperiment、SpatialExperiment 常采用 gene×cell/spot；AnnData 通常采用 cell/spot×gene。counts 应保存原始非负计数，log-normalized data、scaled data、residuals 和 corrected embeddings 分别存储。AnnData.raw 是一个快照容器，其存在不保证保存的是 raw counts；应明确使用 layers['counts'] 等字段。\n\n检查 feature ID、gene symbol 和重复名称处理。人类与小鼠线粒体前缀、Ensembl 与 symbol、靶向 panel 与全转录组不能用同一规则无条件匹配。metadata 的行名需要严格对应对象的 barcode，不能依靠文件行序隐式连接。"),
("对象转换保留哪些信息", "R/Python 互操作可以使用 anndataR、zellkonverter、reticulate 或明确的矩阵/表文件。转换后的审计包括 shape、barcode order、feature ID、count sum、稀疏结构、分类变量及 levels、assay/layer 名称和 embedding。Seurat v5 的分层 assay 与旧式 slot 访问不同；代码应按所需 layer 显式读取。\n\n空间对象还要检查 coordinates、坐标单位、坐标轴方向、image metadata 和 scale factors。SPE→AnnData 的普通表达转换不会自动确保图像完整；空间坐标可能被放在 reducedDim 中，需要明确写入 obsm['spatial']。回写时以 barcode 连接，避免坐标和矩阵因排序不同错位。"),
("共享底层数据的双语言对照", "PBMC3K 的两语言对照使用相同 counts、gene IDs 和 barcodes；配对 pseudobulk 使用同一 metadata 和样本组合；Visium 使用同一数据 archive、坐标和图像缩放。对照的第一项是输入一致性，随后才比较 QC、聚合或表达变换。cluster 编号和 UMAP 方向不适合作为等价验收。\n\n保存对象字段表、矩阵语义表和转换前后审计。若目标包要求 dense matrix，先估计存储量；空间 HD 与大图谱不能随意 toarray/as.matrix。一个转换能在小数据成功，不说明大数据不会耗尽内存。"),
("字段损失与不允许的修补", "counts layer 丢失时不要把 normalized data 改名为 counts；feature 缺失时不要用零补成测量过的基因；reference 中不存在的 cell type 不应强行贴近邻标签。对象字段检查失败时先返回丢失项，再决定从原始输入重建还是缩小分析范围。"),
],
"goal": ["解释 counts/logcounts/residuals 与 embedding。", "审计矩阵、barcode、feature 和 metadata。", "验证空间对象互操作中的坐标与图像字段。"],
"boundary": "文件能够打开或转换函数返回对象，只支持 IO 成功；字段完整性、counts 语义和科学可用性需要另行审计。",
}

NOTES["05"] = {
"lead": "QC 的任务是识别技术异常并记录排除决定，同时保留可能的真实细胞异质性。阈值需要结合样本、平台、细胞类型和实验背景，不能从单个教程复制成通用规则。",
"sections": [
("输入 counts 与每样本质量分布", "QC 从 raw counts、barcode、gene ID 和 sample_id 开始。检查总计数、检测基因数、线粒体比例及平台相关指标，并分别查看各 sample/batch 的分布和相互关系。低 counts 可以来自受损细胞，也可能是小细胞或特定核转录组；高 counts 可以来自大细胞，也可能是 doublet。先记录现象，再判断排除规则。\n\nPBMC3K 的 min_genes=200、min_cells=3 可以作为教学参数，不能作为所有组织的纳入标准。线粒体阈值应结合组织及 snRNA/scRNA 差异；在 gene ID 不是 symbol 时，必须先按可信 feature annotation 确定 mitochondrial gene set。"),
("Doublet、ambient RNA 与 empty droplets 的区别", "empty-droplet 检查决定 barcode 是否支持真实细胞；ambient RNA 检查背景转录本对细胞表达的污染；doublet 检查多个细胞共同形成的 barcode。三类问题需要不同输入和模型。只有 filtered matrix 时，某些依赖背景 droplets 的 ambient 方法无法完整应用；不要在缺少 unfiltered counts 时伪造背景。\n\nDoublet 检测按实验样本或捕获批次运行，并记录预期 doublet rate 和算法分数。异型 doublet 通常比同型 doublet 更易识别；一个分数阈值不能替代 marker 冲突、高 counts 和实验布局的复核。ambient 校正前后保存两套 counts，并检查目标 gene pattern 是否被过度删除。"),
("从 QC 图到可重复的过滤决定", "先生成每样本 QC 表和散点/分布图，再写出保留与排除 flag。表中应包含原始 barcode、metrics、阈值、失败原因和最终决定。对象过滤后重新核对 cell/feature 数和 counts layer，但不要覆盖输入对象。阈值调整应保留版本，使后续注释和条件统计能追踪变化。\n\nR/Seurat 与 Python/Scanpy 共享输入时，检测基因数和 count sums 应一致；percent.mt 等指标应明确分母。框架产生的字段名称不同，可以在导出审计表中统一命名。若过滤差异来自默认规则、重复基因合并或 counts 版本，应先解释这些差异，再讨论算法结果。"),
("QC 输出如何进入后续研究", "输出包括 per-cell QC、每样本保留摘要、阈值记录、doublet/ambient 状态和 QC-passed object。需要检查排除比例是否与 condition 系统关联；如果某组只剩少数样本或某类细胞全部缺失，差异表达/丰度应报告覆盖不足。QC 改善不能被解释为机制发现，也不能通过多次调阈值获得预期细胞组成。"),
],
"goal": ["按样本审查 QC 分布与阈值。", "分开处理 doublet、ambient 和 empty droplets。", "导出可复核的过滤决定与 counts 记录。"],
"boundary": "QC flags 是技术审查结果。低质量模型分数、性别相关基因或线粒体比例不能单独证明细胞身份、病理状态或生物机制。",
}

NOTES["06"] = {
"lead": "归一化处理测序深度等技术差异，变换改变表达值的统计尺度，高变基因选择决定后续表示空间关注哪些变化。三项处理需要保留 raw counts，并为每个下游任务明确输入矩阵。",
"sections": [
("归一化解决的问题与不能补足的信息", "library-size normalization 通过每个细胞的总量调整计数尺度，随后 log1p 压缩高表达值范围。它计算快速、适合基础流程，但细胞类型间总 RNA 差异和大量基因同向变化可能影响分母。scran 从细胞池估计 size factor，再反卷积到单细胞；SCTransform/Pearson residual 路线通过模型刻画均值与技术变异。方法选择应结合 UMI/full-length、细胞数量和目标任务。\n\n不同路线的输出含义不同：log-normalized expression 是表达摘要，Pearson residual 是相对于模型预期的偏离，可以为负值。counts-based DE 与 scVI 等模型仍需原始 counts。不能把 residual、scaled data 或 corrected expression 当原始计数输入负二项模型。"),
("高变基因选择及批次变量", "HVG 的目标是保留用于降维的有信息变化，同时限制技术噪声。Seurat/Scanpy 的不同 flavor 使用不同均值方差模型，可能要求 counts 或 log-expression。先确认所选 flavor 的输入语义，再设置 n_top_genes、batch_key 和过滤条件。不要只为让两语言重合而改变方法默认含义。\n\n多样本数据可按 batch 计算变异再合并，避免高深度样本主导 HVG。线粒体、核糖体、细胞周期或应激基因是否排除，应按研究目标记录理由；这些基因可能携带技术或真实生物信号。HVG 子集用于表示空间时，完整基因矩阵应另存，防止下游通路和 marker 分析只剩 HVG。"),
("双语言基础步骤与对照", "两侧先从共享 counts 出发，保存 counts checksum/总和，再执行相同 library-size 目标和 log1p。导出 normalization record、HVG 表、表达层语义及所选特征数。R 的 NormalizeData 与 Python 的 normalize_total/log1p 可以用于基础对照；Seurat VST 与 Scanpy 不同 HVG flavor 的结果差异应按方法差异报告。\n\n检查零总量观测、空 gene set、Inf/NaN、重复名称及稀疏矩阵类型。图或表中的异常若来自空细胞或输入已经归一化，必须回到 counts 修复；不能再进行一次归一化以掩盖来源问题。"),
("选择后续分析的矩阵", "PCA/邻居图使用明确的 normalized/HVG 表示；marker 通常使用未校正表达的合适尺度；pseudobulk 从 counts 聚合；module score 要记录其背景基因与输入层。保留一张任务—矩阵映射表，可以防止对象中的 active assay 或 X 改变后下游函数读错层。"),
],
"goal": ["区分 counts、log-normalized data 和 residuals。", "按方法输入语义选择 HVG。", "记录多样本特征选择与下游矩阵用途。"],
"boundary": "归一化和特征选择支持可比较的表示，不证明批次效应已经消失；删除技术相关变量也可能删除目标生物变化。",
}

NOTES["07"] = {
"lead": "降维把高维表达表示为少量坐标；邻居图把相似观测连接起来；聚类把图划分为候选群体。UMAP 是结果展示的一种形式，细胞类型和条件效应还需要 marker、样本覆盖与统计设计支持。",
"sections": [
("PCA、图与 UMAP 分别表示什么", "PCA 在所选表达矩阵中寻找主要方差方向。检查方差解释、loading 和 PC 与 library size、mitochondrial fraction、batch 的关联，再决定用于建图的维数。归一化后是否 gene-wise scaling 是方法选择：scaling 会改变每个基因的权重，不能认定是所有数据必需的步骤。\n\nkNN 图依赖距离、所用表示、n_neighbors 与细胞覆盖。Leiden/Louvain 在图上寻找社区；UMAP 优化低维布局。UMAP 中簇间距离、方向、岛的大小及视觉空隙没有直接的效应量或发育时间解释。应在 PCA/latent space 中建图和聚类，避免在二维展示坐标上重新定义群体。"),
("参数选择与聚类稳定性", "同一数据使用多个 PC 数、邻居数和 resolution，可观察较大群体是否稳定，以及细分群体是否有一致 marker 和跨样本支持。resolution 越高通常得到更多群体，但 cluster 数量增加不能证明生物分辨率提高。对连续过程，可保留连续状态、pseudotime 或邻域，而不是强行划成大量类型。\n\n检查每个 cluster 的样本构成、细胞数、QC 分布和 marker 共表达。只由一名供体或一个 batch 构成的 cluster 可能是生物特异群，也可能是技术异常；需要保留这两种解释，不能仅根据 UMAP 分离删除。subclustering 时应重新审核特征与图，且记录父群体和 subset 条件。"),
("Seurat 与 Scanpy 基础入口", "R 基础路线为 NormalizeData→FindVariableFeatures→ScaleData/RunPCA→FindNeighbors→FindClusters→RunUMAP；Python 基础路线为 normalize_total/log1p→highly_variable_genes→pca→neighbors→leiden→umap。两侧共享 counts、barcode 和主要参数，但方法内部实现与随机性可能不同。\n\n基础验收检查输出 embedding 的行数和 barcode 对应、cluster label 非空、每样本覆盖、marker 表和图文件。输入、QC metrics 与简单 count 聚合可精确对照；UMAP 坐标或 cluster 编号不要求逐值相同。未做人工 marker review 时，把 cell_type 记录为候选或未分配，不能从 cluster 数推定注释已完成。"),
("输出诊断与失败模式", "邻居图为空、只有一个 cluster、所有细胞被拆成单点群体、PCA 被单一 QC 指标主导、或者 embedding 行序错位时，应先查输入和图参数。小样本的 PCA 维数受 min(n_cells,n_features) 限制，不能固定要求 50 PCs。保存参数、seed、graph key、cluster key 和结果字段审计，再进入注释。"),
],
"goal": ["区分 PCA、neighbor graph、cluster 与 UMAP。", "审查聚类参数和样本覆盖。", "运行两语言基础入口并记录结果的可比部分。"],
"boundary": "表达图上的群体是候选结构；二维相邻、分离或箭头形状不能证明细胞互作、条件效应或谱系关系。",
}

NOTES["08"] = {
"lead": "细胞类型注释把表达模式连接到参考知识。自动模型、reference mapping 和 marker review 提供不同线索，应保存候选标签、置信信息、冲突与人工复核结果。",
"sections": [
("先规定标签层级与参考适用范围", "输入为 QC-passed object、cluster 或连续状态、sample metadata 和可信 marker/reference。先选择主要 cell class，再考虑 subtype 和细胞状态。参考物种、组织、疾病、建库方法及 scRNA/snRNA 差异都影响可迁移性。reference 中缺失的群体应允许 unknown/unassigned，不宜强制选择最接近标签。\n\n把 cell identity 与 activation/cell cycle/interferon state 分开记录。T cell、cycling T cell 和 interferon-high T cell 是不同字段层级，不应因状态 marker 很强就覆盖细胞类型。靶向空间 panel 还受未测基因限制，负表达证据需要区别“未检测”和“未测量”。"),
("Marker、自动分类与 reference mapping", "Seurat/Scanpy 的 cluster marker 用于提出候选身份；SingleR 的 label、pruned label 和 score/delta 支持 reference 复核；CellTypist/scArches 等方法依赖其训练数据与表达预处理。选择路线时检查基因 ID、共享特征、输入归一化要求和标签覆盖。\n\nMarker review 检查一组正/负 marker 的一致性、表达与检测比例、同一群体内的共表达及 doublet 线索。reference label 与 marker 冲突时，输出冲突表而不是多数投票后隐藏差异。置信指标来自具体方法，不能把不同算法的 score 统一解释为同一概率。"),
("注释记录与两语言对照", "把 candidate_label、reviewed_label、annotation_method、reference/version、confidence、review_status 写入 obs/meta.data/colData。保留原 cluster 标签以便追溯。人工更改需要列出依据和日期；重整合后标签变动也应记录。\n\n基础双语言案例输出 cluster marker 表和候选标签复核表。同一 counts 不保证同一 cluster，因此不能按 cluster 编号直接移植 R 的标签到 Python。应按 barcode、marker 和群体关系对照。PBMC3K 用来验收候选标注与可复核输出，不充当未知组织的最终注释 reference。"),
("如何判定注释尚未完成", "没有 reference/marker 来源、多个候选类型共享主要 marker、少数群体由高 counts 或双细胞驱动、分类置信度低或样本组成极端时，应标 needs_review。保留 unknown 群体有助于审查，而不是分析失败。下游 pseudobulk 需说明使用 candidate 还是 reviewed label，并对标签不确定性做敏感性检查。"),
],
"goal": ["规定标签层级与参考适用条件。", "结合 marker 和自动分类复核冲突。", "保存候选标签、方法与人工审查状态。"],
"boundary": "参考相似性和 marker 支持候选标签；自动输出、majority voting 或 UMAP 位置不能单独证明真实细胞身份。",
}

NOTES["09"] = {
"lead": "整合用于建立可比较的表示或共同标签，不能修复不平衡实验设计。选择模型前要明确需要移除哪一类技术变异，并保护研究关心的条件和细胞状态。",
"sections": [
("先看未整合数据与实验布局", "输入包括逐样本 QC 的 counts、共有 gene IDs、batch/sample/donor/condition 和候选 labels。先查看未整合 PCA、每样本 cell type 组成与 condition×batch 表。若条件与 batch 完全重合，方法无法从数据中区分技术和条件；不能用整合后的混合程度证明这一问题已解决。\n\n不同组织、不同疾病状态或真正缺失的细胞类型不应被强制对齐。需要标出 reference-only/query-only 群体，并允许一部分局部结构保持独立。"),
("按数据和任务选择整合路线", "Seurat anchor/Harmony 等路线可以建立共同 embedding；Bioconductor fastMNN 依据局部匹配校正；scVI 在 raw counts 上建模 batch，scANVI 进一步使用标签。模型的输入语义、训练假设、数据规模和计算资源不同，应记录具体选择而不是只写“去批次”。\n\n按 batch 的 HVG 选择、共同特征覆盖和稀有群体的保留需要独立检查。监督方法使用已有标签时，评估这些标签的来源，避免把训练标签同时当独立验证真值。不要依据同一 UMAP 既调参数又声称保留了全部生物变化。"),
("评价批次混合与生物保留", "结合 batch mixing、cell type separation、marker preservation、条件信号、每样本覆盖和 reference-only 群体审查。scIB 等指标提供评估工具，但其有效性取决于 labels 和 task；没有可靠标签时不能自动用综合分数选择“最佳”算法。\n\n输出记录包含 unintegrated/integrated embeddings、batch key、training parameters、model version 和评估摘要。条件 DE 仍回到未校正的 counts 并按样本建模；一个 integrated assay 或 corrected representation 不应直接用于 counts-based pseudobulk。"),
("整合失败时的回退", "批次未混合不必然是失败，可能反映真实差异；过度混合则可能抹去稀有状态或条件变化。图、labels 或 loss 异常时，先查 genes、counts layer、batch encoding 和输入范围。模型训练失败应保留 blocker；可以继续逐样本探索，不把未训练 embedding 写成已整合结果。"),
],
"goal": ["区分表示整合与统计设计。", "选择并记录 R/Python/Bioconductor 整合方法。", "同时评价批次混合和生物信号保留。"],
"boundary": "整合后的重叠支持表示层面的匹配；不能证明批次全部消失、缺失细胞类型被恢复或条件混杂已解除。",
}

NOTES["10"] = {
"lead": "Pseudobulk 以供体或样本为重复，在每个 cell type 内加总原始 counts，再使用适合样本层级计数的模型检验条件差异。聚合方式、配对关系和 contrast 必须在结果表之前确定。",
"sections": [
("聚合单位与 count 守恒", "输入包括 raw counts、sample_id、donor_id/replicate、condition/label 和 cell_type。按 donor×condition 定义一个实验 sample，再在每个 cell type 内求和。平均 normalized expression 或把单个细胞当重复不等同于 counts pseudobulk。QC、标签和最少细胞规则应事先记录。\n\n聚合表一列/行对应一个 sample-cell_type 组合，metadata 与 count matrix 的顺序严格匹配。检查每组细胞数、总 counts、缺失组合、整数与非负值以及所有聚合计数是否与纳入细胞的总量一致。两语言共同输入时，聚合矩阵应在同一 gene/sample order 下精确一致。"),
("配对 Kang 案例与模型设计", "来源 Kang 对象含 8 个供体在 ctrl/stim 两条件的测量，共 16 个供体条件样本，不能描述为 16 个独立病人或疾病/健康比较。核心验收可以只分析 CD14+ Monocytes，保留所有可用供体的配对关系。样本层级的模型可写为 ~ replicate + label，contrast 为 stim 相对于 ctrl。\n\n新版英文教学来源展示了 ~ label 并提到 PCA 中 replicate 不突出。教材采用配对结构的审核规则：实验配对关系不由 PCA 相关性决定，不能因为主成分未突出就删掉 donor。拟合前确认 pair coverage、design rank 和 residual degrees of freedom；缺配对时报告真实纳入方式，不通过补零制造生物重复。"),
("R 与 Python 统计入口", "R 可使用 DESeq2、edgeR 或 limma-voom；Python 可使用 PyDESeq2，聚合可由 decoupler 或显式稀疏矩阵分组完成。R/Python 对照先固定 counts、metadata、gene filtering、reference level 和 design，再检查 log fold change 方向、结果列、有限数值和多重检验标记。不同包的离散度估计、默认过滤和收缩不同，不能要求所有 P 值完全一致。\n\n低表达过滤按 cell type 进行。保存纳入样本数、设计矩阵、library-size/normalization 摘要、效应量、统计量、P value、adjusted P value 与拟合失败原因。logFC shrinkage 和多重检验选择应显式记录，不在绘图时悄然改变统计结果。"),
("输出检查与结论写法", "火山图服务于已有结果表；先检查 contrast、样本异常、全部零基因、离群值和 NA padj。报告效应大小和不确定性，说明结论对应的 cell type、样本范围和刺激条件。只在一个 donor 或没有足够残差自由度的 label 中观察到变化，可以报告描述性表达模式，但不作群体层面的可靠检验。\n\n保存 design.csv、pseudobulk count matrix、DE table、参数与 validation manifest。一个基础模型成功拟合并不验证该 cell type 标签真实，也不证明上调基因是直接作用靶点。"),
],
"goal": ["按样本和 cell type 求和 raw counts。", "审核配对设计、过滤和 contrast。", "比较两语言聚合一致性并复核 DE 输出。"],
"boundary": "Pseudobulk 结果支持给定设计下的样本层级表达差异；单供体 PBMC、单切片 spots 或细胞随机拆分不能提供独立条件重复。",
}

NOTES["11"] = {
"lead": "差异丰度研究样本之间的细胞组成或连续状态覆盖，而差异表达研究同类细胞的表达变化。两类结果需要分开统计，也需要共同解释实验回收、QC 和标签变化的影响。",
"sections": [
("从每样本 cell count 开始", "输入为 QC-passed cell metadata、sample/donor/condition、cell_type 或 neighbor graph。先计算 sample×cell_type 的细胞数，并列出每样本总回收量与比例。某类细胞没有回收到时保留零计数；缺失整个 sample 与回收到零个特定类型是不同情况。\n\n样本内比例之和为 1，一类增加会改变其他类的相对份额。比例下降不自动意味着绝对细胞数减少；绝对数量需要流式、组织计数或其他定量支持。捕获效率、组织解离和 QC 排除也会改变观察组成。"),
("离散类型与连续邻域的选择", "明确标签的组成比较可以采用样本计数模型、propeller 等方法或 scCODA/tascCODA 的 composition 模型；过渡状态可以采用 Milo 等 graph-neighborhood 计数方法。选择取决于是否有可信离散 labels、独立样本数、设计和参考群体。\n\nscCODA 的效应相对于所选 reference cell type，参考群体稳定性应审核；自动 reference 不代表其生物学上必然不变。邻域方法需记录 graph representation、neighborhood sampling 和多重检验方式。整合图有助于跨样本对应，但过度对齐会改变局部丰度信号。"),
("拟合之前审核样本与覆盖", "保留 donor/sample 为重复，检查 condition 与 batch、配对与临床协变量。先作样本级散点与 count table，再拟合模型。低计数群体、少数样本出现的标签和样本量差异需要显式处理，不能把所有细胞合在一起做比例卡方后称研究重复充分。\n\n结果应报告比较条件、参考群体或分母、估计效应、区间/不确定性、多重检验结果及各样本计数。零计数处理、低丰度过滤和 reference sensitivity 都应进入参数记录。"),
("复核组成差异的来源", "复核候选 DA 与 QC、doublet、annotation uncertainty 和每样本 cell yields 的关系。更换合理 label 层级或 reference 后结果不稳定时，报告对分析定义敏感。DE 与 DA 同时出现可以形成研究假设，但不能只凭两张结果表确认迁移、增殖或细胞消失机制。"),
],
"goal": ["建立样本层级 cell-count 表。", "区分比例、绝对数量和连续邻域 DA。", "审核 reference、设计与组成效应。"],
"boundary": "观察到的相对组成变化受采样与分母影响，不能直接转写为组织绝对细胞数变化、增殖或死亡机制。",
}

NOTES["12"] = {
"lead": "通路富集、gene-set scoring 和数据驱动 gene program 回答不同问题。输入可以是样本层级统计量、细胞表达或分解得到的因子，需要分别记录基因集、背景、模型和比较单位。",
"sections": [
("先区分富集、评分与程序发现", "富集分析检验某个基因集合在排序或候选列表中的表现；cell-level score 概括给定 signature 的表达；NMF 等方法从数据中估计共同变化的 program。marker、signature、program 和 regulon 不应混称。富集显著、score 较高和 program loading 大不是同一个统计量。\n\n条件间通路差异优先使用样本层级 DE 统计或按样本汇总的评分。全部细胞之间的 violin 图可展示异质性，但若以每个细胞作为独立重复检验，会低估样本内相关性。"),
("基因集与背景的可追踪记录", "记录数据库/文献、版本、species、gene ID、集合大小、对象覆盖和过滤规则。过度选择性 panel 中只有部分 genes 被测量，需要报告覆盖；不能把未测 genes 记为零再做全转录组背景的过度富集。跨物种转换还应记录 ortholog 来源与一对多处理。\n\nGSEA/fgsea 使用带方向的 gene ranking；ORA 使用候选列表与明确 universe；AUCell/UCell 等 rank-based scoring 与 AddModuleScore/score_genes 的背景调整含义不同。比较方法前固定 gene set 和 matrix，避免因为 gene coverage 不同而把差异归于 biology。"),
("R/Python 方法入口与预期对象", "R 可用 AddModuleScore、UCell、AUCell、fgsea 或 decoupleR，Python 可用 scanpy.tl.score_genes 和 decoupler。程序发现需额外记录 factor 数、初始化、重跑稳定性及关联条件。输入记录明确是 counts、normalized expression、DE ranking 或 sample-level score。\n\n保存 cell-by-set/sample-by-set score、gene coverage 表、gene ranking、富集统计及模型参数。采用第一个任意 20 个 genes 的 toy score 只能教对象操作，不代表任何真实 pathway。来源旧稿的 toy 示例在保留时仍明确标 toy，不能混入研究结论。"),
("从相对分数到研究假设", "检查 score 与总 counts、检测 genes、batch、cell type 的相关关系，再比较 condition。一个包含应激或 cell-cycle genes 的 program 可能受技术/状态驱动；基因集合重叠也会让多个通路看似独立变化。报告主要驱动 genes 和敏感性检查，而不是把 score 直接写成通路激活、蛋白功能或代谢通量。"),
],
"goal": ["区分富集、signature score 和 program。", "记录 gene set 背景、覆盖和输入层。", "把条件比较保持在样本层级。"],
"boundary": "表达评分和富集支持候选功能状态；它们不能单独证明蛋白活性、代谢通量或因果调控。",
}

NOTES["13"] = {
"lead": "GRN 方法从共表达、motif 或先验网络提出 TF-target 候选关系；扰动分析研究外部处理造成的响应。两者可以提供互补证据，但推断网络不等于直接结合或因果调控图。",
"sections": [
("明确网络输入与支持层级", "输入包括 QC 表达、cell type/sample metadata、TF list、motif ranking/annotation 及 gene IDs。表达关联可以形成 TF-target 权重；motif 支持进一步筛选；regulon activity 汇总 target pattern。motif 是否存在、TF 是否表达与直接调控是否发生需要分列。\n\n靶向 panel、样本少、细胞类型混杂和 donor effect 可能改变共表达结构。先决定在同类细胞内建模，还是比较跨状态网络，再选择算法与样本处理。不得把算法 feature importance 的正负或大小自动解释为激活/抑制效应。"),
("SCENIC/regulon 工作流的分步验收", "来源 pySCENIC 路线为 grn→ctx→aucell。grn 形成候选 association，ctx 结合 motif 数据库形成 regulon，aucell 计算 per-cell activity。每步记录输入、数据库版本、线程、随机种子和输出，先检查 TF/gene 覆盖与空结果，再进入可视化。\n\n跨条件比较应按 donor/sample 汇总 activity，或使用设计适当的模型。每细胞 AUCell 分数用于展示细胞状态，不能把成千上万细胞直接当独立条件重复。不同 motif 数据库或 gene sets 得到的 regulons 应对齐来源再比较。"),
("扰动响应、优先级与预测", "Augur 类分析优先排序哪些 cell types 的处理前后表达更可区分；scGen 等模型预测响应；CRISPR 数据还需要 guide assignment、multiplicity、non-targeting control 和 perturbation QC。分类 AUC、模型重建和预测相关性属于方法输出，不是效能或机制验证。\n\n扰动分析的对照要匹配 donor、batch 和时间。模型评估按供体/样本分割，避免同一供体细胞同时进入训练和测试导致泄漏。表达变化可以用于提出 TF 模块假设，但要用独立扰动、binding assay 或其他实验进一步审核。"),
("网络与预测结果的记录", "输出 TF-target association、regulon membership、activity matrix、database metadata、样本层级差异表和预测评估。失败包括 TF list 与 gene ID 不匹配、motif 资源缺失、输入无足够 variation 和设备/内存限制。保留缺口和 blocker，不用随机网络或空 AUC 表替代完成结果。"),
],
"goal": ["分开记录 expression、motif 与 perturbation 支持。", "验收 grn/ctx/aucell 各阶段。", "识别预测评估中的样本泄漏。"],
"boundary": "TF-target 权重、regulon AUC 和扰动预测提出机制假设；它们不能独立证实直接结合、调控方向或药物疗效。",
}

NOTES["14"] = {
"lead": "Pseudotime 对转录状态排序，RNA velocity 建模剪接动力学方向，lineage tracing 利用可遗传标签记录克隆或谱系。三个任务的输入与证据强度不同，应先核查数据是否提供所需信息。",
"sections": [
("轨迹的对象、root 与图结构", "输入是经过 QC 的适当细胞子集、表达表示、cell labels、sample/time metadata 和生物学 root/outgroup 依据。Slingshot、DPT、Palantir 等方法通过不同图/流形模型形成排序和分支。root 影响方向，选择不能只依据希望看到的终点或 UMAP 位置。\n\n检查连续状态覆盖、批次结构、稀有分支和离散群体。将不同来源的成熟类型强行连成路径可以产生形式上完整但难以解释的轨迹。保留 branch assignment、pseudotime 和 root record，比较合理 root、subset 与 graph 参数下的稳定性。"),
("RNA velocity 的必要输入", "scVelo 路线需要来自真实定量流程的 spliced/unspliced layers。只有普通 count matrix 的 PBMC3K 基础案例不能生成有效 unspliced 信息，也不应复制 counts 来充当两层。来源的过滤、normalization、moments、model fitting 与 velocity graph 分开验收。\n\n动力学模型依赖基因与阶段覆盖；phase portraits、拟合质量、动态 genes 和邻居图都需要检查。UMAP 上的箭头是高维方向的低维展示，可能受表示和采样影响，不能单独证明细胞未来命运。"),
("克隆与谱系的额外证据", "Lineage tracing 输入可遗传 barcode、CRISPR editing character matrix、实验时间与细胞映射。TCR clonotype 或相似表达并不自动等同于完整谱系树；克隆共享可以支持同源关系，但树重建还受 barcode 碰撞、缺失和同形编辑影响。\n\n保存 barcode QC、doublet、树模型及支持度，再把谱系证据连接到表达状态。真实采样时间、实验追踪和静态表达排序分别报告，避免把 pseudotime 值解释成小时或发育时长。"),
("输出、失败与分支路线", "轨迹输出排序、lineage weights 和动态 genes；velocity 输出 fitted parameters、velocity/graph 与诊断；追踪输出 clone/character/tree records。root 不可解释、数据层缺失、只剩互不连通的群体或 branch 对参数极敏感时，先写待核查项。可保留描述性状态分析，不把缺输入的路线升级为已完成。"),
],
"goal": ["区分三类动态/谱系证据。", "审核 root、数据层与拟合质量。", "记录稳定性与无法分析的缺输入。"],
"boundary": "Pseudotime 不等同真实时间；velocity 箭头和静态表达轨迹不证明真实谱系，追踪数据也需审核标签与树模型的不确定性。",
}

NOTES["15"] = {
"lead": "单细胞通讯方法把发送者 ligand、接收者 receptor 和先验数据库组织成候选互作。研究任务可以是稳态 LR 优先级、条件间差异，或接收细胞的 downstream response，需要分别定义输出。",
"sections": [
("表达、数据库与样本三个入口", "输入为 QC-passed expression、cell labels、sample/condition 和 LR database。先检查 species、gene symbol、complex subunits、cell type 覆盖及低表达过滤。数据库含一条 LR 记录只说明先验允许这种关系；发送者/接收者表达与真实接触、蛋白分泌或受体激活是不同证据。\n\n每个样本的 sender/receiver cell 数不同，合并全队列会掩盖 sample variation。条件比较应在样本层面形成 score/edge 摘要，保留 group coverage；不将所有细胞 pooled 后的两张网络直接当作独立重复检验。"),
("按问题选择 LR 与响应建模", "CellChat、CellPhoneDB 和 LIANA 等方法优先排序候选 LR 关系；LIANA rank aggregation 汇总多方法排名；NicheNet 结合 ligand-target 先验和 receiver differential response。共识排序可以减少对单一方法的依赖，但使用相同数据库和表达数据的算法结果仍不是独立实验验证。\n\n报告 database version、表达比例规则、score/rank 的含义、permutation 或 statistical method 以及 group size。不同工具的 probability/score 不应直接放在同一量纲上比较。多亚基 complex 的缺测和 species mapping 要进入 coverage record。"),
("建立可复核的候选表", "输出至少含 sample、condition、sender、receiver、ligand、receptor、database、score/rank、表达覆盖与方法。对于 NicheNet，再保留 receiver target gene set、DE 来源、background 和 ligand-target 支持。先检查候选表，再选图，避免只挑符合叙事的 chord/network 图。\n\nR 可沿 CellChat/NicheNet 素材，Python 可沿 LIANA；两语言代码的数据库版本与评分含义不同，应写明不构成数值等价实现。基础 PBMC smoke test 不验证完整通讯路线；缺 donor、reference database 或 receiver response 时，先输出资料检索与分析方案。"),
("解释边界与后续实验", "候选互作可以结合空间接近、蛋白表达、分泌测量、受体抑制或 perturbation 审查。数据库命中、表达覆盖和 target enrichment 分列，避免将多个计算结果写成“多证据确认通讯”。发送与接收标签冲突、群体稀少、数据库覆盖不足或不同方法排名不一致时，应报告敏感性和待验证关系。"),
],
"goal": ["定义稳态 LR 与 receiver-response 任务。", "记录数据库、样本覆盖与 score 含义。", "输出候选互作与后续验证依据。"],
"boundary": "LR score、共识排名和 receiver-response 模型支持候选互作，不能单独证实配体分泌、受体激活或细胞间真实信号传递。",
}

NOTES["15"]["sections"].insert(3, ("Sender、receiver 与条件比较的实施顺序", "先选择目标 receiver 与研究条件，从样本层级 DE 获得 receiver-response gene set，保留使用的 contrast、FDR 和背景；再依据候选 sender 的表达与 LR complex 覆盖建立候选 ligand 表。稳态 LR 排序不一定要求先做 DE，而 receiver-response 建模应说明目标基因来自哪里。不要把全细胞 DE 当作某接收类型的专属响应。\n\n逐样本运行所选方法后，汇总同一 sender/receiver/LR 的 score、rank、表达比例与可用性。某样本没有该类型时属于覆盖缺失，不能自动将 score 补成真实零值。对群体细胞数、表达过滤和数据库选择做合理敏感性检查，检查主候选是否由一个异常样本驱动。\n\n最终候选表先列出每个来源的支持，再绘制网络。网络线宽反映的是所选 score；箭头的发送/接收定义来自先验和标签。若需要验证方向，后续实验应同时考虑蛋白定位、受体阻断与接收细胞响应，而不能用箭头图替代这些检查。"))

NOTES["16"] = {
"lead": "空间数据的入口由测量原理与观测单位共同决定。一个 spot、一个 bin、一个分割细胞和一个分子坐标具有不同含义，分析前应先列出实际测量内容、表达特征覆盖和空间地址。",
"sections": [
("用观测单位选择平台路线", "测序型平台通常从表达矩阵、spot/bin 坐标和组织图像进入；成像型平台常提供 molecule table、cell boundaries、cell-feature matrix 与 FOV。Visium capture spot 可以含多个细胞，Visium HD 的小 bin 也不能无条件当作单细胞。Xenium、CosMx 等分割后的细胞标签依赖分割及转录本归属，靶向 panel 与全转录组的未测基因要区别记录。\n\n选平台时先看组织问题需要表达发现、亚细胞位置、细胞边界还是大面积覆盖，再检查 panel、灵敏度、组织保存、分辨率及成本条件。平台名称不直接决定所有下游方法；必须核查实际 assay、molecules、coordinates、images 和 sample hierarchy。"),
("审计 Space Ranger 与成像输出", "Visium 输入清单包括 filtered/raw feature matrix、tissue positions、scale factors、组织图像和运行版本。组织内标记 in_tissue、array 坐标与 pixel 坐标具有不同用途。只下载 h5 表达矩阵可以跑表达流程，但不能称完整空间入口。Space Ranger 不同版本的位置文件表头与命名存在差异，需要按版本解析。\n\n成像入口核查 molecule ID、gene ID、x/y/z、cell ID、FOV、质量指标和 polygon/mask 来源。cell-feature matrix 与 molecules 对照时记录未归属分子，跨 FOV 的 cell ID 必须保持唯一。用文件名相同或坐标数字相近代替坐标系审查容易形成伪重叠。"),
("以同源 Visium 数据建立 R/Python 入口", "核心 Visium 案例采用同一 Human Breast Cancer 数据输入，R 的 Seurat 入口与 Python 的 Scanpy/AnnData 入口分别审计矩阵、坐标、图像及 scale factors。来源 OSTA 也提供 OSTA.data_load('Visium_HumanBreast_Janesick') 的 SpatialExperiment 教学入口；函数返回对象可作为来源参照，不能默认与另一次下载及过滤结果完全等价。\n\n检查 gene/barcode 顺序、counts 总和、in_tissue、坐标范围与图像尺寸后，才比较两语言的 QC 输出。AnnData 的 obsm['spatial'] 与 uns['spatial'] 需保存明确含义；SPE 普通表达转换不保证图像元数据自动完整。"),
("入口验收与分析范围", "验收输出是输入清单、matrix/feature/barcode 审计、坐标语义表、图像记录和 sample sheet。只有一个 capture area 时可完成基础空间描述；条件比较需要多个独立生物样本。没有配对 reference 时可以先完成空间对象和 QC，不以另一组织的参考替代后沿用同一案例名称。\n\n缺图像、缺空间坐标、平台不明或 bin/cell 单位无法确定时，保留表达对象及 blocker。平台入口的 smoke test 不验证细胞分割、解卷积或跨平台联合结论。"),
],
"goal": ["辨认 spot/bin/cell/molecule 的观测单位。", "核查表达、坐标和图像输入。", "建立同源数据的 R/Python 空间基础入口。"],
"boundary": "平台空间分辨率不等于分析对象的单细胞纯度；一个切片中的大量 spots 不提供大量独立生物重复。",
}

NOTES["17"] = {
"lead": "空间 QC 同时检查表达质量与几何信息。坐标、图像、组织掩膜和分割共同决定邻居关系；任何一项发生错位都会把技术问题传入 domain、niche、共定位和通讯结果。",
"sections": [
("表达质量需要组织位置作参照", "输入为 counts、spot/cell metadata、sample/FOV、coordinates、images 和 masks/polygons。检查总 counts、检测特征、线粒体或平台负探针指标，并将其画回组织位置。边缘、坏死区、空白区和高细胞密度区域可能有不同分布；不能用全片一个阈值删去所有低 RNA 区而不检查组织学。\n\n图像平台的 negative controls、分子 quality score 和细胞面积属于平台专项；RNA 线粒体比例不能替代它们。先列 QC flag，再按预定规则排除，保存排除前后对象和位置图。靶向 panel 的 n_genes 随 panel 而变化，无法照搬 PBMC 阈值。"),
("坐标、单位与图像缩放", "array_row/array_col、full-resolution pixel 坐标与物理微米坐标不能混用。距离邻居图需要物理尺度；Visium lattice graph 可以依据阵列相邻关系。保存 coordinate_system、units、origin、axis direction 和 transformations。将图像缩放后绘图时，坐标应按对应 scale factor 变换，而不是反复调比例直到图看似合理。\n\n随机选择组织边缘、明显腔隙和高密度区域检查 overlay，核对 x/y 与 row/col 的对应及是否翻转。跨切片 registration 需要变换与误差记录，不能因为两张图配准就认为相同 barcode 对应同一细胞。"),
("分割与分子归属的专项检查", "Segmentation 输入可以是核/膜通道、molecule coordinates 与已有 mask。检查细胞面积分布、核是否位于边界内、相邻细胞分离、未分配分子比例及不同 segmentation 参数的稳定性。过度分割、融合细胞与背景归属会改变 counts、cell labels 和邻域组成。\n\n成像分割可以作为独立专项路线保留原 mask、算法版本及质检。基础 Visium spot 案例没有 cell segmentation 真值，不能通过它宣称分割方法完成验证。缺少所需通道或 polygon 时，允许用 spot/cell-feature 表继续描述，但应标明几何支持有限。"),
("空间图的可复核输出", "输出 coordinates.csv、barcode 对照、组织 QC 图、掩膜/图像来源及 QC rules。R/Python 的同源对照以 matrix 和 coordinates 一致为先，绘图主题与图像朝向允许经记录转换；不能只比较图片像不像。稀疏化、过滤及排序后再次按 barcode 连接 coordinates。\n\n常见失败包括空 spatial 字段、坐标单位误解、低分辨率图像与 fullres 坐标直接叠加、过滤后坐标未同步和不同 FOV 混连邻居。发现几何错误时先重建对象/邻居图，再重算所有依赖空间的结果。"),
],
"goal": ["结合位置与平台指标设置 QC。", "审计坐标单位、方向和缩放。", "区分 spot 基础验收与成像分割专项。"],
"boundary": "QC 图及 overlay 支持输入检查；它们不能单独证明分割准确、组织类型正确或空间关联具有因果意义。",
}

NOTES["18"] = {
"lead": "空间变异基因研究表达是否随位置呈现结构，domain 方法研究可重复的空间区域划分。二者的结果都依赖表达处理、邻居尺度与组织采样，不能将高分基因或一个分区直接称为病理机制。",
"sections": [
("从空间假设选择检验", "输入需保留 counts/normalized expression、空间坐标、sample、组织窗口及 QC 状态。Moran's I 描述邻接定义下的空间自相关，其他 SVG 方法通过空间模型或特定假设检验表达位置结构。先规定 feature set、邻接权重、距离尺度、零值处理和多重检验范围。\n\n高表达或高检测率基因可能更容易具有可检出空间结构。背景、边缘、密度和 capture efficiency 也会形成空间 pattern。检查表达分布与技术 covariates 后，再解读 SVG 表。一次切片中的显著结果只支持该切片内结构。"),
("表达空间与几何空间如何共同分区", "domain 可由表达聚类后回画组织，或采用联合表达与邻域信息的方法。BANKSY 等方法把邻域信息加入表示；空间平滑强度会影响边界。先比较表达-only baseline 与空间路线，再选择参数，避免以区域图平滑程度代替生物保留。\n\n输出 domain label、参数、feature set、embedding 与邻域图。检查 domain 是否对应已知组织学、是否被 counts 或切片边缘驱动，以及小区域是否在合理参数下稳定。病理注释可以提供独立对照，但须记录由谁、以何种图像给出。"),
("SVG 与 domain 的循环使用", "先选 SVG 再聚类可有助于构建空间表示，但用同一批选中基因解释同一分区时存在选择依赖。domain markers、SVG 和独立病理验证分别报告，不能把它们算成三份独立证据。需要条件间比较时回到样本层级，区分各片先形成区域再对齐和强制共同分区。\n\n对靶向 panel 只能讨论已测基因中的结构。基因缺测、坐标错误、图断裂或模型失败应产生明确问题表，不能用 expression-only gene list 改名为 SVG 结果。"),
("结果表、敏感性与下一步", "SVG 表保留 statistic、P/FDR、邻接定义和 method；domain 表保留 spot/cell、domain、sample、QC。比较邻居数量/距离、表达变换和空间平滑参数，保存变化最大的区域与基因。若区域仅在一个样本出现，先报告样本描述，再考察更多生物重复中的一致性。"),
],
"goal": ["定义 SVG 检验的空间假设。", "比较表达-only 与空间 domain。", "审查技术结构、选择依赖和参数敏感性。"],
"boundary": "空间自相关与 domain 支持组织内表达结构；不能直接证明组织边界、细胞状态转化或条件效应。",
}

NOTES["19"] = {
"lead": "邻域和 niche 分析描述局部细胞/spot 组成与空间邻近关系。距离尺度、观测单位和可达组织窗口决定这些结果的含义，分析前必须先审计邻居图。",
"sections": [
("先定义邻域与组织窗口", "输入为可信 cell/domain labels、坐标、sample/FOV、组织掩膜和观测单位。规则 spot 可以用 lattice 邻接；不规则细胞可以用 radius、kNN 或 Delaunay 图，但各自假设不同。kNN 强制每个观测拥有邻居，可能跨越空白或组织腔隙；radius 需要明确微米/像素单位及组织密度影响。\n\n每个切片/FOV 单独建图，先检查 edge distance、degree、边缘观测和孤立点。不同 FOV 未完成 registration 时不得直接连边。spot cell-type proportions 描述混合组成，不能当作已分割细胞的直接接触。"),
("从邻居组成定义 niche", "Niche 可以由局部 cell-type proportions、表达程序或两者形成。定义邻域半径、标签层级、中心观测和标准化分母后，计算邻域摘要并聚类。保存每个观测的 neighborhood vector 和 niche label，检查 niche 是否仅反映总体丰度或分割面积。\n\n未知标签、低置信标签和稀少类型会影响组成。先对主要 cell classes 做稳健描述，再逐步细化 subtype。比较合理半径与邻居规则下 niche 的稳定性，同时检查其组织位置和跨样本覆盖。"),
("共定位、富集与零模型", "Squidpy 的 neighborhood enrichment、co-occurrence 等结果基于特定图与标签排列。零模型是否保留每片丰度、组织区域、密度或空间结构会改变富集的参照。报告观测/期望、score、permutation 和距离尺度，不能只保留热图中的正负颜色。\n\n共定位可以由共同组织偏好造成，排斥也可能来自采样窗口和细胞尺寸。比较条件时保留每个生物样本摘要，技术 FOV 不作为额外 donor；对丰度变化和 label uncertainty 进行敏感性检查。"),
("输出与错误定位", "输出邻居图参数、edge audit、niche/neighbor composition、pair enrichment 和 sample coverage。错误包括坐标单位不一致、跨 sample 图、空 labels、过密 graph、把所有切片 pooled 后重复排列。邻域图失效时先修图，再重算 niche、domain 和空间通讯。"),
],
"goal": ["选择并审计邻居图与距离尺度。", "构建可追踪的 niche 组成。", "解释共定位相对零模型的含义。"],
"boundary": "邻近、共定位和 niche 富集描述空间关系；不能单独证明细胞接触、信号传递或因果依赖。",
}

NOTES["20"] = {
"lead": "单细胞与空间联合分析可以转移标签、估计混合 spot 的细胞组成，或预测未测基因表达。任务不同，输出单位与需要的 reference 也不同，应分别验收。",
"sections": [
("确定联合任务与 reference 可用性", "输入包括 QC 单细胞 reference、reviewed cell types、raw counts 与样本来源，以及空间 counts、坐标、平台、feature IDs 和组织 metadata。Label transfer 输出候选身份，deconvolution 输出组成/丰度估计，imputation 输出模型预测的表达。不得把这些字段合并叫空间实测细胞。\n\n审查 reference 的物种、组织、条件、解离偏差和 cell-type coverage。空间中可能存在 reference 缺失类型；RNA panel 的共享特征不足时，应限制分辨层级。先检查 gene mapping、共有 genes 和 marker coverage，再开始模型训练。"),
("按观测单位选择模型", "Visium spot 常需考虑多细胞混合，RCTD、SPOTlight、cell2location 等使用不同计数/混合模型；成像型单细胞更常需要标签分类，但分割混合仍需复核。算法要求的 counts、normalization、cell-type signatures 和数量先验分别记录。每个 spot 的预测 proportion、abundance 或 weight 量纲不同，不宜直接比较数值。\n\nreference 子采样、每类型细胞数、背景表达和缺失类型会影响估计。GPU、训练时间、收敛和后验不确定性是 cell2location 等路线的专属验收，基础 Visium 对象读取并不验证这些步骤。"),
("组成验收与预测边界", "先检查预测值范围、总量/归一约束、空类型、组织位置及已知 marker 的一致性；结合组织学、蛋白或独立高分辨率数据复核。使用同一 expression 训练并据同一 marker 看图，只构成内部合理性检查。将 reference 留出、改变 reference coverage 或模型参数可以帮助发现不稳定估计。\n\nImputed genes 需明确 measured/predicted 标志与训练范围。预测表达不能与实测 genes 混在同一差异检验或 SVG 表中而不标识，也不能作为模型自身的独立验证数据。"),
("保存可重建的联合结果", "输出 reference audit、shared-gene map、model parameters、signature、预测矩阵及其不确定性、spot/cell metadata 和 spatial overlay。无法加载 reference、共有特征过少、训练失败或缺可信 labels 时，保留需求清单与 blocker，不用基础聚类结果替代解卷积完成。联合任务的公共小数据案例与完整研究数据之间需要单独验收。"),
],
"goal": ["区分标签转移、解卷积与表达预测。", "审核 reference 覆盖与共享特征。", "保存模型量纲、不确定性和实测/预测标志。"],
"boundary": "组成与预测表达属于模型估计；它们不能证明单个 spot 的真实细胞数、精确细胞位置或未测基因真实表达。",
}

NOTES["21"] = {
"lead": "空间统计将组织内的空间依赖与生物样本之间的变化分开建模。空间通讯再把表达/先验互作与距离关系连接，需同时报告统计单位和候选互作的支持层级。",
"sections": [
("样本层级与空间依赖", "输入至少包括 sample/donor/condition、section/FOV/ROI、coordinates、domain/cell labels 和表达/组成结果。规则 spot 的 lattice、分割细胞的 point pattern 和组织 ROI 的面积摘要需要不同模型。相邻 spots 的表达相关性不允许把它们直接当作大量独立病人。\n\n比较设计先检查 donor→section→ROI 层级及条件批次混杂。来源 OSTA 的 DESpace 路线可用 sample、condition、cluster 检验空间 pattern；连续切片不是天然独立生物重复。来源示例的 stage 与 section 数量必须回到原实验设计审核后才能解释条件效应。"),
("定义条件间空间比较", "研究目标可包括 domain-specific expression、空间丰度/面积、邻域富集差异或距离模式变化。先规定统计量、比较条件、offset/分母、配对变量和多重检验范围。不同片的 domain 标签需要语义对齐；每片独立聚类编号相同不保证同一组织区域。\n\n保存 sample-level 摘要与设计矩阵，再按重复结构选择模型或置换单位。空间 block/permutation 控制局部依赖仍不能补足缺失 donor。只有一个片/条件时，可以报告空间描述和候选差异，不能给出可信的群体条件推断。"),
("将空间支持接入通讯候选", "先从 ligand/receptor expression、数据库 complex 与 receiver response 生成候选，再使用同片距离、相邻边或组织区室作为空间支持。近邻定义和距离阈值与平台观测单位一致。混合 spot 中共表达不能证明发送者与接收者分别位于独立细胞，更不能自动确定分泌方向。\n\n每个 sample 输出 LR candidate、expression coverage、distance/neighborhood support、score 和方法来源。空间筛选可以缩小候选范围，但如果两结果来自同一数据，不能把它们写成独立生物验证。条件比较沿 sample 层级，而不是逐 spot 生成 P 值后作为病人效应。"),
("报告效应、失败与实验需求", "结果应同时给效应方向/大小、FDR、sample coverage、单位、空间尺度和模型适用范围。缺独立重复、domain 不可对齐、坐标不完整或每样本某 cell-type 缺失时明确标记。优先保留描述和不确定性；后续可用组织学、蛋白、共培养、阻断或扰动检验通讯机制。"),
],
"goal": ["区分组织内空间依赖与样本独立重复。", "设计空间条件比较与正确置换单位。", "整合 LR、距离和响应证据而保持各自边界。"],
"boundary": "空间条件模型需要真实生物重复；表达与距离支持候选通讯，不能单独证明因果信号传递。",
}

NOTES["22"] = {
"lead": "多模态研究把不同测量连接到细胞或样本，但每种模态有独立的输入、QC 和证据边界。RNA、ADT、ATAC、CNV 推断与免疫组库可共同帮助描述状态，不应被视为可以任意互换的矩阵。",
"sections": [
("先区分配对与非配对模态", "同一细胞 RNA+ADT 或 RNA+ATAC 属于 paired modality；不同细胞但共享组织/样本属于 unpaired。WNN、totalVI、MultiVI、MOFA 等方法的假设与输入不同。先核查 cell/sample IDs、模态缺失、feature coverage、训练设计和 donor/batch，再选择融合表示。\n\n配对细胞的模态权重可以反映信息贡献，不能解释为测量真实性比例。非配对整合的匹配关系是模型推断，不能产生原本没有的细胞级实验配对。RNA counts 和蛋白/峰矩阵分别保存，使用各自适当的 likelihood/normalization。"),
("ADT 与 ATAC 的专项入口", "ADT 需要 antibody panel、negative/isotype/background 信息及蛋白 counts；CLR、背景校正与 totalVI 等模型的处理语义分别记录。缺测蛋白不是零表达，抗体背景和 doublet 不能由 RNA QC 自动解决。\n\nATAC 常从 fragments、peak matrix、gene annotation 和 barcode 开始。检查 TSS enrichment、fragment count、nucleosome signal、FRiP 与 doublet，使用 TF-IDF/LSI 或适当模型。Gene activity 与 RNA 表达相关但不是相同测量；motif accessibility 不直接证明 TF 结合或活性。"),
("CNV 与克隆标签的解释", "表达推断 CNV 路线需要明确参考正常细胞、gene genomic position、表达处理与分组。inferCNV/CopyKAT 类结果受细胞状态、表达噪声、reference 和基因覆盖影响；它们可以提出候选拷贝数结构，不能替代 DNA 检测或临床判定。\n\nAIR/VDJ 入口需要 productive chains、CDR3、V/J、cell barcode、donor/sample 和 clonotype 规则。相同 clonotype 可支持克隆共享，结果受采样深度、双链匹配与多链/双细胞影响。CDR3 共享或模型 specificity score 不能独立确认抗原特异性。"),
("模态衔接与输出审核", "先输出每模态 QC 和 coverage，再形成融合 embedding、modality weights/latent、候选 CNV 或 clonotype 表。表达状态与克隆/染色质的关联按 donor/sample 审查，避免用同一病人细胞形成训练与测试泄漏。缺 fragments、ADT 原始 counts 或 VDJ table 时保留 RNA 路线，并在方案中列出所缺模态；不复制 RNA counts 模拟另一模态。"),
],
"goal": ["区分 paired/unpaired 模态与专属 QC。", "连接 RNA、ADT、ATAC、CNV 和 VDJ metadata。", "保持模型匹配、克隆与分子证据的边界。"],
"boundary": "融合表示、RNA 推断 CNV、motif activity 与 clonotype 模型提出候选结构；不能替代 DNA、蛋白结合、抗原识别或机制实验。",
}

NOTES["23"] = {
"lead": "完整多样本案例先建立可审计的实验设计，再连接 QC、标签与样本层级统计。PBMC3K 提供基础 post-count 入口；Kang 提供配对 pseudobulk 入口，两套数据承担不同验收任务。",
"sections": [
("案例输入与研究任务", "PBMC3K 是单供体基础数据，适合检查 R/Python 是否从同一底层 counts 得到可追溯的 QC、cluster marker 和图。Kang 数据包含 8 个供体两条件配对，适合演示 sample=donor×condition 和 CD14+ Monocytes 的 pseudobulk。不能用前者的细胞数代替后者的供体数，也不将两案例拼成一个共同实验。\n\nKang 来源 AnnData 的 label、replicate、cell_type 映射为 condition、donor 和 cell_type；保留 source columns。counts 使用经整数/非负审计的原始数据层，记录过滤和目标 cell type。两语言共享 counts、metadata 和 sample 纳入规则。"),
("将流程拆成可验收阶段", "首先输出 sample sheet 和各 donor×condition 的覆盖；随后检查 QC 与候选 labels，再按细胞类型聚合 counts，最后拟合配对模型 ~replicate+label 并写出 contrast。每个阶段以文件表与 manifest 交接，失败时停在实际阶段。来源教学代码若只用 ~label，不能据其 PCA 忽略配对设计。\n\nPBMC 基础图可检验表示链条，Kang marker/DE 表可检验统计链条。整合有助于注释时仍需回到原始 counts 聚合，保存未整合数据和整合参数。完整多样本研究还需对 QC、标签与 cell-type coverage 做敏感性审核。"),
("R/Python 对照的比较项目", "输入比较 gene/barcode 集合、顺序和 count sums；QC 比较规则/flag；pseudobulk 比较 sample×type、aggregate shape/count sum、design 和 contrast。R DESeq2 与 PyDESeq2 的版本、拟合与过滤细节不同，P 值不要求逐项相同；记录方向、有效样本、效应和差异的实际原因。\n\n聚类编号、UMAP 坐标和图片配色不作为数值等价标准。跨语言摘要只宣称已检查的字段；six-case smoke 也不验证所有整合、差异丰度、轨迹和通讯方法。"),
("案例交付与失败解释", "案例交付包含输入来源、环境版本、命令、metadata、counts 聚合、设计表、DE/marker 表、图和 validation_manifest。下载、依赖、模型或绘图失败分别记录 blocker 和退出状态；部分文件存在不等于整体完成。研究报告在方法输出之外写出独立重复、候选标签及 permitted inference，避免把演示数据结果当新疾病发现。"),
],
"goal": ["连接设计、QC、标签与配对统计。", "审核两个核心单细胞数据的不同用途。", "完成真实文件驱动的双语言验收。"],
"boundary": "核心运行记录验证限定数据与限定脚本；它不能验证全书专项，也不能将公开教学案例结果升级为新研究发现。",
}

NOTES["24"] = {
"lead": "空间联合案例先跑通同源 Visium 基础对象与几何检查，再审核单细胞 reference，决定是否进入标签转移或解卷积。基础案例与完整联合研究的完成状态分别记录。",
"sections": [
("同源空间输入与参考设计", "Human Breast Cancer Visium 来源包含 expression、positions、scale factors 与组织图像，核心 R/Python 读取同一底层数据。OSTA 的 Janesick 跨平台材料还涉及 Xenium 与 Chromium，平台测量并非同一批细胞；相邻切片也不能视作严格单细胞位置真值。\n\n联合研究需要另行审核 reference 的组织、sample/donor、condition、cell labels 和共有特征。建立 spatial sample sheet、reference sample sheet 与两者关系表。来源材料含 reference 并不等于当前案例已下载、清洗和拟合它，交付时必须分开列完成项与待执行项。"),
("空间基础阶段", "先验收矩阵、in_tissue、坐标方向/单位与图像缩放，再完成 expression QC、基础表示和 spatial QC 图。保存 barcode-linked coordinates.csv，防止过滤后的矩阵与位置错位。记录 spot 混合单位，不能把基础聚类标签写成真实单细胞标签。\n\n基础测试以输入一致性、对象 shape、count sum、coordinates 和输出存在为验收。它没有分割或真实组成 ground truth，不能承担 segmentation、deconvolution 或 cell-cell communication 的完整验证。"),
("联合建模阶段与单独验收", "在 reference 覆盖、gene mapping 和 labels 审核后选择 RCTD/SPOTlight/cell2location 等任务路线。分别保留 signatures、模型/训练参数、预测矩阵与 uncertainty。比较合理参考组成与参数下的稳健性，并以独立组织学或高分辨率资料评估；共享表达 marker 的一致性只支持内部合理性。\n\n可进一步做 domain/niche 与样本层级空间统计，但需要保留每阶段的输入与 graph。只有一张 Visium 片时，输出描述和候选模式；多条件研究需补真实 donor 重复及跨片对齐设计。"),
("病例交付与状态升级", "交付包括同源数据入口、空间 QC/geometry audit、reference readiness、所选联合方法、预测/实测字段说明和需要的验证。基础 runner 的成功只升级基础 case IDs。reference 不满足条件或训练未运行时，方案写 smoke-planned/blocked，保留 blocker；不生成占位解卷积表冒充估计。"),
],
"goal": ["完成同源 Visium 基础与几何验收。", "核对 spatial/reference 的真实关系。", "把联合建模与基础测试的状态分开。"],
"boundary": "同源基础输入不提供解卷积真值；跨平台预测与相邻切片关联不能证明精确细胞位置或真实通讯。",
}

NOTES["25"] = {
"lead": "分析 skill 应帮助研究者从任务与真实输入找到合适代码，生成可审阅的分析方案，并记录哪些部分已有证据。执行、科学判断和素材晋级继续遵循任务输入与验证要求。",
"sections": [
("先填写任务入口，再检索代码", "任务入口至少包括研究目标、任务、language preference、platform、输入对象、counts 语义、metadata、donor/condition、空间单位以及期望输出。R/Python 按任务选择；基础流程、配对 pseudobulk 与空间基础提供双入口，专项沿来源和已经支持的包选择。检索按 tasks、method IDs、source IDs、case IDs 与 validation_status 返回候选，不用文件标题相似度代替输入匹配。\n\n方法卡连接来源、代码单元、适用条件、坑点和状态。未经本地运行的 source-backed 代码仍可生成方案，但不可标 validated。课程原码与凝练 pattern 分别追踪 derived_from，避免失去来源，也避免把全部第三方材料公开镜像到书籍。"),
("方案包含可执行条件和待核查项", "方案说明输入审计、必要 metadata、选定方法及原因、步骤、候选代码、环境、预期文件、检查和解释边界。create_analysis_plan.py 生成 draft，缺 donor、condition、raw counts 或空间单位时列 blocker。它不会因为检索到一段代码就跳过设计审核，也不会覆盖已有方案以隐藏修改记录。\n\n把选择方法与实际运行分开。方案可以允许研究者补充数据后运行，或保留某专项为待验证。每次改 QC、labels、reference 或 design 应说明受影响的下游任务，防止旧结果在新输入上继续被引用。"),
("代码模板、产物与晋级", "可复用脚本尽量参数化 input/metadata/output_dir，保留来源字段与明确 expected_output。运行记录包含数据来源/校验、实际命令、版本、seed、退出状态、产物路径和 checks。仅 runner 或 smoke-test 的实际证据可以提升相应代码/案例状态；输入准备、文件复制和包安装不提升方法验证等级。\n\n六个核心 case IDs 分属 PBMC R/Python、Kang pseudobulk R/Python、Visium R/Python。通过限定小数据测试可以晋级这些入口；轨迹、GRN、空间 joint 等仍保留各自 source-backed 或待运行状态。程序输出与 permitted inference 一起交付，避免分析技术完成被误读为科学假设确认。"),
("维护与研究者复核", "课程和英文方法书更新后先保留 raw provenance，再更新派生文档、method card、代码任务标签和相关章节。研究者审阅方案中的对照、重复、参数与解释，记录人工修订。模板的默认参数属于起点；组织、平台和研究设计变化时重新审核。\n\n本书 active 25 章的 正文.md 为正文编辑面，与 index.qmd 的 body 必须一致。旧 12 章保留历史原稿，其正文和 qmd 曾有不同扩写阶段；它们只作为迁移来源，不以旧稿状态推断当前 active 章完成度。"),
],
"goal": ["从任务、输入和方法卡选择代码。", "生成有前提、产物和 blocker 的 draft 方案。", "依据真实运行证据晋级指定案例。"],
"boundary": "skill 检索与方案生成支持工作组织；它不验证科学设计、未运行代码、计算结果或生物学结论。",
}

NOTES["25"]["sections"][2] = ("模板调用与结果记录", "可复用脚本尽量参数化 input/metadata/output_dir，保留来源字段与 expected_output。实际运行前先阅读配套 README 的输入契约，用 --help 核对参数；跨项目调用时使用绝对脚本路径和当前项目输入/输出目录，避免在 SCST 根目录意外生成研究结果。\n\n六个核心 case IDs 分属 PBMC R/Python、Kang 配对 pseudobulk R/Python、Visium R/Python。运行记录保存数据来源/校验、命令、版本、seed、退出状态、产物和 checks。独立的来源、许可、代码晋级与维护要求集中于附录；使用者依据特定案例记录判断可复用范围，不把某入口成功推广到其他专项。")
NOTES["25"]["sections"].insert(3, ("检索与方案的操作路径", "研究者先用中文描述问题，例如“处理前后 CD14 单核细胞的表达差异”，再指定 differential/pseudobulk task、语言和对象。检索结果需要阅读 unit_id、输入对象、data_source、完整代码上下文、依赖和 validation_status；关键词命中不能保证输入兼容。若候选来自普通 log-normalized marker 流程，它不适合直接替代 donor-aware pseudobulk。\n\n调用 create_analysis_plan.py 时，--project 指向已有研究目录，--input 可以多次提供输入文件，--metadata 指向真实 CSV/TSV，--donor-col 和 --condition-col 明确字段。程序仅检查路径和有限 metadata，不读取表达矩阵；自动识别的 replicate/patient 等列名仍须人工核对实际含义。默认方案写入项目 docs/analysis_plans，重复写入采用新版本名保留旧稿。\n\n审阅 draft 时逐项填写实验单位、contrast、batch/配对、counts layer、label 来源和预期产物。缺文件或字段时先补材料，不能把检索返回的默认值当作已经确认。需要切换 R/Python 时重新检查对象与依赖，保持相同 counts/metadata 契约。"))
NOTES["25"]["sections"].insert(4, ("跨项目复用与失败返回", "配套核心 README 给出初次环境、显式取数、单项脚本和自有输入参数。先在固定教学数据上确认环境，再复制或引用 SCST 原创适配代码进入研究项目。输入准备和正式分析分开执行；脚本缺 gene/barcode、样本覆盖不足或 counts 非整数时返回问题，不用另一个同名数据替换。\n\n结果目录保存表格、图、对象与 validation_manifest。先检查退出码和 manifest checks，再阅读图表；若只有部分文件，应注明失败阶段和可以复用的已完成产物。方案自动列出的步骤需要研究者决定执行，skill 不因用户请求检索就自动启动分析。对于 trajectory、GRN、deconvolution 等未在核心测试中覆盖的专项，继续用方法卡查所需数据与独立 runner。\n\n新项目的数据、环境与旧记录不同，固定教学案例的通过记录只能证明原数据/参数下的成功。正式研究需要重新建立 input/output hashes、设计与模型检查；原始文献/数据来源的署名和许可要求继续适用。"))

MAINTENANCE_INHERITED = [("12-code-patterns-templates", ["12.1", "12.2", "12.3", "12.4", "12.5", "12.6", "12.7", "12.8"]),
                         ("11-case-library", ["11.2", "11.3", "11.8"])]

# Small, input-bound audit examples. Full workflows remain in source code units
# and in the six separately validated core scripts.
EXAMPLES = {
"01": ("python", "sample_sheet：每行一个实验样本，已有 donor_id、condition、batch", "设计覆盖表及配对缺失检查", '''import pandas as pd
sheet = pd.read_csv("sample_sheet.csv")
required = {"sample_id", "donor_id", "condition", "batch"}
assert required.issubset(sheet.columns)
assert sheet["sample_id"].is_unique
assert sheet[list(required)].notna().all().all()
coverage = pd.crosstab(sheet["donor_id"], sheet["condition"])
print(coverage)
print(pd.crosstab(sheet["condition"], sheet["batch"]))
# 不自动修补缺失配对；根据研究设计审核是否纳入。
coverage.to_csv("donor_condition_coverage.csv")'''),
"02": ("python", "inputs.json：真实上游文件、参考及参数记录", "缺输入清单；不执行 FASTQ 定量", '''import json
from pathlib import Path
record = json.loads(Path("inputs.json").read_text(encoding="utf-8"))
keys = ["sample_id", "chemistry", "reference", "quantifier_version",
        "raw_matrix", "filtered_matrix"]
missing = [k for k in keys if not record.get(k)]
for k in ["raw_matrix", "filtered_matrix"]:
    if record.get(k) and not Path(record[k]).exists():
        missing.append(f"file:{k}")
assert not missing, f"upstream provenance incomplete: {missing}"
# 该检查不能替代 reads/barcode/UMI 指标审核。'''),
"03": ("r", "已建立的 R 项目环境", "实际 R/包版本记录", '''dir.create("run_records", showWarnings = FALSE)
writeLines(capture.output(sessionInfo()), "run_records/sessionInfo.txt")
pkgs <- c("Seurat", "Matrix", "DESeq2")
versions <- vapply(pkgs, function(p) {
  if (requireNamespace(p, quietly = TRUE)) as.character(packageVersion(p))
  else NA_character_
}, character(1))
write.csv(data.frame(package = pkgs, version = versions),
          "run_records/package_versions.csv", row.names = FALSE)
# 缺包如实记录；sessionInfo 不能代替依赖锁文件。'''),
"04": ("python", "adata：已载入 AnnData，counts 明确位于 layers['counts']", "counts、ID、metadata 入口断言", '''import numpy as np
from scipy import sparse
assert adata.obs_names.is_unique and adata.var_names.is_unique
assert "counts" in adata.layers
x = adata.layers["counts"]
values = x.data if sparse.issparse(x) else np.asarray(x).ravel()
assert np.isfinite(values).all() and (values >= 0).all()
assert np.allclose(values, np.rint(values))
assert len(adata.obs) == x.shape[0]
assert len(adata.var) == x.shape[1]
print({"shape": x.shape, "count_sum": float(x.sum())})'''),
"05": ("python", "adata：X 为 raw counts，var 中已确认 gene symbols", "每细胞 QC 表，过滤规则另行审核", '''import scanpy as sc
adata.var["mt"] = adata.var_names.str.startswith("MT-")
sc.pp.calculate_qc_metrics(adata, qc_vars=["mt"],
                          percent_top=None, log1p=False, inplace=True)
cols = ["total_counts", "n_genes_by_counts", "pct_counts_mt"]
adata.obs[cols].to_csv("qc_metrics.csv")
# 先按 sample 和组织审查分布；这里不设通用排除阈值。'''),
"06": ("python", "adata：X 为 raw counts，obs['sample_id'] 为捕获样本", "counts 保留、log-normalized X、HVG 标志", '''import scanpy as sc
adata.layers["counts"] = adata.X.copy()
sc.pp.normalize_total(adata, target_sum=1e4)
sc.pp.log1p(adata)
sc.pp.highly_variable_genes(adata, flavor="seurat", n_top_genes=2000,
                          batch_key="sample_id")
assert "counts" in adata.layers
adata.var[["highly_variable"]].to_csv("hvg_flags.csv")
# flavor='seurat_v3' 使用 counts，不能直接替换到同一输入位置。'''),
"07": ("python", "adata：X 为 log-normalized expression，已有 HVG 标志", "PCA、邻居图、Leiden labels、UMAP", '''import scanpy as sc
sc.pp.pca(adata, n_comps=30, mask_var="highly_variable", random_state=0)
sc.pp.neighbors(adata, n_neighbors=15, n_pcs=30, random_state=0)
sc.tl.leiden(adata, resolution=0.5, flavor="igraph", n_iterations=2,
             random_state=0, key_added="cluster")
sc.tl.umap(adata, random_state=0)
adata.obs[["cluster", "sample_id"]].to_csv("cluster_sample.csv")
# PC/邻居数仅作起点；小对象需先检查可用 rank 和 cell 数。'''),
"08": ("r", "obj：QC 后 Seurat，RNA data 已归一化、identities 为候选 cluster", "cluster marker 候选表", '''DefaultAssay(obj) <- "RNA"
# 多 layers 的 Seurat v5 对象先审核是否需 JoinLayers。
markers <- FindAllMarkers(obj, only.pos = TRUE,
                          min.pct = 0.25, logfc.threshold = 0.25)
write.csv(markers, "cluster_markers.csv", row.names = FALSE)
obj$annotation_status <- "needs_review"
# marker 表只提出候选标签；保留参考、冲突和人工复核记录。'''),
"09": ("python", "adata：counts layer 与 batch 字段已审计", "scVI latent，raw counts 不覆盖", '''import scvi
scvi.model.SCVI.setup_anndata(adata, layer="counts", batch_key="batch")
model = scvi.model.SCVI(adata)
model.train()
adata.obsm["X_scVI"] = model.get_latent_representation()
model.save("scvi_model", overwrite=False)
# 评价生物信号与 batch mixing；DE 回到 counts 与样本设计。'''),
"10": ("r", "pb_counts：gene×sample 原始聚合 counts；design：行名匹配 sample", "配对 ~replicate+label DESeq2 结果", '''library(DESeq2)
stopifnot(identical(colnames(pb_counts), rownames(design)))
design$replicate <- factor(design$replicate)
design$label <- relevel(factor(design$label), ref = "ctrl")
mm <- model.matrix(~ replicate + label, data = design)
stopifnot(qr(mm)$rank == ncol(mm))
dds <- DESeqDataSetFromMatrix(pb_counts, design, ~ replicate + label)
dds <- DESeq(dds)
res <- results(dds, contrast = c("label", "stim", "ctrl"))
write.csv(as.data.frame(res), "paired_pseudobulk_de.csv")
# ctrl/stim 按来源实际 levels 核对；勿以细胞层级拟合替代聚合。'''),
"11": ("python", "metadata.csv：每细胞 sample_id/cell_type；sample sheet 保存 donor", "每样本 cell-type counts 与相对组成", '''import pandas as pd
meta = pd.read_csv("metadata.csv")
counts = pd.crosstab(meta["sample_id"], meta["cell_type"])
assert (counts.sum(axis=1) > 0).all()
proportions = counts.div(counts.sum(axis=1), axis=0)
counts.to_csv("cell_type_counts_by_sample.csv")
proportions.to_csv("cell_type_proportions_by_sample.csv")
# 该表尚未进行 DA 检验；继续审核 donor、条件与组成模型。'''),
"12": ("r", "de_table：预定 contrast 的 gene ID/stat；pathways：审核后的集合", "GSEA 结果及 gene-set 覆盖", '''library(fgsea)
ranks <- setNames(de_table$stat, de_table$gene_id)
ranks <- ranks[is.finite(ranks) & !is.na(names(ranks))]
stopifnot(!anyDuplicated(names(ranks)))
coverage <- vapply(pathways, function(g) sum(g %in% names(ranks)), integer(1))
write.csv(data.frame(pathway = names(coverage), measured = coverage),
          "gene_set_coverage.csv", row.names = FALSE)
gsea <- fgseaMultilevel(pathways, ranks, minSize = 15, maxSize = 500)
write.csv(as.data.frame(gsea)[, setdiff(names(gsea), "leadingEdge")],
          "gsea_results.csv", row.names = FALSE)'''),
"13": ("bash", "expression.loom、TF list、motif ranking 数据库均已核查", "关联、regulons、AUCell 三阶段文件", '''pyscenic grn expression.loom tf_list.txt -o adjacencies.tsv
pyscenic ctx adjacencies.tsv motif_rankings.feather \\
  --annotations_fname motif_annotations.tbl \\
  --expression_mtx_fname expression.loom --output regulons.csv
pyscenic aucell expression.loom regulons.csv -o aucell.loom
# 此处需要真实数据库文件；不是核心 smoke-test 的已运行专项。'''),
"14": ("python", "adata：真实 spliced/unspliced layers，subset/root 经生物学审核", "velocity 模型及诊断，仍需 phase portrait 复核", '''import scvelo as scv
assert {"spliced", "unspliced"}.issubset(adata.layers)
scv.pp.filter_and_normalize(adata, min_shared_counts=20, n_top_genes=2000)
scv.pp.moments(adata, n_pcs=30, n_neighbors=30)
scv.tl.recover_dynamics(adata)
scv.tl.velocity(adata, mode="dynamical")
scv.tl.velocity_graph(adata)
# fitted genes、phase portraits 与 graph 需另行检查。
# 普通 PBMC3K counts 不能构造所需两层。'''),
"15": ("python", "adata：一个样本的 normalized expression 与 reviewed cell_type", "LIANA LR 候选表；非配体分泌证明", '''import liana as li
assert adata.obs["sample_id"].nunique() == 1
li.mt.rank_aggregate(adata, groupby="cell_type", use_raw=False,
                     resource_name="consensus", verbose=True)
adata.uns["liana_res"].to_csv("lr_candidates.csv", index=False)
# 记录 LIANA/数据库版本及实际默认过滤，条件比较再汇总各样本。'''),
"16": ("r", "data_dir：同一 Visium Space Ranger 输出，含矩阵及 spatial 子目录", "Seurat counts 与 image/position 入口", '''library(Seurat)
obj <- Load10X_Spatial(data.dir = data_dir,
                      filename = "filtered_feature_bc_matrix.h5",
                      assay = "Spatial", slice = "breast")
stopifnot(ncol(obj) > 0, length(Images(obj)) > 0)
coords <- GetTissueCoordinates(obj)
write.csv(coords, "coordinates.csv")
# 审计 in_tissue、坐标方向/scale factors；不能只检查对象非空。'''),
"17": ("python", "adata：同源 Visium，obsm['spatial'] 与 uns['spatial'] 已载入", "坐标对照表与结构断言", '''import numpy as np
import pandas as pd
xy = np.asarray(adata.obsm["spatial"])
assert xy.shape == (adata.n_obs, 2)
assert np.isfinite(xy).all()
assert "spatial" in adata.uns
pd.DataFrame(xy, index=adata.obs_names, columns=["x", "y"]).to_csv(
    "coordinates.csv")
# 仍需检查单位、axis、图像尺寸及缩放；数值有限不是几何正确。'''),
"18": ("python", "adata：单片 Visium，normalized expression 与空间 coordinates", "指定 genes 的 Moran's I 表", '''import squidpy as sq
sq.gr.spatial_neighbors(adata, coord_type="grid", n_neighs=6)
genes = [g for g in genes_to_test if g in adata.var_names]
assert genes, "no measured test genes"
sq.gr.spatial_autocorr(adata, mode="moran", genes=genes, n_perms=100)
adata.uns["moranI"].to_csv("spatial_autocorrelation.csv")
# permutation 次数、权重和 FDR 范围需按研究方案设定。'''),
"19": ("python", "adata：单片、cell_type 已复核，空间图与单位已审计", "基于既定邻居图的标签富集与距离曲线", '''import squidpy as sq
assert adata.obs["sample_id"].nunique() == 1
sq.gr.nhood_enrichment(adata, cluster_key="cell_type", n_perms=1000)
sq.gr.co_occurrence(adata, cluster_key="cell_type")
# 结果在 uns；同时记录 spatial graph、permutation 与 distance bins。
# 多 sample 应分片运行后按生物重复汇总。'''),
"20": ("python", "spatial/ref AnnData：未拟合的联合输入", "共有 genes 与 reference coverage 审计，不执行解卷积", '''import pandas as pd
shared = spatial.var_names.intersection(ref.var_names, sort=False)
coverage = ref.obs.groupby(["sample_id", "cell_type"], observed=True).size()
assert len(shared) > 0
pd.Series(shared, name="gene_id").to_csv("shared_genes.csv", index=False)
coverage.rename("n_cells").to_csv("reference_coverage.csv")
# 审核覆盖与组织匹配后，选择模型及对应的 counts/normalization。
# 共有 genes 存在不表示解卷积结果已验证。'''),
"21": ("python", "sample_sheet.csv：空间实验样本含 donor/section/condition", "空间层级覆盖与独立单位表", '''import pandas as pd
sheet = pd.read_csv("sample_sheet.csv")
assert {"donor_id", "section_id", "condition"}.issubset(sheet.columns)
print(sheet.groupby("condition")["donor_id"].nunique())
print(pd.crosstab(sheet["donor_id"], sheet["condition"]))
sheet[["donor_id", "section_id", "condition"]].drop_duplicates().to_csv(
    "spatial_sampling_hierarchy.csv", index=False)
# section/FOV 数量不等于 donor 数；统计模型在设计审核后建立。'''),
"22": ("python", "rna/adt AnnData：宣称同细胞配对的两模态", "配对 cell ID 检查，不执行融合模型", '''assert rna.obs_names.is_unique and adt.obs_names.is_unique
shared_cells = rna.obs_names.intersection(adt.obs_names, sort=False)
assert len(shared_cells) > 0
rna_paired = rna[shared_cells].copy()
adt_paired = adt[shared_cells].copy()
assert rna_paired.obs_names.equals(adt_paired.obs_names)
# 分别进行 RNA/ADT QC；ADT features 不改成 RNA genes。
# 未配对数据不能通过相似表达补成实验配对。'''),
"23": ("python", "核心配对 pseudobulk 输入已独立准备", "调用公开核心脚本；根据实际 manifest 认定状态", '''# 从仓库根运行；数据路径和模型在脚本/参数记录中核对。
# python examples/core/kang_pseudobulk.py
# Rscript examples/core/kang_pseudobulk.R
# python scripts/validation/run_core_validation.py --execute
# 先检查 metadata、样本覆盖和 design，再阅读 DE 表。
# 验收记录保存在 outputs/core_validation，不将本地大数据放入书籍。'''),
"24": ("python", "核心 Visium 输入已独立准备；reference joint 尚需审核", "空间基础脚本入口与 joint 未完成项", '''# 从仓库根运行：
# python examples/core/visium.py
# Rscript examples/core/visium.R
# 基础成功后另列 reference readiness、method 与 joint output contract。
# 不以坐标/QC 图的成功替代解卷积、SVG/domain 或通讯实测。'''),
"25": ("bash", "SCST 仓库及真实输入/metadata 路径", "draft analysis_plan.json/md，不执行统计分析", '''python scripts/create_analysis_plan.py --project study_demo \\
  --goal "比较处理前后单核细胞表达" --task pseudobulk \\
  --language python --platform scrna-seq \\
  --input counts.h5ad --metadata sample_sheet.csv \\
  --donor-col donor_id --condition-col condition
# 以脚本 --help 核对可用参数；补齐实际字段后审阅 draft。'''),
}
