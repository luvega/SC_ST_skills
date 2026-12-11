---
title: "Liu 等 Cancer Cell 2025：CAF 空间邻域与跨平台验证"
created: 2026-12-12
type: method-note
status: active
topics: [CAF, spatial-niche, neighborhood, NMF, Visium, CosMx, MERSCOPE, Xenium, CODEX, IMC]
source_files:
  - "https://doi.org/10.1016/j.ccell.2025.03.004"
  - "https://pmc.ncbi.nlm.nih.gov/articles/PMC12074878/"
related: [workflow-routing.md]
wiki_role: method
source_count: 2
last_reviewed: 2026-12-12
claims: []
relations: []
---

# CAF 空间亚型：先看每个 CAF 周围的细胞

用这项研究回答一类问题：同样注释为癌相关成纤维细胞（CAF）的细胞，是否处在不同的局部细胞组成中？原研究先用 CosMx 与 MERSCOPE 刻画邻域，再用 Xenium、常规 Visium、COMET、CODEX 和 IMC 检查相似组织格局或补充其他证据。邻域亚型由周围细胞组成定义。基因表达、蛋白和组织形态用于解释这些亚型，空间编号也不能直接替代 myCAF、iCAF 或 apCAF 的分子注释。[Liu 等，Cancer Cell 2025](https://doi.org/10.1016/j.ccell.2025.03.004)

## 输入和任务分流

| 手头数据 | 先做哪一步 | 需要的字段和产物 |
|:---|:---|:---|
| CosMx、MERSCOPE、Xenium 细胞级空间 RNA | 在各平台内做 QC、注释，再以 CAF 为中心构建固定半径邻域 | 细胞 × 基因计数、配准后的整片坐标、坐标单位、切片和患者 ID、FOV、主要细胞类型、CAF 标记。最低产物是一张 CAF × 邻居细胞类型的比例矩阵 |
| 常规 Visium | 先用注释完整的 scRNA-seq 参考做 spot 解卷积，再构建六邻接 spot 邻域 | raw spot 计数、阵列行列、组织掩膜、spot barcode、基因 ID 对齐的参考 raw counts 和细胞类型。产物是 CAF 富集 spot × 邻居细胞类型估计比例 |
| CODEX、IMC 或 COMET | 有独立细胞注释和质心时做 TMA 内邻域。仅有 COMET 图像时核对形态与蛋白定位 | 蛋白强度或图像、分割、核心区和患者 ID、配准及蛋白面板。TMA core 之间各有坐标原点。临床分析以患者为单位 |

同一位置表既可能含 FOV 内坐标也可能含全局坐标。先核对图像上的配准，确认 µm 尺度、方向和无重复 cell ID。CosMx 核对 FOV 放置表及分割。MERSCOPE 和 Xenium 核对质心、边界与检测分子是否来自同一次导出。表达注释使用各平台实际覆盖的谱系 marker。邻域输入必须包含肿瘤或上皮细胞，否则会丢失原研究的肿瘤邻域。原研究在**基质整合步骤**排除上皮和肿瘤细胞，开展邻域计数时应另保留全组织的可用细胞标签。[STAR Methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC12074878/)

原研究把三个成像 RNA 平台分别处理。切片内的表达路线用 `SCTransform` 后依次做 `RunPCA`、`FindNeighbors`、`FindClusters`。基质细胞按样本分开做 `NormalizeData`、`SelectIntegrationFeatures`、`ScaleData` 和 PCA，再通过 `FindIntegrationAnchors` 的 RPCA 与 `IntegrateData` 进行整合。保留每个平台的原始计数、样本级 QC 表和标注依据。较少探针覆盖可能限制 CAF 分子分型，但在主要细胞类型可靠可辨的前提下，邻域组成仍可估计。[STAR Methods 与图 S1](https://pmc.ncbi.nlm.nih.gov/articles/PMC12074878/)

## 从 80 µm 圆到空间亚型

1. **按切片建邻域。** 原研究以每个 CAF 的质心为圆心，半径 80 µm，统计圆内各种细胞类型的数量。邻域大小受组织密度和边界影响，约 100 个邻居是该研究的描述值。对新数据明确中心是否计入、图像边缘如何处置和空邻域如何记录。位置未配准时先修正 FOV；边界处建议额外记录有效面积或边界标记。不要跨患者、切片或 TMA core 建边。
2. **一行一个 CAF。** 对中心 $i$ 和类型 $t$，令 $n_{it}$ 是该圆内类型 $t$ 的数量，$p_{it}=n_{it}/\sum_t n_{it}$。保留原数量和分母，同时输出比例。示例中 20 个邻居有 8 个上皮、6 个基质、4 个髓系、2 个淋巴细胞，邻域向量就是 $(0.40,0.30,0.20,0.10)$。需要为空邻域或无法注释的类型设明确策略。只有可比较的非负向量进入 NMF。
3. **因子提取和分群各做一次。** 论文用 R `NMF::nmf` 将 CAF × 类型比例分解为 CAF × 5 因子得分与 5 因子 × 类型载荷。随后在得分上做 Leiden，报告分辨率为 0.1。五个因子是压缩后的特征数，最终四个空间组是研究观察结果。作者按主导邻域注释为肿瘤或上皮相邻的 s1、富基质的 s2、富髓系的 s3 和富淋巴细胞的 s4。移植时保存基于因子的建图参数、随机种子、得分、载荷和标签，检查分群在不同半径、因子数、切片和面板下的稳定性。发表方法没有给足所有建图和初始化设置，复现时保持待核实。
4. **切片背景用于比较。** 用该切片亚型邻域中类型 $t$ 的比例除以整片类型 $t$ 的比例，再对齐共同类型列，比较跨样本、跨平台的组成。若示例整片髓系比例为 0.10，邻域髓系比例 0.20 对应 2 倍富集。整片分母为 0 时保留缺失并查询注释与面板，不自动加伪计数。论文用组织背景校正后的组成做 Pearson 相似性比较，不能由此假定 NMF 的输入已作同样校正。

[SCST 邻域向量示例](../../examples/studies/caf_neighbor_vectors.py)独立实现按切片分组的半径邻域和背景比较，包含中心排除与零分母规则。输入 CSV 需含 `section_id,cell_id,cell_type,x_um,y_um,is_caf`，每行一细胞，`is_caf` 用 0 和 1。输出每行是一个 CAF × 邻居类型组合及其原数量、局部与切片分母、比例和背景校正比值。

```powershell
python examples/studies/caf_neighbor_vectors.py --cells cells.csv --radius-um 80 --output caf_neighbors.csv
```

此示例的测试使用模拟坐标，仅验证邻域向量计算。NMF、Leiden、跨平台分类和疾病结果需各自的输入与检查。[原研究图 1、3 和 STAR Methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC12074878/)

## 用其他观测检查同一假设

- **Visium spot。** 以 `SpatialRNA` 组装原始 spot 计数和位置，以 `Reference` 组装已标注的 scRNA-seq 细胞参考。通过 `create.RCTD`、`run.RCTD(doublet_mode = "multi")` 估计每个 spot 的类型比例，论文从 `all_weights` 取结果。先查拒绝 spot 和分母，再对 CAF 权重 >0.37 的中心 spot 与其六个相邻 spot 求均值，用前五个 PC 做 Leiden。缺位或被 QC 去除的 spot 应记录，六邻接来自阵列拓扑。权重是混合成分估计。原研究用 iStar 和 `marker_score.py` 推断更细的信号图，与病理和邻域结果相互参照，输出仍是图像与表达模型的预测。[STAR Methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC12074878/) · [spacexr RCTD](https://github.com/dmcable/spacexr) · [iStar 数据流](https://github.com/daviddaiweizhang/istar)
- **距离、免疫状态和分区。** 从每个 CAF 出发，取某目标细胞类型的五个最近邻欧氏距离求均值。对少于五个目标细胞的样本应说明处理方法。肿瘤床按病理或组织注释定义，论文以肿瘤床外 100 µm 划分边缘和远处。这与 80 µm CAF 邻域是两种几何。T 细胞的 GSVA 使用论文的基因集与小面板相交，先记录每个集合的可测覆盖率；直接采用最高分时，统计低置信或并列分类。Xenium 肿瘤细胞按 s1-CAF 邻近程度分组时，应回查 Fig. 5 与 Table S6 的样本、阈值和检验集合。把各切片效应和面板分母分别保存，避免将大量细胞当作独立患者。[图 2、4、5 和 STAR Methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC12074878/)
- **局部通讯。** 在各亚型专属邻域内分析，论文排除了不同亚型邻域的重叠区域。以基因 × 细胞表达与匹配的注释分别经 CellChat 和 CellPhoneDB 推断候选，再对照面板覆盖、细胞数和配体、受体表达的空间位置。CellChat 路线含 `normalizeData`、`createCellChat`、`computeCommunProb` 和 `filterCommunication(min.cells = 10)`，数据库含 CellChatDB.human 和 iTALK。CellPhoneDB 的原文入口为 `statistical_analysis`。新项目在合并两软件输出前，先对齐方向、复合物、基因 ID、数据库版本及样本层级，记录交集与各自支持。一个基因的空间邻近和模型显著性支持后续验证优先级，机制仍需要独立证据。[原研究和 Table S4](https://pmc.ncbi.nlm.nih.gov/articles/PMC12074878/) · [CellChat](https://github.com/jinworks/CellChat) · [CellPhoneDB](https://github.com/ventolab/CellphoneDB)
- **独立平台与临床结局。** CODEX/IMC 的邻域从原作者细胞标签起步，可在同平台核心内构图后合并向量做 NMF。对 COMET 先以蛋白和组织形态查图。跨平台比较对齐共同细胞大类与探针或抗体可测范围。先把同患者的多个 TMA core 按预先写明的规则汇成患者级 CAF 比例。论文报告按中位数分组的 Kaplan–Meier、log-rank 和单变量 Cox；这些是关联或探索性结果。某处还用生存时间参与探索性聚类，新项目应把这种分析与独立预后评估分开。[图 6、7 和 STAR Methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC12074878/)

## 源码、版本和验收

- **论文分析代码按请求提供。** 论文的 Data and code availability 给的是向作者申请的入口，因此没有可核对的论文分析仓库 commit、再分发许可或端到端流水线。本文保留公开依赖的链接与 SCST 自写示例。随请求提供的合并 PDF 中，资源声明在第 17 页，资源表在第 23 页，分析方法在第 25–27 页，后接补充图。公开数据入口包括 LUAD [GSE246011](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE246011)、PDAC [GSE274103](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE274103)、[CODEX CRC](https://data.mendeley.com/datasets/mpjzbtfgfr/1) 和 [IMC NSCLC](https://zenodo.org/records/7961844)。其他平台自论文 Key Resources Table 和 Table S1 按样本追溯。[数据与代码可用性](https://pmc.ncbi.nlm.nih.gov/articles/PMC12074878/)
- **依赖版本存在两处记录。** STAR Methods 报告 Seurat 4.3.x、NMF 0.27、GSVA 1.52、RCTD 2.0.0、CellChat 2.1、CellPhoneDB 1.5。PDF Key Resources Table 分别列 Seurat 3.1.1、NMF 0.26、GSVA 1.40.1、spacexr 2.2.0、CellChat 1.6.1、CellPhoneDB 2.1.7。保留两套表记，申请代码时同时索取环境与数据库清单。iStar 可查 [公开 marker_score.py 快照](https://github.com/daviddaiweizhang/istar/blob/3cb0e5352a86df337f41c5841d0808da0003457b/marker_score.py)，对应公开仓库 GPL-3.0。该提交是本次查阅的独立工具快照，论文实际使用的 iStar 提交待核实。[论文 PDF STAR Methods 与资源表](https://doi.org/10.1016/j.ccell.2025.03.004)
- **验收按分析模块做。** 随机抽几个 CAF 逐个核对距离、邻居数、分母、比例和地图。随后检查 NMF 输入非负、亚型在重复拟合下稳定、跨平台比较用了共同标签，最后按患者汇总并保存切片层结果。[第 17 章空间 QC](../../book/chapters/17-spatial-qc-geometry/index.qmd) · [第 19 章邻域与 niche](../../book/chapters/19-spatial-neighborhood-niche/index.qmd) · [第 20 章单细胞与空间联合](../../book/chapters/20-spatial-reference-deconvolution/index.qmd) · [第 21 章空间统计与通讯](../../book/chapters/21-spatial-statistics-communication/index.qmd)
