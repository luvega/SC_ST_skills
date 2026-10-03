---
title: SCIO Single-Cell/Spatial Code Material Base
created: 2026-06-21
type: project-doc
status: active
topics: [single-cell, spatial-transcriptomics, code-reuse, scio]
source_files: []
related: []
wiki_role: synthesis
source_count: 0
last_reviewed: 2026-10-03
claims: []
relations: []
---

# SCIO Single-Cell/Spatial Code Material Base

This workspace is a structured code-material base for scRNA-seq, snRNA-seq, and spatial transcriptomics. It stores raw sources separately from searchable Markdown, then distills reusable R/Python patterns, public-data examples, and flashcards.

## Entry Points

本轮25章重构、配套代码、全局 skill 入口与检查结果见 [实施交付说明](实施交付说明.md)。

| Area | Purpose |
|:---|:---|
| [materials/markdown](materials/markdown/_index.md) | Searchable imported book/material pages and extracted code indexes. |
| [knowledge](knowledge/_index.md) | Source summaries, method notes, and maintenance records. |
| [patterns](patterns/_index.md) | Reusable code-pattern cards distilled from source code. |
| [examples](examples/_index.md) | Runnable example-case plans and scripts. |
| [flashcards](flashcards/_index.md) | Compact retrieval cards for concepts/functions/workflows. |
| [references](references/_index.md) | Source manifests and citation/reference support. |
| [schemas](schemas/_index.md) | Wiki and artifact schema conventions. |
| [scst](scst/SKILL.md) | Cross-project R/Python code retrieval and editable research analysis planning. |
| [book](book/index.qmd) | Quarto Book source for the public SCST online methods handbook. |
| [25-chapter catalog](references/scst_chapters.json) | Research tasks, sources, method cards, cases and chapter migration. |
| [core validation](examples/scst_core_validation_registry.md) | Six fixed-data R/Python cases and their tested scope. |
| [material inventory workflow](references/material_inventory_workflow.md) | Local-only new-material/code diff gate before updating `scst/`. |
| [K-Dense skill audit](references/kdense_skill_audit.md) | External skill routing index for SCST analysis, downstream interpretation, plotting, schematics, and infographics. |

## Current Ingest Focus

- Bioconductor OSTA: spatial transcriptomics workflows, R/Bioconductor code, figures, and chapter explanations.
- Bioconductor OSCA: single-cell workflows, R/Bioconductor code, workflow chapters, and downstream analysis patterns.
- SCST skill: cross-project source-linked R/Python code retrieval and editable analysis planning, with explicit sample-design gaps and code-validation states.
- SCST Quarto Book: public-facing methods handbook with source-backed chapters and validation badges.
- Material inventory gate: automated new-material/original-code report under `outputs/maintenance/material_inventory/`.
- K-Dense skill audit: external analysis/visual skill bridge with local-only report under `outputs/maintenance/external_skill_audit/`.

## NGS Routing Model

SCIO code materials should preserve the distinction between:

1. FASTQ-to-count generation.
2. Post-count QC, annotation, clustering, and UMAP.
3. Downstream statistics and interpretation.

This keeps future reusable code from mixing raw-data processing, matrix-level QC, and biological inference without provenance.
