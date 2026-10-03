---
title: SCIO 统一代码模块
created: 2026-10-03
type: code-pattern
status: generated
topics: [code-library, tutorial-materials, reusable-code]
source_files: [materials/markdown/code_library/code_units.jsonl]
related: [../materials/markdown/code_library/_index.md]
wiki_role: code
source_count: 5007
last_reviewed: 2026-10-03
claims: []
relations:
  - type: derived_from
    target: ../materials/markdown/code_library/_index.md
---

# SCIO 统一代码模块

本页用于后续编写教程教材时定位代码素材。代码按任务模块聚合，仍需经过公开数据、环境文件和 smoke test 才能升级为可运行示例。

## 优先模块

| Module | Units |
|:---|---:|
| `load-data` | 1829 |
| `qc` | 728 |
| `normalization` | 474 |
| `dimensionality-reduction` | 467 |
| `clustering` | 356 |
| `reference` | 316 |
| `feature-selection` | 294 |
| `annotation` | 215 |
| `visualization` | 117 |
| `spatial` | 100 |
| `differential` | 61 |
| `communication` | 18 |
| `deconvolution` | 13 |
| `workflow` | 11 |
| `trajectory` | 7 |
| `niche` | 1 |

## 框架覆盖

| Framework | Units |
|:---|---:|
| `general` | 2454 |
| `scanpy` | 837 |
| `bioconductor` | 751 |
| `seurat` | 654 |
| `spacexr-rctd` | 225 |
| `workflow` | 53 |
| `trajectory` | 17 |
| `cellchat` | 12 |
| `commot` | 2 |
| `cell2location` | 2 |

## 教材化原则

- 保留源代码路径和来源标题，避免把摘录代码误认为原创示例。
- 先从 `load-data -> qc -> normalization -> dimensionality-reduction -> clustering -> annotation -> spatial/deconvolution` 这条主线组织教程。
- 每个教程示例必须另建 runner、环境说明和小数据 smoke test；当前库只提供候选素材。
