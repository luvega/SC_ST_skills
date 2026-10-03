---
title: SCST material inventory workflow
created: 2026-06-22
type: maintenance
status: active
topics: [material-inventory, source-ingest, scst-update]
source_files:
  - scripts/maintenance/catalog_new_materials.py
related:
  - ../scst/references/source-map.md
  - ../scst/references/validation.md
wiki_role: maintenance
source_count: 1
last_reviewed: 2026-06-22
claims: []
relations:
  - type: applies_to
    target: ../scst/SKILL.md
---

# SCST material inventory workflow

Use `scripts/maintenance/catalog_new_materials.py` after adding PDFs, videos, code, converted Markdown, examples, patterns, or book chapters. The script compares the current workspace against a local baseline and writes a source-backed intake report.

## Commands

Create or refresh the local report:

```powershell
python scripts\maintenance\catalog_new_materials.py --write-report
```

After reviewing the report and confirming that the current state should become the next comparison point:

```powershell
python scripts\maintenance\catalog_new_materials.py --write-report --write-baseline
```

The default baseline and reports are local-only:

- `outputs/maintenance/material_inventory/material_inventory_baseline.json`
- `outputs/maintenance/material_inventory/material_inventory_current.json`
- `outputs/maintenance/material_inventory/material_inventory_diff.json`
- `outputs/maintenance/material_inventory/new_materials_report.md`

Do not move these reports into public layers until raw-material filenames and source boundaries have been reviewed.

## How To Use The Report

- New `raw-source` or `media-raw` files: update source manifests, `knowledge/sources/`, relevant `_index.md`, and `log.md`.
- New R/Python/Shell/Notebook files: refresh code-library extraction and keep status as source snippet or pattern seed unless a runner exists.
- New `patterns/` or `examples/` files: check `source_files`, typed `relations`, and validation status.
- New `book/` files: run `python scripts\book\validate_book_structure.py` and keep public-facing provenance boundaries.
- Only update `scst/references/source-map.md` after source counts, entry points, and trust boundaries are reconciled.

## CI Gate Option

Use `--fail-on-diff` in a local or CI check when a clean material baseline is required:

```powershell
python scripts\maintenance\catalog_new_materials.py --write-report --fail-on-diff
```

This intentionally fails when new, changed, or removed files are detected, forcing the maintainer to review the generated report before updating `scst/`.
