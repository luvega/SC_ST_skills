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
  - ../../examples/studies/tls-he-whole-validation.json
  - https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/data/TLS_classification_TCGA.rds
  - https://github.com/DIAGNijmegen/pathology-hooknet-tls/blob/573680a5b962b1acae88cdeb6f8b1c9597570539/paper/datasources.zip
related: [workflow-routing.md]
wiki_role: method
source_count: 10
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

## H&E 单窗检测和单结构分期怎样衔接？

[第 24 章手算和读图](../../book/chapters/24-spatial-joint-case/index.qmd#sec-ch24-tls-he) · [下载与复跑](../../examples/studies/tls-he-guide.md) · [本地固定输入记录](../../examples/studies/tls-he-validation.json)

1. **确认输入。** `tls-he` 的检测窗口由参考标注引导。已经裁好单个结构的图块可跳到第 3 步。从整张切片开始时，改用[整片扫描](#he-tls-whole)。
2. **从轮廓取回原图。** [检测脚本](../../examples/studies/tls_he_detect.py)只支持一个固定的 [TCGA 肺鳞癌视窗](https://portal.gdc.cancer.gov/files/f8127af7-a598-48bf-94f7-f7d395ba0b52)。按[公开配置](https://github.com/DIAGNijmegen/pathology-hooknet-tls/blob/573680a5b962b1acae88cdeb6f8b1c9597570539/hooknettls/configs/config.yml)输入两个同中心的 1244 × 1244 视野。在中心 1024 × 1024、每像素 0.504 µm 的网格上取外轮廓。乘 2 再加第 0 层窗口原点，把边界映回彩色原图。论文的 512 × 512 整片扫描和步长 256 另需验证。Mart van Rijthoven 的[权重](https://doi.org/10.5281/zenodo.10614942)和[标注](https://doi.org/10.5281/zenodo.10614928)采用 CC BY-NC 4.0。
3. **每张图只含一个候选。** [分期脚本](../../examples/studies/tls_he_classify.py)先核对两套权重。第一步有四个输出。`Immature` 归 E，`Mature` 才采用第二步，`Primary` 归 P，`Secondary` 归 S。第一步若由额外两类获胜，或需要采用的最高分并列，保留 `review`。这是 SCST 遇到未说明情形时的处理约定。记录原图 ID、裁剪版本、两步分数、`step2_used`、预测和独立病理复核。
4. **核对同一结构的不同裁图。** 自动和参考轮廓 IoU 为 0.6438，两个裁图都判 P。两次预测共用一个 TLS 标识，只能计一次。没有病理分期真值。正式评估还需盲选区域，分别统计检测漏报、误报、分期错误与未决比例，再按切片、患者汇总。

[轮廓叠图](../../book/assets/figures/ch24/tls-he-detection.png) · [模型逐类分数](../../book/assets/figures/ch24/tls-he-stages.png)

| 作者图块 | 第一步 | 第二步最高分 | 采用分期 |
|---|---|---|---|
| TLS1 | Mature | Secondary 0.9995 | S |
| TLS2 | Mature | Primary 0.8192 | P |
| TLS3 | Immature | Primary 0.9999，仅 `--audit-all` 对照 | E |

<a id="he-tls-whole"></a>

## 同一张 H&E 整片能找到哪些 TLS 候选？

`--task tls-he-whole` 返回 [SCST 整片案例](../../examples/studies/tls-he-whole.md)。它和单窗口示例共用肺鳞癌切片 `TCGA-56-8628-01Z-00-DX1`。窗口位置只由图像决定。下列步骤将扫描、分期与参考轮廓比对分开。

1. [`tls_he_scan.py`](../../examples/studies/tls_he_scan.py) 从缩略图饱和度生成组织掩膜。在每像素 0.504 µm 的网格上，210 个窗口中有 115 个与掩膜相交。HookNet-TLS 为每个入选窗口保存 1024 × 1024 个像素的分类概率，常规步长为 768 像素，末窗贴齐边界。
2. [`tls_he_whole.py merge`](../../examples/studies/tls_he_whole.py) 先检查掩膜内每个像素是否有预测。重叠处对每一类概率取均值，再从整片网格提取外轮廓。跨块去重后，按全局候选编号映回第 0 层裁图。核查 `detections.json` 中各窗口的局部轮廓与全局候选共享的像素。
3. [`tls_he_classify.py`](../../examples/studies/tls_he_classify.py) 对每张候选裁图执行上面的两步分类。按 `TLS_ID` 汇总，一处候选只计一次。候选密度以掩膜面积为分母，成熟比例以分期已决的候选数为分母，单列 `review`。
4. 固定预测后，`tls_he_whole.py report` 才读取参考 XML。按 IoU 从高到低做一对一匹配，阈值为 0.50。未匹配的预测和参考轮廓都需回看原图。参考轮廓只能核对位置和边界。

**哪些区域接受了扫描？** 组织掩膜内 38,897,680 个网格像素都有预测，其中 21,672,704 个被多个窗口覆盖。这项检查只覆盖掩膜内区域。掩膜是否漏掉浅染组织，还需对照原图。

**三个窗口合计几个候选？** 第 86、101、102 窗分别有一个达标的局部轮廓，三者都与全局候选 `TLS_001` 重叠。组织掩膜面积为 9.880633 mm²，候选密度为 1 ÷ 9.880633，即每 mm² 约 0.1012 个。模型先判为 `Mature`（0.982305），再判为 `Primary`（0.959529），预测为 `P-TLS`。全片 E、P、S、`review` 的计数分别为 0、1、0、0。成熟比例的分母只有一个已判定候选。[整片实测记录](../../examples/studies/tls-he-whole-validation.json)

**怎样核对位置与分期？** 分别查[逐结构表](../../examples/studies/tls-he-whole-structures.csv)和[切片汇总表](../../examples/studies/tls-he-whole-slide.csv)。

- 检测。全局候选覆盖了 XML 中唯一的 TLS 参考轮廓，预测范围更大。交集为 176,871 像素，并集为 289,529 像素，IoU 为 0.610892。相对这份标注，匹配 1 个，未匹配预测（FP）和未匹配参考（FN）均为 0。[HookNet-TLS 测试表](https://github.com/DIAGNijmegen/pathology-hooknet-tls/blob/573680a5b962b1acae88cdeb6f8b1c9597570539/paper/datasources.zip)中 IT1 在同一张切片的 TP、FP、FN 也是 1、0、0。
- 分期。[Cho 等的切片汇总表](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/data/TLS_classification_TCGA.rds)中相同 `Slide_ID` 的 `Immature`、`Primary`、`Secondary` 计数分别为 0、1、0，与本次切片汇总一致。该片是否参与过分类模型训练尚不清楚。缺少独立病理分期真值，`review_status` 保留 `unreviewed`。外部评估需另选病例。

## 代码与验证范围

作者仓库固定在提交 `8f376e89eb378e000fd410e691993392e81474c8`，仓库标明 AGPL-3.0。图 1 依赖外部 iSTAR 脚本并保留实验室路径，图 4 的部分大型对象分卷保存。按目标模块核对所需文件。[固定提交](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/tree/8f376e89eb378e000fd410e691993392e81474c8) · [仓库许可](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/LICENSE.txt)

本地执行了作者 `Fig5.R` 第 189–193 行的 CRC 计数与行归一化，独立计数核对了全部 12 个分期与位置组合。三个分期分别有 17、22、5 个 TLS。SCST 的 R 示例另在三张表的 33 张切片、145 个已标注 TLS 上运行。[作者计算段](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/code/Fig5.R#L189-L193) · [R 实测记录](../../examples/studies/tls-maturation-validation.json)

两份作者 Python 分类脚本各处理了六份图像。前三份是作者示例，另三份来自同一处结构，分别按单窗口自动轮廓、参考轮廓和整片预测轮廓裁剪。三份裁图只计一个结构。前五份图像的十组输出与 SCST 的类别顺序和两位小数逐项一致。作者脚本对整片候选输出 `Mature` 0.98、`Primary` 0.96，与 SCST 输出保留两位小数后相同。

整片扫描使用 SCST 脚本，实测范围限于上述固定切片。`Fig6.sh` 仅审阅入口，整篇研究仍记为 `source-reviewed-not-run`。空间梯度、外部准确率和预后分析没有在这里运行。
