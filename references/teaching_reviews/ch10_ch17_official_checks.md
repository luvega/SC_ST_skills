---
title: 第10与17章官方接口与来源分歧核对
created: 2026-10-03
type: maintenance
status: complete
topics: [pseudobulk, spatial-qc, version-check]
source_files: []
related: [ch10_ch17_preflight.md]
wiki_role: maintenance
source_count: 0
last_reviewed: 2026-10-03
claims: []
relations: []
---

# 第10与17章官方接口与来源分歧核对

本记录是编者的核对结果，原书、官方说明和本地运行各保留自己的身份。它不替代原始来源。

## 第10章：统计输入与实现

DESeq2 1.52.0官方vignette要求计数输入与设计相符，覆盖原始整数计数、size factors、负二项拟合、contrast、NA和效应收缩。实际脚本固定`~ replicate + label`及stim/ctrl方向。

来源：[DESeq2官方vignette](https://bioconductor.org/packages/release/bioc/vignettes/DESeq2/inst/doc/DESeq2.html)，2026-10-03核对；实测包版本1.52.0。

PyDESeq2示例的DeseqDataSet/DeseqStats接口与本机0.5.4一致。输入为sample×gene整数计数及对齐metadata，模型式显式包含replicate，结果方向显式指定。

来源：[PyDESeq2官方示例](https://pydeseq2.readthedocs.io/en/stable/auto_examples/plot_minimal_pydeseq2_pipeline.html)，2026-10-03核对；实测包版本0.5.4。

Kang本地来源描述IFNβ刺激6小时并保留8个供体配对；同一来源某处写成8个control和8个disease patients，代码又因PCA无明显关联去掉replicate。正文按实验设计与实际metadata解释8供体ctrl/stim，不以PCA代替配对设计。

OSCA在删除低细胞数pseudobulk后仍引用过滤前current$tomato作为filterByExpr分组，可能与保留列错位。正文改用y$samples建立完整设计；该来源适配片段尚未运行。

多重校正处理同时检验造成的错误发现控制；样本量影响功效，不能把“样本量少”当作需要校正的原因。课程原转录中的提問情境进入解释，原因表述未沿用。

## 第17章：坐标与观测单位

Space Ranger 2.1空间输出说明区分array_row/col、pxl_row/col_in_fullres及lowres/hires scalefactors。本例保存fullres x=column、y=row，绘图副本乘对应lowres比例。

来源：[Space Ranger 2.1空间输出](https://www.10xgenomics.com/support/cn/software/space-ranger/2.1/analysis/outputs/spatial-outputs)，2026-10-03核对；说明字段，不推断数据实际运行Space Ranger版本。

GEO GSM7782699为乳腺Visium CytAssist Spatial Gene Expression，记录FFPE切片与probe-reference processing。正文按探针式输入解释计数及MT-related比例，没有套用PBMC阈值。

来源：[GSM7782699官方记录](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM7782699)，2026-10-03核对；来源实验不是本次重新进行的实验。

HD/segmented outputs有自己版本、bin、segmentation及坐标文件。正文区分这些单位；本次没有运行HD或registration。

来源：[Space Ranger segmented outputs](https://www.10xgenomics.com/support/software/space-ranger/latest/analysis/segmented-outputs)，2026-10-03核对；延伸入口。

## 第17章：综合QC评分的版本差异

OSTA 1.3.1成像QC采用computeQCScore/computeQCScoreFlags，字段QC_score与low_qcscore，来源中高分为较好质量。

发布版手册中computeQCScoreFlags默认useQSQuantiles=FALSE，此时qsThreshold=0.5为绝对值；TRUE才使用分位数。来源代码注释称percentile，正文明确修正该歧义。

来源：[SpaceTrooper发布版手册](https://bioc-release.r-universe.dev/SpaceTrooper/doc/manual.html)，2026-10-03核对；没有在本地拟合该评分。

上游devel README改用computeQScore/QScore，说明高于阈值的flag入口；旧API仍为deprecated兼容函数，保留历史输出名称。正文要求核对安装版本和方向，不只替换列名，不保证两套评分数值等价。

来源：[SpaceTrooper上游README](https://github.com/drighelli/SpaceTrooper)，2026-10-03核对；开发版状态可能继续变化。

面积与距离分别需要平方与一次pixel-size转换；控制比例分母按计算函数与panel核对。正文自编数值示意只用于理解量纲和阈值，没有声明成像分割得到验证。

## 图像、课程与公开资产

现有core-visium-spatial-qc资产保留独立provenance，原始图像SHA256与当前基础输入一致。来源目录LICENSE.txt声明10x数据CC BY与归属要求，公开书中复用该已选小型overlay并标明10x/Janesick/OSTA.data。

完整图像镜像、对象、原始分子与转录保持本地。新增11张图由本项目代码产生，手算图明确标示构造数据；真实图记录输入hash、环境和参数。

SP00第5课公开页面提供可视化课次定位，没有把课程入口页当作分割或FOV方法的原始证据。原书译文、精修转录和摘要关联同源身份，不声称完成全篇译文质量审查。

## 第17章补充核查：Visium HD 细胞矩阵

- [10x 开发数据页](https://www.10xgenomics.com/support/software/space-ranger/4.0/resources/visium-hd-example-data)列出 Space Ranger 4.0.1 小鼠脑归档、MD5 和 CC BY 4.0。图像和 FASTQ 已缩减，适合输出格式与代码测试。教材图注明裁剪和标注。
- [Space Ranger 4.0 空间输出](https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/spatial-outputs)把 fullres 的行、列分别定义为 y、x。图块例用原像素中心和 Pillow 裁图边缘间的半像素换算。同一数据的官方多边形与位置表同框复核。
- [Space Ranger 4.0 分割输出](https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/segmented-outputs)定义 2 µm 方格连接、`in_cell`、`in_nucleus` 及 cell ID。实际归档表头小写，ID 带 `-1`。使用 raw 2 µm 汇总到官方过滤细胞可逐项一致，提前使用 filtered 2 µm 会丢计数。
- [Space Ranger 图像处理说明](https://www.10xgenomics.com/support/software/space-ranger/4.0/algorithms-overview/image-processing#cell-segmentation)记载定制 StarDist 模型和最近核扩张。教材另用公开预训练模型和 2 µm 扩张演示，比较共同 bin 的归属和 UMI。没有细胞真值，不能用重叠作为准确率。

## 第17章补充核查：多图块和扩张边缘

- 源数据同为 4.0.1 小鼠脑开发归档。三个核心框按 H&E 位置选择，互不重叠。两个内部图块和一个可见组织边缘图块均沿用同一次 Space Ranger 的位置和组织标记。
- 对同一套带缓冲区掩膜先裁再扩、先扩再裁，可以检验核心区以外的核给归属带来的影响。独立核心掩膜和缓冲区掩膜各自进行百分位归一化，两者差异同时含模型输入上下文改变。
- 每个半径比较同一组组织内 2 µm bin，并以官方 `in_nucleus` 和 `in_cell` 作同区域参照。检查逐基因的已分配、未分配和原始输入，重叠比例的分母采用并集。

## 第17章补充核查：全供图拼接与跨块细胞归属

- [10x 开发样本](https://www.10xgenomics.com/support/software/space-ranger/4.0/resources/visium-hd-example-data)仅保留低分辨率组织一角，FASTQ 也经下采样。整张供图与未裁剪的原始切片不同。以实际图幅和 fullres 像素中心检查覆盖。
- [Space Ranger 空间输出](https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/spatial-outputs)连接组织标记和 bin 中心。核心所有权和重叠掩膜的标签匹配属于本项目实现，前者决定像素只写一次，后者决定跨块是否共享全图标签。
- [Space Ranger 分割输出](https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/segmented-outputs)提供 2 µm 映射和原始、过滤细胞矩阵。同范围归属用相同组织内 bin，图像外的 bin 单列。官方矩阵重建用其原始 barcode 与导出列定义，逐基因核对整数计数。空间一致性为参照，分割准确率需要独立标注。
