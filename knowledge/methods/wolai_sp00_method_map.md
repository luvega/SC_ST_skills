---
title: wolai SP00 空间转录组方法图谱
created: 2026-06-22
type: method-note
status: generated
topics: [spatial-transcriptomics, method-map, wolai-sp00]
source_files: [materials/markdown/wolai_sp00/wolai_pages.json]
related:
  - ../sources/Wolai_SP00_Spatial.md
wiki_role: method
source_count: 41
last_reviewed: 2026-06-22
claims: []
relations:
  - type: derived_from
    target: ../../materials/markdown/wolai_sp00/wolai_pages.json
---

# wolai SP00 空间转录组方法图谱

## 方法与平台关键词

| Method | Count |
|:---|---:|
| `Stereo-seq` | 46 |
| `Visium` | 29 |
| `CosMx` | 21 |
| `Xenium` | 21 |
| `LR` | 17 |
| `Seurat` | 17 |
| `AnnData` | 8 |
| `SpatialData` | 5 |
| `Scanpy` | 3 |
| `RCTD` | 2 |
| `cell2location` | 2 |
| `Semla` | 1 |
| `Sopa` | 1 |
| `SpatialExperiment` | 1 |
| `Squidpy` | 1 |
| `Visium HD` | 1 |

## 任务关键词

| Task | Count |
|:---|---:|
| `platform-selection` | 138 |
| `integration` | 76 |
| `niche` | 65 |
| `annotation` | 45 |
| `visualization` | 38 |
| `upstream` | 34 |
| `data-structure` | 25 |
| `communication` | 21 |
| `qc` | 18 |
| `data-resource` | 7 |

## 三行模型定位

- FASTQ-to-count：课程大纲提到平台相关上游流程，但当前抓取层不包含本地 runner。
- Post-count QC/annotation/UMAP：涉及 Seurat、Scanpy、AnnData、SpatialExperiment、SpatialData 等对象与生态。
- Downstream statistics：重点包括 niche、空间可视化、LR/communication、多切片整合、GEO 数据可用性判断。
