---
title: SCST详细样章教学实例登记
created: 2026-10-03
type: example-case
status: active
topics: [teaching, normalization, feature-selection, pseudobulk, spatial-qc, R, Python]
source_files: [chapter06/normalization.R, chapter06/normalization.py, chapter10/kang_pseudobulk.R, chapter10/kang_pseudobulk.py, chapter17/visium.R, chapter17/visium.py]
related: [scst_teaching_cases.json, chapter06/README.md, chapter10/README.md, chapter17/README.md]
wiki_role: example
source_count: 6
last_reviewed: 2026-12-11
claims: []
relations:
  - type: extends
    target: scst_core_validation_registry.md
---

# SCST详细样章教学实例登记

第6章讲解标准已获用户认可，第10/17章沿用背景→手算→方法→操作→读图→练习顺序。教学实例有自己的case ID与运行记录，不改变既有core ID或来源代码unit_id。

六条路线按下表的 ID 检索。章节、输入约束、脚本和历史运行记录见[检索登记](scst_teaching_cases.json)。

| 教学ID | 章节 / 任务 | 维护脚本 | 输入及实际范围 |
|:---|:---|:---|:---|
| scst-ch06-normalization-r | 第6章 / normalization、feature-selection | [R](chapter06/normalization.R) | 固定 PBMC3k 原始矩阵。Seurat、scran 与 SCTransform。SCTransform 收敛未确认 |
| scst-ch06-normalization-python | 第6章 / normalization、feature-selection | [Python](chapter06/normalization.py) | 同源 PBMC3k。总量缩放、log1p、高变基因与解析 Pearson 残差 |
| scst-ch10-pseudobulk-r | 第10章 / pseudobulk、differential | [R](chapter10/kang_pseudobulk.R) | Kang全部8供体ctrl/stim，CD14+ Monocytes，raw counts求和，DESeq2配对设计 |
| scst-ch10-pseudobulk-python | 第10章 / pseudobulk、differential | [Python](chapter10/kang_pseudobulk.py) | 同源输入独立求和，PyDESeq2，计数/设计与R核对 |
| scst-ch17-visium-r | 第17章 / spatial-qc、image | [R](chapter17/visium.R) | 同源乳腺Visium counts/coordinates/image/scalefactors与基础QC |
| scst-ch17-visium-python | 第17章 / spatial-qc、image | [Python](chapter17/visium.py) | 同源AnnData，基础对象/图像/坐标与R核对 |

[第6章实测记录](chapter06/validation.md)、[第10章实测记录](chapter10/validation.md)和[第17章实测记录](chapter17/validation.md)列出执行范围、参数和警告。下载文件与维护脚本的对应关系见各案例目录的 `publication_manifest.json`。

Kang计数矩阵与配对设计相同，3765个拟合gene相同，效应高度一致；FDR名单不同保留实际数值。Visium计数/坐标/图像/scale/QC契约一致，没有自动删除spot。示意分割、FOV、评分阈值和其他来源对象没有作为真实平台运行结果。

检索方案可选这些入口作适配参照，仍要检查当前研究设计、对象和依赖。Skill输出默认“方案尚未执行”，已有小数据验证不能替当前研究项目执行分析。
