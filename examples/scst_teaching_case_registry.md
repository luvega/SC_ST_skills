---
title: SCST详细样章教学实例登记
created: 2026-10-03
type: example-case
status: active
topics: [teaching, pseudobulk, spatial-qc, R, Python]
source_files: [chapter10/kang_pseudobulk.R, chapter10/kang_pseudobulk.py, chapter17/visium.R, chapter17/visium.py]
related: [chapter06/README.md, chapter10/README.md, chapter17/README.md]
wiki_role: example
source_count: 4
last_reviewed: 2026-10-03
claims: []
relations:
  - type: extends
    target: scst_core_validation_registry.md
---

# SCST详细样章教学实例登记

第6章讲解标准已获用户认可，第10/17章沿用背景→手算→方法→操作→读图→练习顺序。教学实例有自己的case ID与运行记录，不改变既有core ID或来源代码unit_id。

| 教学ID | 章节 / 任务 | 维护脚本 | 输入及实际范围 |
|:---|:---|:---|:---|
| scst-ch10-pseudobulk-r | 第10章 / pseudobulk、differential | [R](chapter10/kang_pseudobulk.R) | Kang全部8供体ctrl/stim，CD14+ Monocytes，raw counts求和，DESeq2配对设计 |
| scst-ch10-pseudobulk-python | 第10章 / pseudobulk、differential | [Python](chapter10/kang_pseudobulk.py) | 同源输入独立求和，PyDESeq2，计数/设计与R核对 |
| scst-ch17-visium-r | 第17章 / spatial-qc、image | [R](chapter17/visium.R) | 同源乳腺Visium counts/coordinates/image/scalefactors与基础QC |
| scst-ch17-visium-python | 第17章 / spatial-qc、image | [Python](chapter17/visium.py) | 同源AnnData，基础对象/图像/坐标与R核对 |

[第10章说明](chapter10/README.md)与[实测记录](chapter10/validation.md)、[第17章说明](chapter17/README.md)与[实测记录](chapter17/validation.md)记录版本、输入hash、实际命令、参数、脚本/helper/输出hash、警告与限制。下载维护源由publication_manifest连接。两语言各自完整路线与页面分步主路线均已运行；来源专题没有继承通过状态。

Kang计数矩阵与配对设计相同，3765个拟合gene相同，效应高度一致；FDR名单不同保留实际数值。Visium计数/坐标/图像/scale/QC契约一致，没有自动删除spot。示意分割、FOV、评分阈值和其他来源对象没有作为真实平台运行结果。

检索方案可选这些入口作适配参照，仍要检查当前研究设计、对象和依赖。Skill输出默认“方案尚未执行”，已有小数据验证不能替当前研究项目执行分析。
