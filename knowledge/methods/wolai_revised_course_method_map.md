---
title: Wolai 改版课程到 SCIO 模块方法图谱
created: 2026-06-22
type: method-note
status: generated
topics: [wolai-course, method-map, scio-modules]
source_files: [references/wolai_course_manifest.csv]
related: [../sources/Wolai_revised_SC00_course.md, bioinform_code_logic_text_enriched_map.md]
wiki_role: method
source_count: 12
last_reviewed: 2026-06-22
claims: []
relations:
  - type: derived_from
    target: ../../references/wolai_course_manifest.csv
---

# Wolai 改版课程到 SCIO 模块方法图谱

此页固定课程到模块的解释锚点，不补写课程未直接覆盖的模块。

| SCIO Module | Course Coverage | Course Anchors | Boundary |
|:---|:---|:---|:---|
| `reproducible-environment` | `directly_covered` | 预备课｜构建可复现分析环境：Agent 时代的 pixi 工作流 | 课程解释锚点 |
| `fastq-to-count` | `not_directly_covered` | - | course_coverage: `not_directly_covered` |
| `post-count-qc` | `directly_covered` | 课程一｜单细胞数据质控：从原始矩阵到可信表达（QC & Preprocessing）<br>Seurat常用的命令自查表（v5.4）<br>scanpy常用命令自查表（v1.12） | 课程解释锚点 |
| `annotation-integration` | `directly_covered` | 课程二｜自动化细胞注释：从参考映射到知识驱动标注<br>课程三｜跨样本整合：构建统一单细胞图谱（Integration） | 课程解释锚点 |
| `grn-regulon` | `directly_covered` | 课程四｜从扰动到机制：重建转录调控网络（GRN Inference） | 课程解释锚点 |
| `gene-set-scoring` | `directly_covered` | 课程五｜基因程序建模：从Pathways到Programs | 课程解释锚点 |
| `spatial-communication` | `directly_covered` | 课程六｜细胞互作网络：配体-受体驱动的通讯建模（Communication） | 课程解释锚点 |
| `trajectory-velocity` | `directly_covered` | 课程七｜细胞命运推断：轨迹重建与谱系关系（Trajectory & Lineage） | 课程解释锚点 |
| `visualization` | `directly_covered` | Seurat常用的命令自查表（v5.4）<br>scanpy常用命令自查表（v1.12） | 课程解释锚点 |
| `spatial-deconvolution` | `not_directly_covered` | - | course_coverage: `not_directly_covered` |
| `spatial-niche-domain` | `not_directly_covered` | - | course_coverage: `not_directly_covered` |
| `downstream-statistics` | `not_directly_covered` | - | course_coverage: `not_directly_covered` |
