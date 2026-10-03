---
title: G Bioinform 代码逻辑课程解释锚点图谱
created: 2026-06-22
type: method-note
status: generated
topics: [bioinform-code, wolai-course, explanation-anchor]
source_files: [references/wolai_course_manifest.csv, materials/markdown/bioinform_code_logic/logic_units.jsonl]
related: [wolai_revised_course_method_map.md, ../../patterns/bioinform_code_logic_text_enriched_patterns.md]
wiki_role: method
source_count: 12
last_reviewed: 2026-06-22
claims: []
relations:
  - type: extends
    target: bioinform_code_logic_method_map.md
---

# G Bioinform 代码逻辑课程解释锚点图谱

保留 `G:/Bioinform` 代码扫描结果；新增课程解释锚点和模块化说明。课程文本不作为本地验证证据。

| Code Logic Module | Course Explanation Anchor | Validation Boundary |
|:---|:---|:---|
| `reproducible-environment` | 预备课｜构建可复现分析环境：Agent 时代的 pixi 工作流 | 解释锚点；仍需 runner 或 smoke test 才能声明本地验证。 |
| `fastq-to-count` | - | 课程未直接覆盖；不补写虚假解释。 |
| `post-count-qc` | 课程一｜单细胞数据质控：从原始矩阵到可信表达（QC & Preprocessing）<br>Seurat常用的命令自查表（v5.4）<br>scanpy常用命令自查表（v1.12） | 解释锚点；仍需 runner 或 smoke test 才能声明本地验证。 |
| `annotation-integration` | 课程二｜自动化细胞注释：从参考映射到知识驱动标注<br>课程三｜跨样本整合：构建统一单细胞图谱（Integration） | 解释锚点；仍需 runner 或 smoke test 才能声明本地验证。 |
| `grn-regulon` | 课程四｜从扰动到机制：重建转录调控网络（GRN Inference） | 解释锚点；仍需 runner 或 smoke test 才能声明本地验证。 |
| `gene-set-scoring` | 课程五｜基因程序建模：从Pathways到Programs | 解释锚点；仍需 runner 或 smoke test 才能声明本地验证。 |
| `spatial-communication` | 课程六｜细胞互作网络：配体-受体驱动的通讯建模（Communication） | 解释锚点；仍需 runner 或 smoke test 才能声明本地验证。 |
| `trajectory-velocity` | 课程七｜细胞命运推断：轨迹重建与谱系关系（Trajectory & Lineage） | 解释锚点；仍需 runner 或 smoke test 才能声明本地验证。 |
| `visualization` | Seurat常用的命令自查表（v5.4）<br>scanpy常用命令自查表（v1.12） | 解释锚点；仍需 runner 或 smoke test 才能声明本地验证。 |
| `spatial-deconvolution` | - | 课程未直接覆盖；不补写虚假解释。 |
| `spatial-niche-domain` | - | 课程未直接覆盖；不补写虚假解释。 |
| `downstream-statistics` | - | 课程未直接覆盖；不补写虚假解释。 |
