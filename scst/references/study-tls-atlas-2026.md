---
title: Science 2026｜三级淋巴结构的成熟分期与空间位置
created: 2026-12-12
type: method-note
status: active
topics: [TLS, spatial-transcriptomics, histology, maturation, composition]
source_files:
  - https://doi.org/10.1126/science.adz2742
  - https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/tree/8f376e89eb378e000fd410e691993392e81474c8
related: [workflow-routing.md]
wiki_role: method
source_count: 2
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

## 代码与验证范围

作者仓库固定在提交 `8f376e89eb378e000fd410e691993392e81474c8`，仓库标明 AGPL-3.0。图 1 依赖外部 iSTAR 脚本并保留实验室路径，图 4 的部分大型对象分卷保存。按目标模块核对所需文件。[固定提交](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/tree/8f376e89eb378e000fd410e691993392e81474c8) · [仓库许可](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/LICENSE.txt)

本地执行了作者 `Fig5.R` 第 189–193 行的 CRC 计数与行归一化，独立计数核对了全部 12 个分期与位置组合。三个分期分别有 17、22、5 个 TLS。SCST 的 R 示例另在三张表的 33 张切片、145 个已标注 TLS 上运行。整篇研究保留 `source-reviewed-not-run` 状态。H&E 检测、成熟分期预测、空间梯度和预后分析尚待单独运行。[作者计算段](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig5.R#L189-L193) · [SCST 实测记录](../../examples/studies/tls-maturation-validation.json)
