# SCIO Single-Cell/Spatial Code Base Operating Rules

This project is an AI-native code-material wiki for single-cell transcriptomics and spatial transcriptomics. It is designed for future Codex sessions to ingest source materials, extract reusable R/Python code, and build searchable method cards, examples, and flashcards.

## Project Profile

- Domain: scRNA-seq, snRNA-seq, spatial transcriptomics, Bioconductor, Scanpy/AnnData, Seurat/SCE, workflow reproducibility.
- Main use: searchable SCIO foundation for downstream project code reuse and teaching/research examples.
- Writing style: Chinese-facing summaries with precise English package/function names preserved.
- Source policy: raw sources are provenance layers; do not rewrite or manually clean raw downloaded files.

## Directory Map

| Path | Role |
|:---|:---|
| `materials/raw/` | Immutable source files, archives, extracted packages, and image mirrors. Large items are local-only. |
| `materials/markdown/` | Searchable Markdown derived from source books and pages. |
| `knowledge/` | Human-readable source summaries, method notes, and maintenance notes. |
| `patterns/` | Reusable code patterns distilled from sources. |
| `examples/` | Public-data or source-derived runnable example plans and scripts. |
| `flashcards/` | Compact retrieval cards for concepts, functions, workflows, and pitfalls. |
| `references/` | Citation maps, source manifests, and external reference notes. |
| `schemas/` | Note/frontmatter/schema conventions. |
| `scripts/` | Reproducible ingest, conversion, catalog, and validation scripts. |
| `tests/` | Tests for parsers, extractors, and maintenance rules. |
| `scst/` | Project-local Codex skill for source routing, entry requirements, and code-promotion rules. |
| `book/` | Quarto Book source for the public-facing SCST online methods handbook. |

## Routing Rules

1. For source ingestion, update `materials/raw/`, `materials/markdown/`, `knowledge/sources/`, relevant `_index.md`, and `log.md`.
2. For reusable code extraction, keep original code in source-derived code files and write higher-level distilled patterns under `patterns/`.
3. For runnable examples, prefer public or source-bundled example data. Put large data and rerun outputs under `outputs/`, not in tracked source folders.
4. For scRNA-seq analysis logic, keep the three-row model explicit: FASTQ-to-count, post-count QC/annotation/UMAP, downstream statistics.
5. Do not treat copied book code as locally validated until a runner or smoke test records it.
6. For online-book updates, edit `book/` only with public-facing content; do not copy raw PDFs, videos, large image mirrors, local outputs, or unreviewed third-party assets into the publishable layer.
7. Every book chapter should keep lightweight YAML frontmatter with `title`, `date`, `chapters_role`, `source_files`, `status`, `claims`, and `relations`; keep publishable chapter source in `index.qmd` and maintain a sibling `正文.md` with body-only Markdown for future prose updates.
8. After bulk material or original-code additions, run `python scripts/maintenance/catalog_new_materials.py --write-report` and review `outputs/maintenance/material_inventory/new_materials_report.md` before updating `scst/`.
9. After changing K-Dense/external skill bridges, run `python scripts/maintenance/audit_kdense_skills.py --write-report` and keep generated reports under `outputs/maintenance/external_skill_audit/`.
10. The 2026-10-03 textbook edition uses 25 research-task chapters, recorded in `references/scst_chapters.json`. Preserve the prior 12-chapter source and the local snapshot; use the migration map rather than old directory names for routing.
11. Global `$scst` resolves to the maintained project skill and reads the center library. Planning outputs go to the current research project; it does not automatically execute analysis or rewrite raw sources.
12. Scientific runtimes are separate from ingest tools. Core validation uses the independent Python environment and R project library; local datasets, logs, runtime libraries and rendered outputs remain ignored.

## External Scientific Skill Policy

SCST may bridge to selected skills from K-Dense `scientific-agent-skills` and local Codex scientific skills when writing the online textbook, but external skills are reference bridges, not new source-of-truth layers.

- Use `scst/references/external-skill-routing.md` and `references/kdense_skill_audit.md` before routing work to K-Dense-derived skills.
- Do not copy full external `SKILL.md` files, scripts, figures, or generated examples into `book/`, `patterns/`, or `examples/`.
- Record skill provenance when an external or local scientific skill directly shapes a chapter, figure brief, citation workflow, or code template: skill name, source repository or local path, date, and whether it produced text, code, citation metadata, Mermaid, schematic, or infographic.
- Review the individual skill license and upstream package/database citation expectations before publishing outputs that substantially depend on that skill.
- Treat K-Dense skills as method or communication aids. They do not validate SCST source snippets, local analysis results, biological claims, or generated visuals.

## Note Schema

Managed Markdown notes should include frontmatter when they are source summaries, method notes, examples, or synthesis pages:

```yaml
---
title: ""
created: YYYY-MM-DD
type: source-summary | method-note | code-pattern | example-case | flashcard-index | maintenance
status: draft | active | generated | complete | needs_review
topics: []
source_files: []
related: []
wiki_role: source-summary | method | code | example | synthesis | maintenance
source_count: 0
last_reviewed: YYYY-MM-DD
claims: []
relations: []
---
```

Use typed `relations` such as `derived_from`, `applies_to`, `extends`, and `needs_review` instead of vague related links.

## Validation Rules

- Run parser/unit tests after changing ingest scripts.
- Run `python scripts/maintenance/catalog_new_materials.py --write-report` after bulk material or original-code additions; use `--write-baseline` only after reviewing the generated report.
- Run `python scripts/maintenance/audit_kdense_skills.py --write-report` after changing external skill routing or book visual skill policy.
- Run `python scripts/maintenance/validate_scio_wiki.py` after bulk import or generated-link rewrites.
- Run `python scripts/book/validate_book_structure.py` after changing the Quarto book structure.
- Run `quarto render book --to html` before publishing when Quarto is installed.
- Link checks ignore external HTTP URLs but must resolve local Markdown/file links.
- Large raw archives, extracted sources, image mirrors, and local outputs stay ignored unless a later decision explicitly promotes a small selected asset.
