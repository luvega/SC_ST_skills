---
title: SCIO unified code library
created: 2026-10-03
type: code-pattern
status: generated
topics: [code-library, single-cell, spatial-transcriptomics]
source_files:
  - materials/markdown/bioconductor_books/code_snippets.jsonl
  - materials/markdown/training_2025/code_manifest.jsonl
  - materials/markdown/training_2025/mineru/
  - materials/markdown/workbuddy_sc00_2026/source_manifest.jsonl
  - materials/markdown/bioinform_code_logic/code_manifest.jsonl
  - examples/core/
related: []
wiki_role: code
source_count: 5007
last_reviewed: 2026-10-03
claims: []
relations: []
---

# SCIO unified code library

本目录将当前入库素材中的 R/Python/Shell 代码集中为可检索代码素材库。来源摘录保留未实测状态；精选适配脚本只依据自身固定输入、脚本 hash 与验证 manifest 晋级。

## Entry Files

- `code_units.jsonl`: 全部代码单元元数据。
- `code_mentions.jsonl`: MinerU 与 WorkBuddy 文字/口播中提到的函数、包、工具和流程名，不能直接运行。
- `duplicate_groups.jsonl`: 同代码的英文/译文/重复来源关联；旧 unit_id 保持稳定。
- `registered_sources_unavailable.jsonl`: 已登记外部代码无法访问时的缺口。
- `methods/`: 多任务方法卡，连接章节、候选与验证边界。
- `snippets/`: 独立代码文件，按来源分组。
- `modules/`: 按分析任务生成的教材模块入口。

## Source Counts

| Source family | Code units |
|:---|---:|
| `bioconductor` | 986 |
| `bioinform-registered` | 514 |
| `course-workbuddy` | 36 |
| `osca-workbuddy` | 1182 |
| `osta-workbuddy` | 698 |
| `scbest-workbuddy` | 1522 |
| `scst-core-adaptation` | 6 |
| `training_2025_mineru` | 5 |
| `training_2025_source` | 58 |

## Module Counts

| Module | Units | Module page |
|:---|---:|:---|
| `load-data` | 1829 | [modules/load-data.md](modules/load-data.md) |
| `qc` | 728 | [modules/qc.md](modules/qc.md) |
| `normalization` | 474 | [modules/normalization.md](modules/normalization.md) |
| `dimensionality-reduction` | 467 | [modules/dimensionality-reduction.md](modules/dimensionality-reduction.md) |
| `clustering` | 356 | [modules/clustering.md](modules/clustering.md) |
| `reference` | 316 | [modules/reference.md](modules/reference.md) |
| `feature-selection` | 294 | [modules/feature-selection.md](modules/feature-selection.md) |
| `annotation` | 215 | [modules/annotation.md](modules/annotation.md) |
| `visualization` | 117 | [modules/visualization.md](modules/visualization.md) |
| `spatial` | 100 | [modules/spatial.md](modules/spatial.md) |
| `differential` | 61 | [modules/differential.md](modules/differential.md) |
| `communication` | 18 | [modules/communication.md](modules/communication.md) |
| `deconvolution` | 13 | [modules/deconvolution.md](modules/deconvolution.md) |
| `workflow` | 11 | [modules/workflow.md](modules/workflow.md) |
| `trajectory` | 7 | [modules/trajectory.md](modules/trajectory.md) |
| `niche` | 1 | [modules/niche.md](modules/niche.md) |

## Mention Layer

- Code/tool mentions from MinerU Markdown: 25112

## 公开文件与本地来源

[公开元数据索引](public_code_units.jsonl) 保留全部代码 ID、来源版本与任务事实，不包含第三方代码预览和正文上下文。完整 `code_units.jsonl`、提及层、重复上下文和 modules 属于本地来源层。公开仓库只提供精选原创脚本；方法卡中的本机源码路径在公开克隆中可能不可访问。
