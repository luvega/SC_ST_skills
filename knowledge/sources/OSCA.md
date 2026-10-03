---
title: Orchestrating Single-Cell Analysis with Bioconductor
created: 2026-06-21
type: source-summary
status: draft
topics: [bioconductor, single-cell, osca, r]
source_files: [materials/raw/bioconductor_books/archives/]
related: [../../materials/markdown/bioconductor_books/README.md]
wiki_role: source-summary
source_count: 1
last_reviewed: 2026-06-21
claims: []
relations:
  - type: derived_from
    target: "../../materials/markdown/bioconductor_books/source_manifest.json"
    evidence: "Bioconductor package and release-page metadata"
---

# OSCA

OSCA is the Bioconductor single-cell online book family. In this project it provides source-backed R/Bioconductor code and workflow material for count matrices, QC, normalization, clustering, annotation, integration, and downstream statistics.

## Local Use

- Source pages: `materials/markdown/bioconductor_books/OSCA/pages/`
- Extracted code: `materials/markdown/bioconductor_books/OSCA/code/`
- Raw archives/images: `materials/raw/bioconductor_books/`
- Downstream use: reusable R code patterns, example workflows, and SCIO flashcards.

## Review Rules

- Preserve the distinction between single-cell object construction, post-count QC, visualization, and statistical inference.
- Treat source code as reference code until a local smoke run or example-case manifest verifies dependencies and inputs.
- Keep Bioconductor package version and source URL with every extracted snippet.

