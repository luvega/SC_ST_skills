---
title: SCST 在线教材轻量实例登记
created: 2026-06-22
type: example-case
status: active
topics: [book, examples, smoke-planned, sc00, sp00]
source_files: [references/book_chapter_map.md, patterns/scst_book_light_examples.md]
related: [../patterns/scst_book_light_examples.md, ../knowledge/methods/scst_book_course_map.md]
wiki_role: example
source_count: 2
last_reviewed: 2026-06-22
claims: []
relations:
  - type: derived_from
    target: ../references/book_chapter_map.md
---

# SCST 在线教材轻量实例登记

本登记页记录 v1 在线教材中的轻量实例。当前条目默认是 `smoke-planned`，不是本地已跑通结果。

| Case ID | Chapter | Data source | Language | Goal | Expected output | Status |
|:---|:---|:---|:---|:---|:---|:---|
| `scst-book-pbmc-qc` | SC00 QC | `scanpy.datasets.pbmc3k()` / `TENxPBMCData::TENxPBMCData("pbmc3k")` | Python/R | post-count QC | QC summary table, parameter manifest, object audit, validation manifest | `smoke-planned` |
| `scst-book-zeisel-program-score` | SC00 programs | `scRNAseq::ZeiselBrainData()` | R/Python | signature scoring | program score column | `smoke-planned` |
| `scst-book-visium-object-audit` | SP00 platform | `STexampleData::Visium_humanDLPFC()` / `scanpy.datasets.visium_sge()` | R/Python | inspect spatial coordinates | coordinate and object summary | `smoke-planned` |
| `scst-book-deconv-contract` | SP00 integration | source-backed RCTD/cell2location patterns | text/R/Python | define reference-query contract | method contract table | `source-backed` |
| `scst-book-communication-record` | downstream statistics | OSTA communication chapter | text/R/Python | record LR database and statistic | communication evidence record | `source-backed` |

## Upgrade Requirement

To upgrade a case to `smoke-tested`, add a runnable command, package environment, expected files, and captured test output.

## `scst-book-pbmc-qc` smoke attempt, 2026-07-07

Runner command:

```powershell
python scripts\book\run_scst_book_pbmc_qc.py --case-id scst-book-pbmc-qc --data-source scanpy.datasets.pbmc3k --output-dir outputs\book\ch04\scst-book-pbmc-qc --min-genes 200 --min-cells 3 --target-sum 10000 --n-top-genes 2000
```

Artifact directory: `outputs/book/ch04/scst-book-pbmc-qc`.

| Artifact | Path | Status |
|:---|:---|:---|
| QC summary table | `outputs/book/ch04/scst-book-pbmc-qc/qc_summary.tsv` | missing; blocked before Scanpy load |
| Parameter manifest | `outputs/book/ch04/scst-book-pbmc-qc/parameter_manifest.json` | present |
| Object audit table | `outputs/book/ch04/scst-book-pbmc-qc/object_audit.tsv` | missing; blocked before Scanpy load |
| Validation manifest | `outputs/book/ch04/scst-book-pbmc-qc/validation_manifest.json` | present; `validation_status` remains `smoke-planned` |
| Smoke-test log | `outputs/book/ch04/scst-book-pbmc-qc/smoke_test.log` | present |

Captured blocker: current Python environment reports `ModuleNotFoundError: No module named 'scanpy'`. Because the four required promotion artifacts are not all present and the runner exit code is non-zero, this case remains `smoke-planned` and must not be described as `smoke-tested` in chapter text.
