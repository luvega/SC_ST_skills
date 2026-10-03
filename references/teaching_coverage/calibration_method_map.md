---
title: 详细样章与方法卡、代码和验证的关系
created: 2026-10-03
type: method-note
status: active
topics: [pseudobulk, spatial-qc, teaching, code-retrieval]
source_files: [../scst_chapters.json, ../../examples/scst_teaching_case_registry.md]
related: [ch06.md, ch10.md, ch17.md, book_section_plan.md]
wiki_role: method
source_count: 2
last_reviewed: 2026-10-03
claims: []
relations:
  - type: extends
    target: ../../materials/markdown/code_library/_index.md
---

# 详细样章与方法卡、代码和验证的关系

现有来源代码unit_id、章ID和JSONL检索接口保持稳定。本表增加教学入口；当前查询返回的来源候选仍使用各自原验证状态，不能因为关联了已运行章节而被批量标为通过。

| 研究任务 | 详细正文与台账 | 教学代码 / 实测 | 适配前置及限制 |
|:---|:---|:---|:---|
| normalization / feature-selection / scran / sctransform | [第6章](../../book/chapters/06-normalization-feature-selection/正文.md)、[台账](ch06.md) | [PBMC两语言](../../examples/chapter06/README.md)、[记录](../../examples/chapter06/validation.md) | 原始counts与QC对象；SCT有拟合警告，收敛未确认 |
| pseudobulk / differential / differential-expression | [第10章](../../book/chapters/10-pseudobulk-differential-expression/正文.md)、[台账](ch10.md) | [Kang两语言](../../examples/chapter10/README.md)、[记录](../../examples/chapter10/validation.md) | 供体×条件×type，原始counts，8配对设计；其他设计另适配 |
| spatial-qc / image / spatial-visualization | [第17章](../../book/chapters/17-spatial-qc-geometry/正文.md)、[台账](ch17.md) | [Visium两语言](../../examples/chapter17/README.md)、[记录](../../examples/chapter17/validation.md) | 同源matrix/positions/image/scale；原点、单位、barcode一致 |
| segmentation / imaging QC / FOV score | [第17章来源专题](../../book/chapters/17-spatial-qc-geometry/正文.md#sec-ch17-segmentation)、[来源版本核对](../teaching_reviews/ch10_ch17_official_checks.md) | 来源片段与构造示意，未运行 | 分子、边界、controls、FOV与版本；不继承Visium通过 |

本地生成的方法卡可追加到这些持久链接；重新提取生成卡后恢复教学链接，来源候选和其状态不改写。案例ID见[登记](../../examples/scst_teaching_case_registry.md)，全书待改写知识点见[逐节方案](book_section_plan.md)。
