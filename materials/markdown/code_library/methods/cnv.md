---
title: cnv 方法检索卡
created: 2026-10-03
type: method-note
status: generated
topics: [cnv, code-retrieval]
source_files: [materials/markdown/code_library/code_units.jsonl]
related: []
wiki_role: method
source_count: 7
last_reviewed: 2026-10-03
claims: []
relations:
  - type: derived_from
    target: ../code_units.jsonl
---

# cnv

章节关联：04, 05, 06, 07, 08, 10, 14, 15, 16, 17, 18, 19, 20, 22, 23。

候选代码提供来源线索。查看前面的数据读取代码，确认输入对象，再核对样本设计、依赖版本与参数；适配后的代码另存。

使用 `scripts/query_code_library.py --task cnv --json` 获取带来源和适配点的完整候选。

| ID | Language | Input | Dependencies | Validation | Candidate |
|:---|:---|:---|:---|:---|:---|
| `code-eca50c31ec0ebe` | r | Seurat; count matrix | ComplexHeatmap, Seurat, argparse, foreach, infercnv, rjson | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/training_2025_source/code-eca50c31ec0ebe.R) |
| `code-664c5653a47e83` | python | AnnData; SingleCellExperiment | IPython, anndata, copy, matplotlib, numpy, os, pandas, plots, scanpy, scvelo, seaborn, stpalette, sys, utils, warnings | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/training_2025_source/code-664c5653a47e83.py) |
| `code-05002471da43bf` | python | AnnData | argparse, infercnvpy, matplotlib, numpy, os, pandas, scanpy | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/training_2025_source/code-05002471da43bf.py) |
| `code-348579333d1b56` | r | count matrix |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/training_2025_mineru/code-348579333d1b56.R) |
| `code-08c15e09d64540` | r | source-specific object; inspect preceding chunks |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/training_2025_mineru/code-08c15e09d64540.R) |
| `code-4c2f22185a7a3c` | r | Seurat |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/training_2025_mineru/code-4c2f22185a7a3c.R) |
| `code-39747fd05710d9` | python | AnnData; Seurat | monocle3, scanpy | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/course-workbuddy/code-39747fd05710d9.py) |

## 案例与验证记录

此任务目前没有独立实测核心案例；基础实例的结果不能直接支持这一专项方法。

案例的 runner、环境、数据 hash 和实测记录由独立验证层维护。验证只适用于相应脚本和案例，其他来源代码保留原状态。
