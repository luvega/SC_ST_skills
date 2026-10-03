---
title: SCST 在线教材轻量代码模式
created: 2026-06-22
type: code-pattern
status: active
topics: [book, light-examples, sc00, sp00, smoke-planned]
source_files: [references/book_chapter_map.md, patterns/bioconductor_code_patterns.md, patterns/bioinform_code_logic_text_enriched_patterns.md]
related: [../examples/scst_book_light_example_registry.md, ../knowledge/methods/scst_book_course_map.md]
wiki_role: code
source_count: 3
last_reviewed: 2026-06-22
claims: []
relations:
  - type: derived_from
    target: ../references/book_chapter_map.md
---

# SCST 在线教材轻量代码模式

这些模式用于公开教材中的小代码块。它们是 reviewed pattern candidates，不代表本地运行已经完成。

| Pattern | Language | Framework | Input object | Example data | Output | Validation |
|:---|:---|:---|:---|:---|:---|:---|
| `pbmc-qc-scanpy` | Python | Scanpy/AnnData | `AnnData` | `scanpy.datasets.pbmc3k()` | QC fields in `adata.obs` | `smoke-planned` |
| `zeisel-qc-bioc` | R | Bioconductor | `SingleCellExperiment` | `scRNAseq::ZeiselBrainData()` | per-cell QC fields | `smoke-planned` |
| `program-score-dual` | R/Python | Bioconductor/Scanpy | SCE or AnnData | Zeisel/PBMC | signature score metadata | `smoke-planned` |
| `visium-object-audit` | R/Python | SpatialExperiment/Scanpy | spatial object | `STexampleData::Visium_humanDLPFC()`, `scanpy.datasets.visium_sge()` | coordinate and metadata audit | `smoke-planned` |
| `deconvolution-contract` | R/Python | RCTD/cell2location | spatial query plus reference | source-backed template | method contract table | `source-backed` |
| `communication-record` | text/R/Python | CellChatDB/COMMOT/LIANA | grouped cells or spatial neighborhoods | source-backed template | LR evidence record | `source-backed` |

## Required Metadata

Each promoted code block must include `source_path`, `language`, `framework`, `data_source`, `input_object`, `expected_output`, and `validation_status`.
