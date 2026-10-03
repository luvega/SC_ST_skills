# SCST Book Style Guide

SCST uses a restrained Chinese academic style. The reader should see what source supports each method, what the code expects, and what the result can claim.

## Voice

- Use Chinese for explanations.
- Preserve English package names, function names, object classes, datasets, assays, and file formats.
- Prefer short paragraphs with one main claim.
- Use direct verbs such as "记录", "检查", "区分", "比较", and "标注".
- Avoid filler phrases and broad claims.

## Evidence Boundary

Use these verbs consistently:

| Evidence level | Use |
|:---|:---|
| Direct local run | "本地 smoke test 显示" |
| Source-backed code | "OSTA/OSCA 提供参考代码" |
| Course anchor | "SC00/SP00 课程将该任务定位为" |
| Interpretation | "该结果提示" or "该结果支持" |
| Unverified mechanism | "仍需验证" |

Do not turn correlation, enrichment, co-localization, deconvolution, ligand-receptor score, AUCell score, UMAP position, or trajectory order into causal claims.

## Figure Source Labels

Use one source label for every book figure:

| Figure source | Use |
|:---|:---|
| `local-run output` | A figure generated from local code, data, and a recorded command or runner. |
| `source-backed schematic` | A Mermaid or hand-authored schematic derived from SCST source summaries. |
| `generated schematic` | An AI-generated mechanism, platform, or workflow diagram reviewed by a human. |
| `generated infographic` | An AI-generated teaching or chapter-summary visual reviewed by a human. |

For generated schematics and infographics, record prompt, source brief, tool/skill, date, review status, and whether real data appear in the image. Generated visuals communicate concepts; they do not validate results.

## Code Blocks

Every code block should carry enough metadata for review:

```yaml
source_path:
language:
framework:
data_source:
input_object:
expected_output:
validation_status:
```

Default to `eval: false` in Quarto. Switch to executable chunks only after environment, data, command, and smoke-test result are recorded.

## Chapter Pattern

Each core chapter should answer:

- Which SC00/SP00 lesson anchors the topic?
- Which OSCA/OSTA material backs the object or code pattern?
- What should the reader learn?
- Which public or source-bundled example data illustrates the method?
- What must not be claimed from the example?
- Which pattern, example, or flashcard can be promoted next?

## Research-task edition and prose source

The active edition has 25 chapters, listed in `references/scst_chapters.json`. Write the study question, input objects and metadata, method assumptions and choices, steps, expected outputs, checks, failures, and permitted interpretation. A required contract heading does not replace method prose.

Quarto Book creates the numbered chapter title from YAML. The editable source H1 has `.unnumbered .scst-body-title` and is removed only during rendering by `filters/single-chapter-title.lua`, preventing a second H1 from incrementing the counter. Supporting pages carry `.unnumbered` in both YAML title and source H1. For Quarto1.9.38 their YAML values use `title: "# Page title {.unnumbered}"`: the bundled title parser requires the leading `# ` to recognize attributes; Book output then strips it. Their numbers must not shift the approved core ids 1–25. This layout filter executes no analysis.

`正文.md` starts at `# title`, without YAML, and is the editing surface. The qmd body must match it exactly; YAML holds source and method relations. Run the sync checker and book validator after edits. The twelve earlier chapter folders remain unchanged legacy sources; publish only the explicit render whitelist.

Course transcripts and complete translated/source books remain local-only. Use official URLs for public references. Managed paths are literal provenance text or YAML, never public download links. Preserve effective prior prose/code and source citations, while qualifying historical chapter numbers, source-output examples and environment failures.

## Actual writing review and provenance

The 2026-10-03 drafts applied the available local `academic-chinese-style` and `no-ai-slop` instructions. `remove-ai-flavor` and `stop-slop` files were unavailable; concrete manual checks from book/AGENTS were applied without recording fictitious skill execution. Remove generic narration, slogans and filler while preserving citations, terms, counts, uncertainty and code states.

The user then selected `personal-writing-style`, `shuorenhua`, and `sepia` for explanations. Review existing text as technical documentation/tutorials: diagnose before editing, use minimal changes, and preserve useful ordinary sentences and the required method structure. Make abstract instructions concrete; do not add anecdotes, invented results, or casual language to manufacture a voice. The personal profile currently covers Chinese grant applications only, so it does not establish teaching-prose preferences. See `references/writing_skill_provenance.md` for actual files, scope, and review evidence. This review records expression quality, not scientific or execution validation.

## Fixed-data validation

Six `scst-core-*` cases are `smoke-tested-fixed-input` only after matching the public validation record and code/input/helper hashes. Keep inline source snippets at their own `source-backed`/`smoke-planned` state. Basic PBMC, paired Kang pseudobulk and single-section Visium do not validate trajectory, GRN, spatial domain/niche, deconvolution, registration, communication or multimodal methods.

For paired Kang use eight donor blocks and `~replicate+label`; 16 donor-condition samples are not 16 independent people. PBMC and Visium cannot substitute for biological repeats. Source, license, promotion and maintenance procedures are centralized in appendix05; chapter25 focuses on actual retrieval, plan generation and template use.
