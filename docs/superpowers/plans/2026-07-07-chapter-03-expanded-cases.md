# Chapter 03 Expanded Cases Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 扩写第3章《三行分析模型》，把当前概念性正文扩展为 source-backed、案例嵌入式、可审查的中文教材章节。

**Architecture:** 先把正文改写集中在 `book/chapters/03-three-row-model/正文.md`，再把批准后的正文同步回 `book/chapters/03-three-row-model/index.qmd` 的 `## 正文展开` 与相关契约段落。案例采用“正文叙述 + 代码块 + 解释边界”的组合，所有代码块默认 `eval: false`，没有 runner 或 smoke-test 证据时只写 `source-backed` 或 `smoke-planned`。

**Tech Stack:** Quarto Markdown, R/Bioconductor, Python/Scanpy, SCST local source maps, OSCA/OSTA extracted code, Wolai SC00/SP00 method maps.

## Global Constraints

- 遵循 `AGENTS.md`、`book/AGENTS.md`、`book/STYLE_GUIDE.md`、`scst/SKILL.md`。
- 保留 `index.qmd` YAML frontmatter、`本章分节大纲` 和六段契约：`课程来源`、`参考来源`、`学习目标`、`实例数据与代码`、`结果解释边界`、`可晋级素材`。
- 维护同目录 `正文.md` 作为 body-only 编辑面；正文通过后再同步到 `index.qmd`。
- 所有新增代码块包含 `source_path`、`language`、`framework`、`data_source`、`input_object`、`expected_output`、`validation_status`。
- 不新增外部文献检索，不生成图示，不把 OSCA/OSTA、SC00/SP00、patterns/examples/flashcards 的内容写成本地验证结果。
- 用中文学术教材风格写作，保留英文包名、函数名、对象类名、数据集名和验证标签。
- 不使用“值得注意的是”“全面揭示”“具有重要意义”“突破性”“最佳”“不是 X 而是 Y”等模板化或宣传式表达。
- 不把 UMAP、cluster、marker、trajectory、deconvolution、ligand-receptor score、niche 或 co-localization 写成因果机制。

---

## File Structure

- Modify: `book/chapters/03-three-row-model/正文.md`
  - Body-only editing surface. Add expanded prose, embedded cases, and case-specific code blocks here first.
- Modify: `book/chapters/03-three-row-model/index.qmd`
  - Publishable Quarto chapter. Sync approved body changes from `正文.md`; keep frontmatter unless skill provenance needs update.
- Read: `book/outline.qmd`
  - Keep section order aligned with the Chapter 03 outline.
- Read: `references/book_chapter_map.md`
  - Keep Chapter 03 course anchors and validation status aligned.
- Read: `scst/references/workflow-routing.md`
  - Use as the source of the three-row model and platform slices.
- Read: `examples/scst_book_light_example_registry.md`
  - Use embedded cases: `scst-book-pbmc-qc`, `scst-book-visium-object-audit`, `scst-book-deconv-contract`, `scst-book-communication-record`.
- Read: `patterns/scst_book_light_examples.md`
  - Use code-pattern status and expected output vocabulary.
- Read: `patterns/bioinform_code_logic_patterns.md`
  - Use Row 1 source-backed FASTQ-to-count route and Row 3 contract material.
- Read: `materials/markdown/bioconductor_books/workflow_case_catalog.md`
  - Use OSCA/OSTA chapters as reference-code support.
- Read: `materials/markdown/bioconductor_books/OSCA/code/osca.basic-quality-control/osca.basic-quality-control-chunk-028.R`
  - Use as the R/Bioconductor Row 2 QC source snippet.
- Read: `materials/markdown/bioconductor_books/OSTA/code/bkg-python-interoperability/bkg-python-interoperability-chunk-015.R`
  - Use as a source-backed spatial object import example.
- Read: `materials/markdown/bioconductor_books/OSTA/code/img-cell-cell-communication/img-cell-cell-communication-chunk-003.R`
  - Use as source-backed ligand-receptor database retrieval example.
- Read: `materials/markdown/bioconductor_books/OSTA/code/img-cell-cell-communication/img-cell-cell-communication-chunk-009.R`
  - Use as source-backed panel coverage filtering example.

---

### Task 1: Evidence Map And Expanded Outline

**Files:**
- Modify: `book/chapters/03-three-row-model/正文.md`
- Modify: `book/chapters/03-three-row-model/index.qmd`

**Interfaces:**
- Consumes: current `## 本章分节大纲`, current `## 正文展开`, `workflow-routing.md`, `book_chapter_map.md`.
- Produces: expanded outline bullets and a source-to-case map used by Tasks 2-6.

- [ ] **Step 1: Add an embedded case map after `## 正文展开` intro**

Insert a compact table that names the cases directly, not only their paths:

```markdown
| 教学案例 | 对应行 | 数据或对象 | 主要教学问题 | 状态 |
|:---|:---|:---|:---|:---|
| FASTQ-to-count provenance card | Row 1 | FASTQ + chemistry + reference genome + sample sheet | 上游参数如何交付 count matrix | `source-backed` |
| PBMC3K / Zeisel post-count QC | Row 2 | `scanpy.datasets.pbmc3k()` / `scRNAseq::ZeiselBrainData()` | QC 字段如何写入 `AnnData.obs` 或 `colData(sce)` | `smoke-planned` |
| Visium spatial object audit | Row 2 | `STexampleData::Visium_humanDLPFC()` / `scanpy.datasets.visium_sge()` / OSTA `Visium_HumanBreast_Janesick` | 坐标、图像和 spot/bin metadata 如何进入对象审计 | `smoke-planned` / `source-backed` |
| Deconvolution contract | Row 3 | spatial query + single-cell reference + cell type labels | reference-query 契约如何限制解释 | `source-backed` |
| LR communication record | Row 3 | OSTA CellChatDB / COMMOT source-backed snippets | LR database、panel coverage 和 score 解释边界如何记录 | `source-backed` |
```

- [ ] **Step 2: Expand `本章分节大纲` in `index.qmd` only after body plan is stable**

Add bullets that reflect the embedded case structure:

```markdown
- 嵌入式案例 A：FASTQ-to-count provenance card。
- 嵌入式案例 B：PBMC3K / Zeisel post-count QC。
- 嵌入式案例 C：Visium spatial object audit。
- 嵌入式案例 D：deconvolution 与 LR communication 的 Row 3 解释契约。
```

- [ ] **Step 3: Self-check**

Run:

```powershell
rg -n "本章分节大纲|FASTQ-to-count provenance|PBMC3K|Zeisel|Visium spatial object|Deconvolution contract|LR communication" book\chapters\03-three-row-model
```

Expected: the expanded outline and embedded case map appear in both `正文.md` and `index.qmd` after synchronization.

---

### Task 2: Row 1 FASTQ-to-count Provenance Case

**Files:**
- Modify: `book/chapters/03-three-row-model/正文.md`
- Modify: `book/chapters/03-three-row-model/index.qmd`

**Interfaces:**
- Consumes: `patterns/bioinform_code_logic_patterns.md` `fastq-to-count`, `ngs-analysis-router` routing principles, `workflow-routing.md`.
- Produces: a source-backed Row 1 case with no local run claim.

- [ ] **Step 1: Replace the generic Row 1 section with a concrete provenance card**

Use this body content as the first draft:

```markdown
Row 1 可以用一个 provenance card 说明上游流程的交付边界。假设输入是一批 10x scRNA-seq FASTQ，分析者至少需要记录 chemistry、barcode/UMI layout、reference genome、sample sheet、pipeline name 和 pipeline version。`patterns/bioinform_code_logic_patterns.md` 将 `fastq-to-count` 概括为“配置 barcode/UMI 和参考基因组 -> 生成 count matrix -> 保留 feature/barcode metadata”，并把输出限定为 count matrix、feature/barcode tables 和 run manifest。这个案例不要求读者在本章运行 Cell Ranger 或 STARsolo；它要求读者说明 count matrix 从何而来，以及哪些上游参数必须随矩阵交付给 Row 2。

该 provenance card 的解释边界很窄。它可以支持“矩阵来源可追踪”这一判断，但不能支持细胞类型、差异表达或空间结构结论。若 FASTQ、reference version 或 sample sheet 缺失，后续 Row 2 仍可演示对象操作，但正文应标注为来源不完整的 `source-backed` 教学输入。
```

- [ ] **Step 2: Add a non-executable metadata-only code block**

```yaml
```yaml
#| eval: false
source_path: patterns/bioinform_code_logic_patterns.md
language: text
framework: FASTQ-to-count route
data_source: source-backed FASTQ-to-count pattern seed
input_object: FASTQ files with chemistry, barcode/UMI layout, reference genome, and sample sheet
expected_output: count matrix, feature/barcode metadata, and run manifest for Row 2 ingestion
validation_status: source-backed
```
```

- [ ] **Step 3: Check boundary wording**

Run:

```powershell
rg -n "Cell Ranger|STARsolo|source-backed|本地|细胞类型|差异表达" book\chapters\03-three-row-model\正文.md
```

Expected: Row 1 mentions upstream tools only as provenance context and does not claim local execution.

---

### Task 3: Row 2 Single-Cell QC Cases

**Files:**
- Modify: `book/chapters/03-three-row-model/正文.md`
- Modify: `book/chapters/03-three-row-model/index.qmd`

**Interfaces:**
- Consumes: `examples/scst_book_light_example_registry.md`, `patterns/scst_book_light_examples.md`, OSCA QC chunk, current PBMC3K code in `index.qmd`.
- Produces: embedded PBMC3K and Zeisel case prose plus code blocks.

- [ ] **Step 1: Add a short case paragraph before the Row 2 code blocks**

```markdown
Row 2 的第一个嵌入案例采用 PBMC3K 与 Zeisel。PBMC3K 适合说明 `AnnData` 中 QC 字段如何写入 `adata.obs`；Zeisel 适合说明 Bioconductor 的 `SingleCellExperiment` 如何把 per-cell QC 写入 `colData(sce)`。两个案例都处理 post-count 对象，不接触 FASTQ，也不产生下游统计结论。它们在本章中的状态是 `smoke-planned`，因为当前材料提供了数据入口和预期输出，但没有记录本地 runner 日志。
```

- [ ] **Step 2: Keep the existing PBMC3K code block and add a Zeisel code block**

Use the existing Python block, then add:

```r
#| eval: false
# source_path: materials/markdown/bioconductor_books/OSCA/code/osca.basic-quality-control/osca.basic-quality-control-chunk-028.R
# language: R
# framework: Bioconductor/SingleCellExperiment
# data_source: scRNAseq::ZeiselBrainData()
# input_object: SingleCellExperiment with raw counts and rowData(sce.zeisel)$featureType
# expected_output: colData(sce.zeisel) QC fields, discard flag, and QC plot-ready metadata
# validation_status: smoke-planned
library(scRNAseq)
library(scuttle)
library(scater)

sce.zeisel <- ZeiselBrainData()
sce.zeisel <- addPerCellQC(
    sce.zeisel,
    subsets = list(Mt = rowData(sce.zeisel)$featureType == "mito")
)

qc <- quickPerCellQC(
    colData(sce.zeisel),
    sub.fields = c("altexps_ERCC_percent", "subsets_Mt_percent")
)
sce.zeisel$discard <- qc$discard
plotColData(sce.zeisel, x = "sum", y = "subsets_Mt_percent", colour_by = "discard")
```

- [ ] **Step 3: Add a boundary paragraph**

```markdown
这两个代码块只交付 QC metadata。`total_counts`、`pct_counts_mt`、`discard` 和 QC 图可以提示对象质量和过滤规则，但不能说明某个 cluster 的生物学身份。若要把对象推进到 annotation 或 marker analysis，还需要记录 label 来源、reference、manual review 和样本层级 metadata。
```

- [ ] **Step 4: Run code-block metadata check**

```powershell
rg -n "source_path:|language:|framework:|data_source:|input_object:|expected_output:|validation_status:" book\chapters\03-three-row-model\正文.md
```

Expected: every added code block contains all required metadata fields.

---

### Task 4: Row 2 Spatial Object Audit Case

**Files:**
- Modify: `book/chapters/03-three-row-model/正文.md`
- Modify: `book/chapters/03-three-row-model/index.qmd`

**Interfaces:**
- Consumes: `examples/scst_book_light_example_registry.md`, `patterns/scst_book_light_examples.md`, OSTA `bkg-python-interoperability-chunk-015.R`, OSTA workflow catalog.
- Produces: embedded spatial object audit case.

- [ ] **Step 1: Add Visium object audit prose**

```markdown
空间对象审计是 Row 2 的第二个嵌入案例。`Visium/Visium HD` 的对象不能只检查表达矩阵，还要检查 spot/bin 坐标、image metadata、组织内外标记和平台单位。`examples/scst_book_light_example_registry.md` 将 `STexampleData::Visium_humanDLPFC()` 与 `scanpy.datasets.visium_sge()` 记为 `scst-book-visium-object-audit` 的候选数据入口；OSTA 也提供了从 Space Ranger 输出导入 `SpatialExperiment` 的 reference code。这个案例的教学目标是说明空间对象进入 downstream statistics 前必须先完成坐标和图像层审计。
```

- [ ] **Step 2: Add source-backed OSTA import code block**

```r
#| eval: false
# source_path: materials/markdown/bioconductor_books/OSTA/code/bkg-python-interoperability/bkg-python-interoperability-chunk-015.R
# language: R
# framework: Bioconductor/SpatialExperiment
# data_source: OSTA.data_load("Visium_HumanBreast_Janesick")
# input_object: Space Ranger output directory with h5 count matrix and low-resolution image
# expected_output: SpatialExperiment object imported through VisiumIO::import()
# validation_status: source-backed
id <- "Visium_HumanBreast_Janesick"
pa <- OSTA.data_load(id)
dir.create(td <- tempfile())
unzip(pa, exdir = td)

obj <- TENxVisium(
    spacerangerOut = file.path(td, "outs"),
    format = "h5",
    images = "lowres"
)
spe <- VisiumIO::import(obj)
```

- [ ] **Step 3: Add optional Scanpy object-audit block**

```python
#| eval: false
# source_path: examples/scst_book_light_example_registry.md; patterns/scst_book_light_examples.md
# language: Python
# framework: Scanpy/AnnData
# data_source: scanpy.datasets.visium_sge()
# input_object: AnnData object with spatial coordinates and Visium image metadata
# expected_output: adata.obs / adata.obsm / adata.uns spatial fields reviewed for Row 2 object audit
# validation_status: smoke-planned
import scanpy as sc

adata = sc.datasets.visium_sge()
spatial_keys = list(adata.uns.get("spatial", {}).keys())
obs_fields = adata.obs.columns.tolist()
coordinate_shape = adata.obsm["spatial"].shape
```

- [ ] **Step 4: Add platform-slice boundary paragraph**

```markdown
该案例只说明空间对象是否具备 Row 2 所需字段。spot 或 bin 不等同于单细胞；image metadata 也不是结果解释。只有在记录样本、坐标系统、组织内外过滤、对象转换和 label 来源后，空间对象才适合进入 niche、domain、deconvolution 或 communication 等 Row 3 任务。
```

---

### Task 5: Row 3 Deconvolution And Communication Cases

**Files:**
- Modify: `book/chapters/03-three-row-model/正文.md`
- Modify: `book/chapters/03-three-row-model/index.qmd`

**Interfaces:**
- Consumes: `examples/scst_book_light_example_registry.md`, `patterns/bioinform_code_logic_patterns.md`, OSTA communication chunks, `book/STYLE_GUIDE.md`.
- Produces: Row 3 case prose and source-backed contract/code blocks.

- [ ] **Step 1: Add deconvolution contract case**

```markdown
Deconvolution 是 Row 3 的 contract 型案例。它接收 spatial query、single-cell reference 和 cell type labels，输出 spot/bin 的 cell type proportion matrix 或 mapped label。这个结果可以支持“某一空间单位的组成估计”，但不能直接证明细胞迁移、空间互作或机制驱动。正文应要求读者同时记录 reference 来源、label 层级、query 平台、spot/bin 单位、模型输出字段和未覆盖细胞类型。
```

- [ ] **Step 2: Add deconvolution contract table**

```markdown
| 字段 | 必填内容 | 解释边界 |
|:---|:---|:---|
| reference | 单细胞对象、cell type label、物种和组织来源 | reference label 只限定可估计的 cell type 范围 |
| query | Visium/Visium HD/CosMx/Xenium 对象、坐标和平台单位 | spot/bin/cell 的粒度不可混用 |
| model output | proportion matrix、mapped label、uncertainty 或 score | score 支持组成估计，不支持机制结论 |
| comparison design | sample、slide、condition、batch | 没有样本层级时不能写组间统计结论 |
```

- [ ] **Step 3: Add LR communication source-backed prose**

```markdown
LR communication 是 Row 3 的第二个 contract 型案例。OSTA 的 Cell-cell communication 章节提供了从 CellChatDB 取回 ligand-receptor 数据库、再按 panel 覆盖过滤 LR 对的 source-backed 代码。该案例的重点不是报告某个 LR pair 的生物学发现，而是说明数据库版本、物种、panel coverage、sender/receiver label 和空间邻近定义必须进入结果记录。
```

- [ ] **Step 4: Add OSTA LR retrieval code block**

```r
#| eval: false
# source_path: materials/markdown/bioconductor_books/OSTA/code/img-cell-cell-communication/img-cell-cell-communication-chunk-003.R; materials/markdown/bioconductor_books/OSTA/code/img-cell-cell-communication/img-cell-cell-communication-chunk-009.R
# language: R
# framework: OSTA/SpatialExperiment with reticulate COMMOT bridge
# data_source: OSTA Cell-cell communication source-backed example
# input_object: SpatialExperiment object `spe` with feature names matching the panel and a CellChatDB ligand-receptor table
# expected_output: filtered ligand-receptor database rows covered by rownames(spe)
# validation_status: source-backed
ct <- reticulate::import("commot")
db <- ct$pp$ligand_receptor_database(
    species = "human",
    database = "CellChat",
    signaling_type = NULL
)
names(db) <- c("ligand", "receptor", "pathway", "type")

keep <- apply(db, 1, \(.) {
    rs <- strsplit(.["receptor"], "_")
    lr <- c(.["ligand"], unlist(rs))
    all(lr %in% rownames(spe))
})
db <- db[keep, ]
```

- [ ] **Step 5: Add interpretation boundary paragraph**

```markdown
过滤后的 LR 表只说明数据库条目与当前 panel 或表达对象的覆盖关系。后续若计算 communication score，仍需记录 sender/receiver 分组、空间邻近定义、统计检验和多重校正。没有独立验证时，LR score 只能写成 hypothesis-generating evidence。
```

---

### Task 6: Rewrite Transitions And Keep Language Compact

**Files:**
- Modify: `book/chapters/03-three-row-model/正文.md`
- Modify: `book/chapters/03-three-row-model/index.qmd`

**Interfaces:**
- Consumes: expanded case sections from Tasks 2-5.
- Produces: coherent Chinese academic textbook prose.

- [ ] **Step 1: Use this section order**

```markdown
## 正文展开
### 三行模型的来源边界与章节作用
### 案例总览：同一框架下的五类材料
### Row 1: FASTQ-to-count 与 provenance card
### Row 2: PBMC3K / Zeisel post-count QC
### Row 2: Visium spatial object audit
### Row 3: deconvolution contract
### Row 3: LR communication record
### 输入、输出和 metadata 契约
### route by request 与 platform slice
### 验证状态与可晋级素材
```

- [ ] **Step 2: Enforce paragraph function**

For every subsection, keep this pattern:

```text
Paragraph 1: define the object and route.
Paragraph 2: embed the concrete case.
Paragraph 3: state output and interpretation boundary.
```

- [ ] **Step 3: Remove vague or over-strong phrases**

Run:

```powershell
rg -n "值得注意的是|全面揭示|具有重要意义|突破性|最佳|证明|导致|决定|不是 .+ 而是" book\chapters\03-three-row-model
```

Expected: no hits in newly written prose except quoted policy text if present.

---

### Task 7: Sync Contract Sections And Skill Provenance

**Files:**
- Modify: `book/chapters/03-three-row-model/index.qmd`
- Modify: `book/chapters/03-three-row-model/正文.md`

**Interfaces:**
- Consumes: final body changes from Tasks 2-6.
- Produces: updated contract sections reflecting embedded cases.

- [ ] **Step 1: Update `实例数据与代码`**

Ensure it lists the embedded examples directly:

```markdown
- PBMC3K Scanpy QC: `scanpy.datasets.pbmc3k()`, `AnnData`, `validation_status: smoke-planned`.
- Zeisel Bioconductor QC: `scRNAseq::ZeiselBrainData()`, `SingleCellExperiment`, `validation_status: smoke-planned`.
- Visium object audit: `STexampleData::Visium_humanDLPFC()` / `scanpy.datasets.visium_sge()` / OSTA import snippet, `validation_status: smoke-planned` or `source-backed`.
- LR communication record: OSTA CellChatDB retrieval and panel filtering snippets, `validation_status: source-backed`.
- Deconvolution contract: reference-query metadata table, `validation_status: source-backed`.
```

- [ ] **Step 2: Update `结果解释边界`**

Add one sentence for each embedded case:

```markdown
PBMC3K/Zeisel QC 字段只能说明对象质量和过滤规则；Visium object audit 只能说明坐标、图像和对象字段是否可追踪；deconvolution proportion 只能支持组成估计；LR score 只能作为 hypothesis-generating evidence。
```

- [ ] **Step 3: Update `可晋级素材`**

Add rows for the cases:

```markdown
| PBMC3K / Zeisel QC case | `smoke-planned` | `examples/` | 补齐环境、命令、输出、smoke-test 日志 |
| Visium object audit case | `smoke-planned` / `source-backed` | `examples/` | 补齐坐标字段、image metadata、运行命令、输出摘要 |
| LR communication record | `source-backed` | `patterns/` 或第10章 | 补齐 database version、sender/receiver、邻近定义和统计检验 |
```

- [ ] **Step 4: Review frontmatter `skill_provenance`**

If the implementation substantially uses named skills/plugins in the final prose, add or update provenance entries for:

```yaml
  - skill_name: academic-research-suite
    used_for: prose
  - skill_name: academic-chinese-style
    used_for: prose
  - skill_name: ngs-analysis-router
    used_for: code-template
  - skill_name: life-science-research-router
    used_for: prose
  - skill_name: superpowers:writing-plans
    used_for: prose
```

Only add entries that actually shaped the publishable chapter text, not merely this plan.

---

### Task 8: Validation And Review Gate

**Files:**
- Test: `book/chapters/03-three-row-model/正文.md`
- Test: `book/chapters/03-three-row-model/index.qmd`

**Interfaces:**
- Consumes: completed chapter expansion.
- Produces: validation report for final response.

- [ ] **Step 1: Structural validation**

Run:

```powershell
python scripts\book\validate_book_structure.py
```

Expected:

```text
OK: SCST book structure is valid.
```

- [ ] **Step 2: Wiki and link validation**

Run:

```powershell
python scripts\maintenance\validate_scio_wiki.py
```

Expected:

```text
OK: SCIO wiki structure and local links are valid.
```

- [ ] **Step 3: Test suite**

Run:

```powershell
python -m pytest -q
```

Expected: all tests pass.

- [ ] **Step 4: Quarto availability**

Run:

```powershell
quarto --version
```

If Quarto is available, run:

```powershell
quarto render book --to html
```

If Quarto is unavailable, report the environment blocker and do not treat it as a repository failure.

- [ ] **Step 5: Manual content checks**

Run:

```powershell
rg -n "validated|runner-backed|本地.*成功|运行成功|值得注意的是|全面揭示|具有重要意义|突破性|最佳|证明|导致|决定" book\chapters\03-three-row-model
```

Expected: no unsupported validation claims or over-strong scientific verbs in new prose.

Run:

```powershell
rg -n "#\| eval: false|source_path:|data_source:|input_object:|expected_output:|validation_status:" book\chapters\03-three-row-model
```

Expected: every code block has `eval: false` and the required metadata fields.

---

## Self-Review

- Spec coverage: the plan covers the user's request to expand the current framework, embed cases directly, use actual available examples when present, and keep academic language concise and accurate.
- Placeholder scan: no unresolved placeholder markers or vague test instructions remain.
- Evidence boundary: all planned examples stay `source-backed` or `smoke-planned` unless future runner evidence is added.
- Case embedding: the plan requires direct prose, tables, and code snippets for PBMC3K, Zeisel, Visium, deconvolution, and LR communication rather than only citing paths.
