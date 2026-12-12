---
title: Science 2026｜三级淋巴结构的成熟分期与空间位置
created: 2026-12-12
type: method-note
status: active
topics: [TLS, spatial-transcriptomics, histology, maturation, composition]
source_files:
  - https://doi.org/10.1126/science.adz2742
  - https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/tree/8f376e89eb378e000fd410e691993392e81474c8
  - https://doi.org/10.1038/s43856-023-00421-7
  - https://doi.org/10.5281/zenodo.10614942
  - https://doi.org/10.5281/zenodo.10614928
  - https://portal.gdc.cancer.gov/files/f8127af7-a598-48bf-94f7-f7d395ba0b52
  - ../../examples/studies/tls-he-validation.json
related: [workflow-routing.md]
wiki_role: method
source_count: 7
last_reviewed: 2026-12-12
claims: []
relations:
  - type: derived_from
    target: https://doi.org/10.1126/science.adz2742
---

# 一张切片上的 TLS 位于哪里，成熟到什么阶段？

三级淋巴结构（tertiary lymphoid structure，TLS）是组织内局部聚集、呈一定组织结构的免疫细胞群。一次观察对应一个结构，其中可以有许多细胞和表达测点。Cho 等将 12 种癌症的空间转录组与组织图像联系起来，先定位 TLS，再研究各个结构的组织位置和成熟分期。作者还用 H&E 全切片图像扩展到缺少空间表达数据的队列。[论文](https://doi.org/10.1126/science.adz2742) · [研究摘要](https://pubmed.ncbi.nlm.nih.gov/42207882/)

## 已有 TLS 注释表，从一个分母入手

作者给出结直肠癌（CRC）、肝细胞癌（LIHC）和膀胱癌（BLCA）的逐结构表。一行是一个 TLS。`ST_ID` 指切片，`sample_key` 连接样本，`TLS_ID` 标识结构，`Cluster` 保存分期，`Location` 是各队列给出的组织区。E、P、S 分别对应早期、初级滤泡样和次级滤泡样结构，原始标签为 `Immature`、`Primary Mature` 和 `Secondary Mature`。先检查每张切片是否指向唯一的样本、同一 TLS 在切片内是否只有一行。[作者数据目录](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/tree/8f376e89eb378e000fd410e691993392e81474c8/data) · [图 2 的标签映射](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig2.R#L18-L37)

CRC 表的癌组织区（`Carcinoma`）有 9 个已标注 TLS，其中 5 个属于 S 期，4 个属于 P 期。若问“癌组织内有多少比例属于 S 期”，答案是 5/9。图 5C 问的是“全部 S 期 TLS 中有多少位于癌组织”。这张表的 5 个 S 期都在癌组织，所以答案是 5/5。同一张表能回答这两个问题，取决于先按组织位置分组，还是先按成熟分期分组。[CRC 输入](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/data/ST_CRC_maturation_location.csv) · [图 5C 的计算](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig5.R#L189-L193)

要保留切片差异，可用 SCST 的 R 示例处理上述任一作者表。下面从可写的研究项目目录运行，输入文件保留原名。

```sh
Rscript /path/to/SC_ST_skills/examples/studies/tls_maturation_by_section.R ST_CRC_maturation_location.csv crc_summary.csv
```

输出分为切片汇总和切片内各组织区汇总。选定一个层级再加总，每个结构便只计数一次。缺少位置或落在组织外的记录保留供审阅，做组织内比较时按位置状态筛选。估计切片阴性率还需要所有受评切片的清单，仅从逐 TLS 表的缺行无法区分阴性、漏检与未测。未经患者对照表确认的 `sample_key` 仅用于样本关联。[SCST R 示例](../../examples/studies/tls_maturation_by_section.R) · [三份输入与实测记录](../../examples/studies/tls-maturation-validation.json)

## 按实际输入选择作者代码

| 输入 | 作者的分析 | 新项目怎样检查 |
|---|---|---|
| 空间表达、坐标、组织图像和掩膜 | 图 1 调用 iSTAR 推断局部表达，从淋巴组织标志得分得到候选区域，再聚类、分割并连接 TLS 编号。 | 确认像素尺度和配准，在原图上审核区域边界。报告原始测点和推断表达各自的分辨率。[图 1 入口](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig1.sh) |
| TLS 标志表达及分布 | 图 2 读取已有分期。注释中的分析用 CR2、FCER2 识别滤泡组织化，再用 BCL6、MKI67 辅助区分成熟组。图 3 汇总相关表达。 | 核对平台面板、低表达区域和不确定标签；聚类编号取决于本次数据和拟合。[图 2](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig2.R) · [图 3](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig3.R) |
| 含距离信息的肿瘤区域 | 图 4 将相对空间距离传入 Monocle 的 `Pseudotime` 字段，检验基因或通路与距离的关系并绘制平滑趋势。横轴表示切片上的空间顺序。 | 保留距离的定义、参考位置和单位，分别检查各切片与患者的方向。一次组织切面只能提供空间关联证据。[图 4](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig4.R#L16-L72) |
| 只有 H&E 全切片 | 图 6 用 HookNet-TLS 定位候选，再对图块分类。仓库提供两步 YOLO 入口、权重和示例图。 | 核对图像尺度、掩膜、两步类别衔接及病理复核。shell 文件里有示意变量和 Python 风格路径表达式，先按运行环境逐项配置。[图 6 流程](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig6.sh) · [第一步](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/yolo_step1.py) · [第二步](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/yolo_step2.py) |
| 患者结局与随访 | 图 5、6 将 TLS 的分布或成熟构成与队列资料连接，按样本或患者汇总后比较结局。 | 记录患者、取材面积、多张切片的汇总规则和 TLS 阴性病例。生存及应答关联须结合终点、治疗和独立队列解释。[图 5](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig5.R) · [图 6](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig6.R) |

<a id="he-tls"></a>

## H&E 上的 TLS 在哪里，分期用哪一步？

[第 24 章手算和读图](../../book/chapters/24-spatial-joint-case/index.qmd#sec-ch24-tls-he) · [下载与复跑](../../examples/studies/tls-he-guide.md) · [本地固定输入记录](../../examples/studies/tls-he-validation.json)

1. **整片先找候选。** 需要 WSI、组织掩膜、每像素微米数和切片 ID。按患者分开评估，记录扫描面积，复核组织边缘、重复候选及未检出切片。单个已裁图块可跳到第 3 步。
2. **从轮廓取回原图。** [检测脚本](../../examples/studies/tls_he_detect.py)只支持一个固定的 [TCGA 肺鳞癌视窗](https://portal.gdc.cancer.gov/files/f8127af7-a598-48bf-94f7-f7d395ba0b52)。按[公开配置](https://github.com/DIAGNijmegen/pathology-hooknet-tls/blob/573680a5b962b1acae88cdeb6f8b1c9597570539/hooknettls/configs/config.yml)输入两个同中心的 1244 × 1244 视野。在中心 1024 × 1024、每像素 0.504 µm 的网格上取外轮廓。乘 2 再加第 0 层窗口原点，把边界映回彩色原图。论文的 512 × 512 整片扫描和步长 256 另需验证。Mart van Rijthoven 的[权重](https://doi.org/10.5281/zenodo.10614942)和[标注](https://doi.org/10.5281/zenodo.10614928)采用 CC BY-NC 4.0。
3. **每张图只含一个候选。** [分期脚本](../../examples/studies/tls_he_classify.py)先核对两套权重。第一步有四个输出。`Immature` 归 E，`Mature` 才采用第二步，`Primary` 归 P，`Secondary` 归 S。第一步若由额外两类获胜，或需要采用的最高分并列，保留 `review`。这是 SCST 遇到未说明情形时的处理约定。记录原图 ID、裁剪版本、两步分数、`step2_used`、预测和独立病理复核。
4. **核对同一结构的不同裁图。** 自动和参考轮廓 IoU 为 0.6438，两个裁图都判 P。两次预测共用一个 TLS 标识，只能计一次。没有病理分期真值。正式评估还需盲选区域，分别统计检测漏报、误报、分期错误与未决比例，再按切片、患者汇总。

[轮廓叠图](../../book/assets/figures/ch24/tls-he-detection.png) · [模型逐类分数](../../book/assets/figures/ch24/tls-he-stages.png)

| 作者图块 | 第一步 | 第二步最高分 | 采用分期 |
|---|---|---|---|
| TLS1 | Mature | Secondary 0.9995 | S |
| TLS2 | Mature | Primary 0.8192 | P |
| TLS3 | Immature | Primary 0.9999，仅 `--audit-all` 对照 | E |

## 代码与验证范围

作者仓库固定在提交 `8f376e89eb378e000fd410e691993392e81474c8`，仓库标明 AGPL-3.0。图 1 依赖外部 iSTAR 脚本并保留实验室路径，图 4 的部分大型对象分卷保存。按目标模块核对所需文件。[固定提交](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/tree/8f376e89eb378e000fd410e691993392e81474c8) · [仓库许可](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/LICENSE.txt)

本地执行了作者 `Fig5.R` 第 189–193 行的 CRC 计数与行归一化，独立计数核对了全部 12 个分期与位置组合。三个分期分别有 17、22、5 个 TLS。SCST 的 R 示例另在三张表的 33 张切片、145 个已标注 TLS 上运行。[作者计算段](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig5.R#L189-L193) · [R 实测记录](../../examples/studies/tls-maturation-validation.json)

两份作者 Python 脚本均已在三张作者图及同一处的两种裁图上运行。十组输出与 SCST 的类别顺序和两位小数逐项一致。`Fig6.sh` 只审阅入口，整篇研究仍记为 `source-reviewed-not-run`。整片盲检、空间梯度、外部准确率和预后分析没有在这里运行。
