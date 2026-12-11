---
title: SCST全书逐节教学改写方案
created: 2026-10-03
type: maintenance
status: active
topics: [teaching-rewrite, chapter-plan, source-coverage]
source_files: [../scst_chapters.json]
related: [ch06.md, ch10.md, ch17.md]
wiki_role: maintenance
source_count: 25
last_reviewed: 2026-10-03
claims: []
relations: []
---

# SCST全书逐节教学改写方案

第6章的实际讲解标准已获用户认可：“很好，按照这种标准继续”。第10、17章按同一标准补成详细样章，等待内容反馈；其余22章保持现有稿，本表确定后续逐节展开、前置关系与案例安排。没有把计划表当作已完成的素材验收。

每个知识点展开研究问题、数据形成、原理、选择、操作、读图、解释与练习中相关环节。先中文说明，再短代码、参数/对象/输出说明；必要公式由手算例子引出。篇幅不设固定字数，源材料的相关背景/计算/经验要逐点决定去向。

## 前置与连续案例

PBMC主线支持基础对象、QC、归一化、降维及注释练习；该来源单供体，不能据此做多供体条件推断。Kang主线保留8供体ctrl/stim，用于样本比较和完整多样本案例。乳腺Visium从平台输入走到几何与QC；后续联合分析所需参考与跨平台关系单独核实，不能仅因名称相近就声称同一细胞或同一切片。

来源中的DLPFC、嵌合小鼠、分化/成像等案例独立标明数据与问题差异。未运行的来源专题仍为source-backed，不继承基础实例通过。第22章保留研究专项的输入条件、证据边界和延伸入口。

## 逐章逐节安排

### 第1章：研究问题、实验设计与统计单位

前置章节：无，补基本研究术语。连续案例：PBMC + Kang研究设计。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch01-plan-01 / 把疾病/机制问题写成可检验的研究目标 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch01-plan-02 / 供体、样本、文库、细胞的层级与独立重复 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch01-plan-03 / 配对、随机化、批次与完全混杂的具体例子 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch01-plan-04 / 组织处理、细胞富集和抽样改变观察总体 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch01-plan-05 / 条件比较、组成变化和机制假设的区别 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch01-plan-06 / 最小metadata表、缺失信息与纳入排除条件 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch01-plan-07 / 预期效应、供体覆盖与功效的限制 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch01-plan-08 / 以Kang设计练习辨认统计单位与解释边界 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-763294696d572cf7` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/01_Introduction/02_Single-cell_RNA_sequencing.md`；`wb-cbedf11f8518f977` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/05_Dealing_with_conditions/01_Differential_gene_expression_analysis.md`。

### 第2章：从测序到 count：上游流程与三行分析模型

前置章节：1。连续案例：PBMC + Kang研究设计。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch02-plan-01 / 细胞/细胞核捕获、逆转录和文库形成的背景 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch02-plan-02 / barcode、UMI、read、feature逐个解释与小例子 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch02-plan-03 / 参考基因组、基因注释与探针式平台的差异 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch02-plan-04 / FASTQ-to-count输入、步骤、日志和输出契约 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch02-plan-05 / 过滤/未过滤矩阵、空液滴与background的关系 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch02-plan-06 / 三行模型怎样区分计算流程和推断任务 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch02-plan-07 / 上游版本、样本表、校验值与问题回查 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch02-plan-08 / 从同源counts交接给QC而不把上游跑通当作研究完成 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-262192fe912d7604` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/01_Introduction/03_Raw_data_processing.md`；`wb-97c109fc0913197b` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/02_Sequencing_based_Platforms/02_Reads_to_Counts.md`。

### 第3章：R/Python 可复现环境与项目组织

前置章节：1, 2。连续案例：PBMC + Kang研究设计。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch03-plan-01 / 研究目录、数据原件、代码、结果和报告各放哪里 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch03-plan-02 / 解释器、包、项目库和PATH的基本概念 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch03-plan-03 / Python独立环境与依赖锁定的中文操作 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch03-plan-04 / R项目库、renv与R/Bioconductor版本配合 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch03-plan-05 / Windows主路径及Pixi/WSL/Linux专项适用条件 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch03-plan-06 / 固定seed、线程、浮点差异与可重复范围 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch03-plan-07 / 参数、命令、日志、hash与运行清单 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch03-plan-08 / 用已有PBMC/Kang/Visium环境完成读写与排错练习 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-2c18656a84bc63d0` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/01_Introduction/06_Interoperability.md`。

### 第4章：表达对象、metadata 与 R/Python 互操作

前置章节：2, 3。连续案例：PBMC + Kang研究设计。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch04-plan-01 / gene×cell与cell×gene方向的手算/转置 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch04-plan-02 / 稀疏矩阵、零、NA和整数counts的区别 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch04-plan-03 / Seurat的assay/layer与SCE/SPE的字段 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch04-plan-04 / AnnData X/layers/obs/var/obsm/uns逐项用途 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch04-plan-05 / gene ID/symbol、barcode与sample ID的唯一性 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch04-plan-06 / 按ID连接metadata和过滤后同步切片 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch04-plan-07 / 原始、归一化、scaled与residual矩阵的用途 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch04-plan-08 / 互操作保存检查、未保留字段与连续对象练习 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-ae90ca587c54411e` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/01_Introduction/04_Fundamental_data_structures_and_frameworks.md`；`wb-2c18656a84bc63d0` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/01_Introduction/06_Interoperability.md`；`wb-f0702f5fb0690b03` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/01_Background/08_Python_Interoperability.md`。

### 第5章：单细胞与单核 RNA 数据质量控制

前置章节：1, 4。连续案例：PBMC + Kang研究设计。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch05-plan-01 / 低量、背景、双细胞与生物状态的形成原因 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch05-plan-02 / library size、检出数、MT比例的手算与分布 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch05-plan-03 / 按样本和组织判断阈值、snRNA与panel差异 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch05-plan-04 / 空液滴/ambient输入条件与本例缺口 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch05-plan-05 / 双细胞算法结果、置信度与非真值限制 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch05-plan-06 / QC前后细胞/样本保留表与空间/类型偏倚 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch05-plan-07 / PBMC两语言读取、QC标记和保存连续步骤 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch05-plan-08 / 阈值敏感性、错误输入、读图与解答 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-0263a291283c3756` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/02_Preprocessing_and_visualization/01_Quality_Control.md`。

### 第6章：归一化、变换与高变基因选择

前置章节：2, 4, 5。连续案例：PBMC + Kang研究设计。

当前状态：讲解标准已获用户认可，SCT收敛限制保留。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch06-plan-01 / 捕获与测序造成计数差异的实验背景 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch06-plan-02 / library size、size factor、target sum逐步演算 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch06-plan-03 / 伪计数、自然log1p及不同矩阵用途 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch06-plan-04 / 均值—方差关系与HVG选择 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch06-plan-05 / scran pooling/deconvolution的直观与公式 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch06-plan-06 / Pearson residual/SCTransform的模型与假设 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch06-plan-07 / PBMC双语言主路线、参数、对象变化与图表 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch06-plan-08 / 来源专题、10题答案及SCT收敛未确认的保留 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-029849c157dee2c8` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/02_Preprocessing_and_visualization/02_Normalization.md`；`wb-167274db857867c4` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/02_Preprocessing_and_visualization/03_Feature_selection.md`；`wb-69e69606b4975cc9` / `materials/markdown/workbuddy_sc00_2026/documents/OSCA_Book/markdown/OSCA.basic/02-normalization.md`；`wb-1c362b7bba4461e4` / `materials/markdown/workbuddy_sc00_2026/documents/OSCA_Book/markdown/OSCA.basic/03-feature-selection.md`。

### 第7章：降维、图构建与聚类

前置章节：6。连续案例：PBMC + Kang研究设计。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch07-plan-01 / 从gene空间理解中心化、PCA与loading | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch07-plan-02 / 方差、主成分数、elbow图与噪声的区别 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch07-plan-03 / 距离、近邻数和邻接图怎样形成 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch07-plan-04 / UMAP/t-SNE轴与局部邻近的解释范围 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch07-plan-05 / 图聚类、resolution及随机seed的作用 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch07-plan-06 / cluster命名与marker证据之间的关系 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch07-plan-07 / PBMC双语言从前章对象连续执行 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch07-plan-08 / 改参数/下采样/marker复核、读图和常见错误 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-723cb39cbf629ce0` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/02_Preprocessing_and_visualization/04_Dimensionality_Reduction.md`；`wb-b59c5c484e67c84d` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/03_Identifying_cellular_structure/01_Clustering.md`。

### 第8章：细胞类型注释与标签复核

前置章节：5, 7。连续案例：PBMC + Kang研究设计。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch08-plan-01 / 细胞类型、状态与分辨率的生物学背景 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch08-plan-02 / marker表达覆盖、特异性与阴性证据 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch08-plan-03 / dot/violin/heatmap中轴、颜色、比例的含义 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch08-plan-04 / 参考映射的输入、参考偏差和未知类型 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch08-plan-05 / 粗到细注释与层级label、混合marker复核 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch08-plan-06 / 置信度、不确定和未分类对象如何保存 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch08-plan-07 / PBMC完整手动/辅助路线与可核对注释表 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch08-plan-08 / 来源专题及注释错误如何传入DE/组成分析 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-dee084823dcd9559` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/03_Identifying_cellular_structure/02_Annotation.md`。

### 第9章：多样本与跨批次整合

前置章节：1, 6, 8。连续案例：PBMC + Kang研究设计。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch09-plan-01 / 批次技术来源与真实条件变化的区别 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch09-plan-02 / 整合目标与是否需要整合的决策 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch09-plan-03 / 样本/供体覆盖、细胞类型缺失与混杂 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch09-plan-04 / 整合输入、HVG、latent与原始counts保存 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch09-plan-05 / R/Python路线的适用对象和参数 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch09-plan-06 / 混合程度、保留生物差异与负对照诊断 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch09-plan-07 / Kang配对案例中整合与统计设计的接口 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch09-plan-08 / 过校正、未匹配状态与敏感性检查 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-8cfe797fe79dd76f` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/03_Identifying_cellular_structure/03_Data_integration.md`。

### 第10章：Pseudobulk 与样本层级差异表达

前置章节：1, 4, 5, 8。连续案例：Kang + 专项来源案例。

当前状态：详细样章已完成，内容审阅待反馈。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch10-plan-01 / 同一供体内相关与伪重复的演算 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch10-plan-02 / Kang刺激实验、全部8供体配对及元数据 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch10-plan-03 / 原始cell counts到sample counts连续求和 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch10-plan-04 / 设计矩阵、秩、缺失组合与残差维度 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch10-plan-05 / size factors、离散度、Wald、BH与NA | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch10-plan-06 / R/DESeq2和Python/PyDESeq2完整路线 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch10-plan-07 / 火山/MA式/供体配对/诊断图及实现差异 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch10-plan-08 / OSCA来源专题、12题与逐点台账 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-cbedf11f8518f977` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/05_Dealing_with_conditions/01_Differential_gene_expression_analysis.md`。

### 第11章：细胞组成与差异丰度

前置章节：1, 8, 10。连续案例：Kang + 专项来源案例。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch11-plan-01 / 抽样细胞组成与组织真实丰度的区别 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch11-plan-02 / 每供体×条件的cell-type计数与分母 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch11-plan-03 / 比例之和为1与一个类型上升的连带效应 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch11-plan-04 / 配对设计、低量/缺失类型与多重检验 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch11-plan-05 / 比例图、配对图及效应/置信区间阅读 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch11-plan-06 / 统计路线的对象、模型假设和适用条件 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch11-plan-07 / Kang同一label表承接DE，双语言入口 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch11-plan-08 / 注释/QC/抽样敏感性与因果边界 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-f7cc6ce44b108d7f` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/05_Dealing_with_conditions/02_Compositional_analysis.md`。

### 第12章：通路、基因集评分与基因程序

前置章节：6, 10。连续案例：Kang + 专项来源案例。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch12-plan-01 / 从单gene发现到集合问题的背景 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch12-plan-02 / 基因集来源、物种、ID与版本映射 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch12-plan-03 / ORA的背景universe与小表演算 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch12-plan-04 / 排名富集的方向、排序量和多重校正 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch12-plan-05 / gene-set score与差异通路检验的区别 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch12-plan-06 / 基因程序/NMF因子的输入及可解释性 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch12-plan-07 / 承接Kang DE，R/Python通路与读图操作 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch12-plan-08 / 重叠集合、低覆盖和数据驱动选择的限制 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-e0326217a592dacc` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/05_Dealing_with_conditions/03_Gene_set_enrichment_and_pathway_analysis.md`。

### 第13章：转录调控网络与扰动分析

前置章节：8, 10, 12。连续案例：Kang + 专项来源案例。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch13-plan-01 / 共表达、TF活性、GRN与直接调控证据 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch13-plan-02 / TF/target集合、motif和模型输入要求 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch13-plan-03 / 网络推断、重要性与符号的含义 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch13-plan-04 / R/Python或专项语言路线的参数与输出 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch13-plan-05 / 扰动/guide信息、靶点效率与对照设计 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch13-plan-06 / 细胞状态、细胞数、混杂与样本层级 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch13-plan-07 / 来源扰动案例与主案例的差异 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch13-plan-08 / 网络图、稳健性、假设及独立实验验证入口 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-625fdb18e9e258b8` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/06_Modeling_mechanisms/01_Gene_regulatory_networks.md`；`wb-c92993376b0961dc` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/05_Dealing_with_conditions/04_Perturbation_modeling.md`。

### 第14章：轨迹、RNA velocity 与谱系证据

前置章节：7, 8, 9。连续案例：Kang + 专项来源案例。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch14-plan-01 / 连续状态、真实时间与pseudotime的区别 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch14-plan-02 / 近邻图、根节点、分支与方向假设 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch14-plan-03 / 轨迹方法输入、参数和可识别条件 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch14-plan-04 / 沿轨迹变化的gene与样本相关性 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch14-plan-05 / spliced/unspliced、velocity原理和限制 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch14-plan-06 / 谱系条码与实验时间提供的额外证据 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch14-plan-07 / 来源分化案例连续操作和图表解释 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch14-plan-08 / 根节点/采样敏感性与不把箭头当作命运证明 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-fc1e21fa6db97fb6` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/04_Inferring_trajectories/01_Pseudotemporal_ordering.md`；`wb-5373705add1144e1` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/04_Inferring_trajectories/02_RNA_velocity.md`；`wb-f9bbb22dd5dc61d2` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/04_Inferring_trajectories/03_Lineage_tracing.md`。

### 第15章：单细胞配体受体通讯分析

前置章节：8, 10。连续案例：Kang + 专项来源案例。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch15-plan-01 / 配体/受体、细胞通讯与观测表达的关系 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch15-plan-02 / 数据库版本、复合物与物种/ID映射 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch15-plan-03 / sender/receiver、表达覆盖和cell labels | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch15-plan-04 / 表达汇总、score与统计null的层级 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch15-plan-05 / 供体重复、比较方向和多重检验 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch15-plan-06 / 专项工具路线、输入/输出与参数 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch15-plan-07 / 来源通讯案例、网络图和单对候选复核 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch15-plan-08 / 共表达、共定位、信号发生及因果验证边界 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-d9ebcf19c603bb76` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/06_Modeling_mechanisms/02_Cell-cell_communication.md`。

### 第16章：空间平台、观测单位与数据入口

前置章节：1, 2, 4。连续案例：乳腺Visium + 分开的成像来源专题。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch16-plan-01 / 捕获型与成像型数据形成过程 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch16-plan-02 / spot/bin/cell/molecule/蛋白强度的单位 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch16-plan-03 / FFPE/FF、探针panel、图像通道与测量背景 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch16-plan-04 / 切片、ROI、供体重复与实验设计 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch16-plan-05 / 平台导出文件、版本、coordinate/image契约 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch16-plan-06 / Visium/HD/Xenium/CosMx输入选择 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch16-plan-07 / 原始数据、本地镜像和小型公开资产要求 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch16-plan-08 / 从平台背景交接第17章而不先混合所有对象 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-667d4147f559102b` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/01_Background/07_Example_Datasets.md`；`wb-69bd91ca17436509` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/02_Sequencing_based_Platforms/01_Introduction.md`。

### 第17章：空间 QC、图像、坐标、分割与可视化

前置章节：3, 4, 16。连续案例：乳腺Visium + 分开的成像来源专题。

当前状态：详细样章已完成，内容审阅待反馈。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch17-plan-01 / 四类Visium文件与barcode连接 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch17-plan-02 / scale、轴方向、物理单位及仿射演算 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch17-plan-03 / 乳腺Visium双语言导入/QC/图像保存 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch17-plan-04 / 分布/位置/overlay与全局/局部QC读图 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch17-plan-05 / 分割、分子归属、三维混合与蛋白强度 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch17-plan-06 / Xenium/CosMx来源输入、控制探针和形态 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch17-plan-07 / FOV接边、旧/新score、阈值版本冲突 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch17-plan-08 / 12题、真实验证状态和来源台账 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-f0702f5fb0690b03` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/01_Background/08_Python_Interoperability.md`；`wb-a98c024ad99feea0` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/03_Imaging_based_Platforms/02_Segmentation.md`；`wb-6c1b783f40e37233` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/03_Imaging_based_Platforms/03_Quality_Control.md`。

### 第18章：空间变异基因与空间 domain

前置章节：6, 17。连续案例：乳腺Visium + 分开的成像来源专题。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch18-plan-01 / 空间变化、表达量变化与空间异质性的区别 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch18-plan-02 / 坐标/邻接、表达输入与QC参照 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch18-plan-03 / 空间自相关、null与检验量的数值例子 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch18-plan-04 / SVG筛选、测试集合与多重校正 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch18-plan-05 / domain的特征/图/分辨率及非病理真值限制 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch18-plan-06 / R/Python入口与专项方法适用条件 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch18-plan-07 / 承接乳腺Visium对象，保存真实结果图 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch18-plan-08 / QC/空间尺度/切片变化的敏感性与失败诊断 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-ca29f132fffdc3cd` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/09_Spatial_omics/04_Spatially_variable_genes.md`；`wb-41ffa1225cca8fda` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/09_Spatial_omics/03_Spatial_domains.md`；`wb-7975a6091cd5bbb6` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/04_Platform_Independent_Analyses/04_Feature_Selection_Testing.md`。

### 第19章：空间邻域、niche 与共定位

前置章节：8, 17, 18。连续案例：乳腺Visium + 分开的成像来源专题。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch19-plan-01 / 细胞邻域、组织区域与niche的研究定义 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch19-plan-02 / 距离/物理单位/kNN/半径/格点邻接 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch19-plan-03 / 空洞、FOV、边缘和多切片的空间图约束 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch19-plan-04 / 邻居类型组成及分母的手算 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch19-plan-05 / niche识别、参数和标签不确定性 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch19-plan-06 / 同片相关、样本比较与置换null条件 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch19-plan-07 / 主空间对象及成像来源专题的分别操作 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch19-plan-08 / 图例、尺度敏感性、空间相邻与互作边界 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-52e9f80533f86e83` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/09_Spatial_omics/02_Neighborhood_analysis.md`；`wb-255818dadb7ac7a2` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/03_Imaging_based_Platforms/05_Neighborhood_Analysis.md`。

### 第20章：单细胞空间联合分析与解卷积

前置章节：8, 9, 16, 17。连续案例：乳腺Visium + 分开的成像来源专题。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch20-plan-01 / 联合问题：映射、解卷积、整合分别是什么 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch20-plan-02 / 参考细胞类型、组织/条件匹配与覆盖 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch20-plan-03 / panel交集、ID、测量差异和输入矩阵 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch20-plan-04 / spot混合模型、比例/丰度与不确定性 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch20-plan-05 / R/Python入口及专项方法的条件选择 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch20-plan-06 / 残差、已知位置、未知类型与诊断 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch20-plan-07 / 乳腺联合案例需核实同源关系与参考输入 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch20-plan-08 / 结果地图、分辨率、参考偏差及验证限制 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-ecaf70292f621556` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/09_Spatial_omics/05_Spatial_deconvolution.md`；`wb-239f2cd4a4ca1d19` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/02_Sequencing_based_Platforms/05_Deconvolution.md`。

### 第21章：空间样本层级统计与通讯

前置章节：1, 10, 17, 19, 20。连续案例：乳腺Visium + 分开的成像来源专题。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch21-plan-01 / 空间单元相关与样本层级统计 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch21-plan-02 / 区域/距离/共定位问题怎样设定比较 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch21-plan-03 / 图、距离、统计量与null model的例子 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch21-plan-04 / 置换约束、多重检验、跨片/供体设计 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch21-plan-05 / 空间通讯的数据库、覆盖和邻接前提 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch21-plan-06 / R/Python统计入口与专项语言选择 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch21-plan-07 / 承接niche/联合结果而保留原始来源 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch21-plan-08 / 共定位、通讯score、机制与实验验证边界 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-cbca7184bfb6214f` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/04_Platform_Independent_Analyses/06_Spatial_Statistics.md`；`wb-7305721d1bb5972e` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/05_Multiple_Sample_Analyses/01_Differential_Spatial_Patterns.md`；`wb-e1d8caff90166fac` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/05_Multiple_Sample_Analyses/02_Differential_Colocalization.md`。

### 第22章：多模态、CNV、ADT、ATAC 与免疫组库衔接

前置章节：2, 4, 8, 10。连续案例：专项来源，输入条件核实后使用。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch22-plan-01 / ATAC/ADT测量对象与RNA接口 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch22-plan-02 / 可及性/motif/TF活性及蛋白信号的证据差异 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch22-plan-03 / CNV推断、参考细胞与DNA验证边界 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch22-plan-04 / Perturb-seq guide、扰动对照与效率 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch22-plan-05 / TCR/BCR contig、clonotype与供体比较 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch22-plan-06 / 各专项最低输入、依赖与适用语言 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch22-plan-07 / 来源案例与延伸章节/官方资料入口 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch22-plan-08 / 解释“何时适合进入专项”而不冒充所有专项完整实测 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-f6b3fefd369a6e4a` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/12_Multimodal_integration/01_Paired_integration.md`；`wb-60c6ad10ed3abb70` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/08_Chromatin_Accessibility/02_Quality_Control.md`；`wb-222b2fd779c716d0` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/10_Surface_protein/02_Normalization.md`；`wb-736714f9d390d010` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/11_Adaptive_immune_receptor_repertoire/02_Clonotype_analysis.md`。

### 第23章：多样本单细胞研究案例

前置章节：1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12。连续案例：Kang完整多样本案例。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch23-plan-01 / 以Kang完整多样本设计建立项目与输入清单 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch23-plan-02 / 从raw counts到QC/metadata的连续记录 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch23-plan-03 / 归一化、聚类、注释与整合选择及理由 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch23-plan-04 / 按供体×条件×类型检查保留和缺失 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch23-plan-05 / pseudobulk DE/组成/通路的结果连接 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch23-plan-06 / 图表、参数、失败与语言差异的实际记录 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch23-plan-07 / 报告写法、证据限制与样本层级推断 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch23-plan-08 / 下载脚本、对象契约、运行清单与重跑练习 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-cbedf11f8518f977` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/05_Dealing_with_conditions/01_Differential_gene_expression_analysis.md`；`wb-8cfe797fe79dd76f` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/03_Identifying_cellular_structure/03_Data_integration.md`。

### 第24章：空间与单细胞联合研究案例

前置章节：16, 17, 18, 19, 20, 21。连续案例：乳腺Visium联合案例，参考关系待核实。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch24-plan-01 / 确认乳腺空间与单细胞参考的来源关系 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch24-plan-02 / counts/coords/image/panel与研究目标清单 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch24-plan-03 / 同源对象连续QC及几何复核 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch24-plan-04 / 注释/解卷积结果与不确定性 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch24-plan-05 / SVG/domain/niche方法选择与实际检查 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch24-plan-06 / 空间比较/通讯候选与样本限制 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch24-plan-07 / 每步图表和数据/参数生成记录 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch24-plan-08 / R/Python入口、专项状态与完整报告练习 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-667d4147f559102b` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/01_Background/07_Example_Datasets.md`；`wb-15b860d5b471345b` / `materials/markdown/workbuddy_sc00_2026/documents/OSTA_Book/06_Cross_Platform_Analyses/03_Workflow_Xenium_Visium.md`；`wb-ecaf70292f621556` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/09_Spatial_omics/05_Spatial_deconvolution.md`。

### 第25章：代码模板、结果记录与分析 skill 使用

前置章节：3, 4, 23, 24。连续案例：跨项目检索/方案，状态尚未执行。

当前状态：待逐点选取素材和改写正文。

| 逐节知识点 | 讲解与验收要求 |
|:---|:---|
| ch25-plan-01 / 把研究目标和输入写成可检索任务 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch25-plan-02 / 中心库发现、路径和来源版本 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch25-plan-03 / 代码候选ID、验证状态与适配点 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch25-plan-04 / R/Python/平台过滤及无适用候选情况 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch25-plan-05 / 统计设计缺失、来源冲突与未决项 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch25-plan-06 / 生成docs/analysis_plans中的可编辑方案 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch25-plan-07 / “尚未执行”、生成候选与实际运行的区别 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |
| ch25-plan-08 / 跨项目PBMC/Kang/Visium查询与方案练习 | 补前置与因果解释；操作说明/参数/对象变化/图表/练习按本知识点配置 |

优先来源：`wb-2c18656a84bc63d0` / `materials/markdown/workbuddy_sc00_2026/documents/sc-best-practices_ebook/01_Introduction/06_Interoperability.md`。

## 素材覆盖与案例状态

本方案来源目标由现有25章映射和388份WorkBuddy登记材料匹配；这是定位目标。逐片段阅读、冲突核对、同源合并、采用/不采用与理由仍要在各章正文改写前填写，不能自动把全文件标为已使用。JSON文件保留各知识点、来源身份、前置、方法ID、案例与状态。

第6章56条、第10章41条、第17章54条逐点记录已连接正文位置；其他22章的176个逐节计划点尚未完成片段台账。每个主要操作新增时实际运行并保存输入/环境/参数/命令/输出，未运行专项真实保留状态。

## 分部交付与发布

先根据第10、17章反馈校准讲解，再依次改写第1—9、10—15、16—22、23—25章。每部提供实际正文、源台账、下载代码和本地预览，检查前后对象与连续主线。用户已认可的详细正文不再由短模板覆盖。

全书内容审阅及必要运行、同步、素材/wiki/book/skill检查与HTML页面验收后，统一更新公开网站。本轮仅本地样章与可审查维护记录，不把22章计划状态改为完成。
