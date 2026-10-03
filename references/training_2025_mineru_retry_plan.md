---
title: MinerU retry plan for 2025 training failed PDFs
created: 2026-06-22
type: maintenance
status: complete
topics: [mineru, retry, training-2025, pdf-conversion]
source_files:
  - materials/markdown/training_2025/pdf_manifest.json
  - materials/markdown/training_2025/mineru_retry_manifest.json
related: []
wiki_role: maintenance
source_count: 0
last_reviewed: 2026-06-22
claims: []
relations:
  - type: needs_review
    target: ../materials/markdown/training_2025/mineru_retry_manifest.json
---

# MinerU retry plan for 2025 training failed PDFs

- generated_at: `2026-06-22T00:30:15+00:00`
- retry_pending: 0
- token_present_at_plan_time: `False`
- token_value_logged: `false`
- completion_status: all 133 training PDFs are converted; no failed retry items remain.

## Failure Classes

| Class | Count |
|:---|---:|

## Retry Command

Run after the API quota/credential is available in the current shell:

```powershell
$env:PYTHONUTF8='1'
# Set the MinerU credential in this shell before running; do not commit it.
python scripts/ingest/training_2025_materials.py convert-pdfs --failed-only --workers 2 --api standard --engine cloud --force
python scripts/ingest/training_2025_materials.py extract-info
python scripts/ingest/training_2025_materials.py catalog
python scripts/maintenance/validate_scio_wiki.py
python -m pytest -q
```

If today's Standard API quota is exhausted, keep this record and rerun the same failed-only command after the quota resets.

## Pending Files

| Source | MB | Class |
|:---|---:|:---|
