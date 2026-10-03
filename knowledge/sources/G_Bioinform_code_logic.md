---
title: G Bioinform 代码逻辑来源层
created: 2026-06-22
type: source-summary
status: generated
topics: [bioinform-code, single-cell, spatial-transcriptomics, provenance]
source_files: [references/bioinform_code_logic_source_manifest.csv]
related: [../methods/bioinform_code_logic_method_map.md, ../../patterns/bioinform_code_logic_patterns.md]
wiki_role: source-summary
source_count: 687
last_reviewed: 2026-06-22
claims: []
relations:
  - type: derived_from
    target: G:/Bioinform
---

# G Bioinform 代码逻辑来源层

`G:\Bioinform` 是外部 provenance root。本次只读取 R/Python/notebook 源码并生成 hash、分类、模块和路径索引，不复制原始源码全文，也不改写外部目录。

## 边界

- 原始源码保留在 `G:/Bioinform`，本仓库只保存 manifest、方法图谱和模式种子。
- 第三方包源码、checkpoint、旧版本、显式 examples/tutorial 和具体应用案例默认不提升为 pattern。
- 没有 runner 或 smoke test 的条目保持 `generated` 或 `needs_review`，不能声称本地验证可运行。

## 当前抽取概览

| Role | Count |
|:---|---:|
| `application_case` | 61 |
| `checkpoint_or_cache` | 58 |
| `explicit_example_or_tutorial` | 33 |
| `method_training_project` | 370 |
| `old_or_archive` | 30 |
| `third_party_package` | 135 |
