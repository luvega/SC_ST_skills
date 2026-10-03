---
title: sample-metadata 方法检索卡
created: 2026-10-03
type: method-note
status: generated
topics: [sample-metadata, code-retrieval]
source_files: [materials/markdown/code_library/code_units.jsonl]
related: []
wiki_role: method
source_count: 2
last_reviewed: 2026-10-03
claims: []
relations:
  - type: derived_from
    target: ../code_units.jsonl
---

# sample-metadata

章节关联：01, 04, 05, 06, 07, 08, 10, 23。

候选代码提供来源线索。查看前面的数据读取代码，确认输入对象，再核对样本设计、依赖版本与参数；适配后的代码另存。

使用 `scripts/query_code_library.py --task sample-metadata --json` 获取带来源和适配点的完整候选。

| ID | Language | Input | Dependencies | Validation | Candidate |
|:---|:---|:---|:---|:---|:---|
| `scst-core-pseudobulk-r` | r | AnnData; count matrix | DESeq2, Matrix | smoke-tested-fixed-input | [code](E:/Codex_Projects/SC_ST_skills/examples/core/kang_pseudobulk.R) |
| `scst-core-pseudobulk-python` | python | AnnData; SpatialExperiment; count matrix | anndata, common, matplotlib, numpy, pandas, pydeseq2, scipy | smoke-tested-fixed-input | [code](E:/Codex_Projects/SC_ST_skills/examples/core/kang_pseudobulk.py) |

## 案例与验证记录

- `scst-core-pseudobulk-r`：`smoke-tested-fixed-input`；[validation manifest](E:/Codex_Projects/SC_ST_skills/outputs/core_validation/kang_r/validation_manifest.json)。
- `scst-core-pseudobulk-python`：`smoke-tested-fixed-input`；[validation manifest](E:/Codex_Projects/SC_ST_skills/outputs/core_validation/kang_python/validation_manifest.json)。

案例的 runner、环境、数据 hash 和实测记录由独立验证层维护。验证只适用于相应脚本和案例，其他来源代码保留原状态。
