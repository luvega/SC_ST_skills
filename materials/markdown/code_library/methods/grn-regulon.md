---
title: grn-regulon 方法检索卡
created: 2026-10-03
type: method-note
status: generated
topics: [grn-regulon, code-retrieval]
source_files: [materials/markdown/code_library/code_units.jsonl]
related: []
wiki_role: method
source_count: 228
last_reviewed: 2026-10-03
claims: []
relations:
  - type: derived_from
    target: ../code_units.jsonl
---

# grn-regulon

章节关联：03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21, 22, 23。

候选代码提供来源线索。查看前面的数据读取代码，确认输入对象，再核对样本设计、依赖版本与参数；适配后的代码另存。

使用 `scripts/query_code_library.py --task grn-regulon --json` 获取带来源和适配点的完整候选。

| ID | Language | Input | Dependencies | Validation | Candidate |
|:---|:---|:---|:---|:---|:---|
| `code-9c3d91b9e7b16c` | r | AnnData; SpatialExperiment; count matrix |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/bioconductor/code-9c3d91b9e7b16c.R) |
| `code-c11f9702460988` | shell | SingleCellExperiment |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/training_2025_source/code-c11f9702460988.sh) |
| `code-048aeaad7270a3` | python | SingleCellExperiment; SpatialExperiment | adjustText, matplotlib, numpy, pandas, pyscenic, seaborn | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/training_2025_source/code-048aeaad7270a3.py) |
| `code-ac4b8a137a1894` | r | SingleCellExperiment | ComplexHeatmap, RColorBrewer, circlize, dplyr, extrafont, ggplot2, ggpubr, ggsci, patchwork, reshape2 | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/training_2025_source/code-ac4b8a137a1894.R) |
| `code-0b3a8e1031ef2e` | r | AnnData; SingleCellExperiment | LoomExperiment | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/osca-workbuddy/code-0b3a8e1031ef2e.R) |
| `code-0216dbe973c1da` | r | AnnData; SingleCellExperiment; SpatialExperiment; count matrix |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/osta-workbuddy/code-0216dbe973c1da.R) |
| `code-dcce233d8bfceb` | r | SpatialExperiment | AUCell, BiocParallel, SpatialExperiment, ggplot2, ggspavis, msigdbr, patchwork, pheatmap, scrapper | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/osta-workbuddy/code-dcce233d8bfceb.R) |
| `code-dc2013d0721e4f` | r | SpatialExperiment |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/osta-workbuddy/code-dc2013d0721e4f.R) |
| `code-f38f3b52baf010` | r | AnnData; SingleCellExperiment; SpatialExperiment; count matrix |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/osta-workbuddy/code-f38f3b52baf010.R) |
| `code-9cbee944636b85` | python | AnnData |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-9cbee944636b85.py) |
| `code-c6a33c1ac0c720` | python | count matrix |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-c6a33c1ac0c720.py) |
| `code-c1efc6b4a7e590` | python | source-specific object; inspect preceding chunks |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-c1efc6b4a7e590.py) |
| `code-19842927aa3fdf` | python | AnnData |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-19842927aa3fdf.py) |
| `code-ad642448e7ee32` | python | AnnData |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-ad642448e7ee32.py) |
| `code-caf0534cbeedc2` | python | source-specific object; inspect preceding chunks |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-caf0534cbeedc2.py) |
| `code-271c84e635ef40` | python | AnnData |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-271c84e635ef40.py) |
| `code-8aa1be3f9a0651` | python | AnnData; SpatialExperiment |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-8aa1be3f9a0651.py) |
| `code-76eae3ace9b802` | python | AnnData; SingleCellExperiment | loompy, matplotlib, numpy, pandas, pathlib, scanpy, seaborn, warnings | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-76eae3ace9b802.py) |
| `code-c6872d9584fc9a` | python | AnnData; count matrix |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-c6872d9584fc9a.py) |
| `code-688a48f5bd9302` | python | AnnData; Seurat; count matrix |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-688a48f5bd9302.py) |
| `code-00f16bc95addcb` | python | AnnData; count matrix |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-00f16bc95addcb.py) |
| `code-8e041879c4a62a` | python | AnnData; count matrix |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-8e041879c4a62a.py) |
| `code-ed063795d67352` | python | AnnData; Seurat |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-ed063795d67352.py) |
| `code-d0136d4ba2a72c` | python | AnnData; SpatialExperiment |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-d0136d4ba2a72c.py) |
| `code-d47ba26d232441` | python | AnnData; SingleCellExperiment |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-d47ba26d232441.py) |
| `code-f64147eb1b11e8` | python | SingleCellExperiment; SpatialExperiment |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-f64147eb1b11e8.py) |
| `code-edbfe2538cd4e6` | python | AnnData; SingleCellExperiment | numpy | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-edbfe2538cd4e6.py) |
| `code-2cd66d4df1f922` | python | AnnData |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-2cd66d4df1f922.py) |
| `code-5a904deb6e39b8` | python | SingleCellExperiment |  | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-5a904deb6e39b8.py) |
| `code-9ece2b24cab622` | python | AnnData; SingleCellExperiment | anndata | source-extracted-not-validated | [code](E:/Codex_Projects/SC_ST_skills/materials/markdown/code_library/snippets/scbest-workbuddy/code-9ece2b24cab622.py) |

## 案例与验证记录

此任务目前没有独立实测核心案例；基础实例的结果不能直接支持这一专项方法。

案例的 runner、环境、数据 hash 和实测记录由独立验证层维护。验证只适用于相应脚本和案例，其他来源代码保留原状态。
