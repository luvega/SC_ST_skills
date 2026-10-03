# SCST Book Agent Rules

These rules apply inside `book/`. The repository root `AGENTS.md` remains the source of truth for the whole SCST workspace.

## Book Role

`book/` is the public-facing Quarto layer. It may contain curated prose, lightweight code examples, source-backed tables, and links to managed knowledge layers. It must not contain raw PDFs, videos, large image mirrors, hidden local data, or rerun outputs.

## Chapter Contract

Every active core chapter listed in `references/scst_chapters.json` must contain `本章分节大纲` before the contract sections. The user approved the 25 research-task chapters on 2026-10-03; their method prose can be expanded within that scope. The original twelve directories are immutable legacy sources, outside the render/navigation whitelist; historical qmd/body differences are not repaired in place.

For each chapter directory, keep the publishable Quarto source in `index.qmd` and also maintain a sibling `正文.md` containing the body-only Markdown from the chapter title onward. Use `正文.md` as the lightweight editing surface for future prose updates, then sync approved body changes back into `index.qmd` without changing YAML frontmatter unless the task explicitly requires it.

Every core chapter must also contain these six contract sections:

1. `课程来源`
2. `参考来源`
3. `学习目标`
4. `实例数据与代码`
5. `结果解释边界`
6. `可晋级素材`

Code blocks must state `validation_status`. Use `source-backed` or `smoke-planned` unless a runner log or smoke-test output exists.

Run `python scripts/book/sync_chapter_bodies.py --check` after editing active prose. Use `--write` to copy approved body changes into qmd without changing YAML. Never synchronize every folder indiscriminately. `project.render` must explicitly list public pages and `execute.eval` remains false.

Align chapter content with `scst/SKILL.md`: route material through `source-map`, `workflow-routing`, `entry-schema`, `code-promotion`, and `validation` before promoting snippets or examples.

## Source Handling

- Use SC00 and SP00 Wolai materials as course anchors.
- Use OSCA/OSTA as reference code and object-system sources.
- Keep raw source files immutable.
- Do not copy raw book images into `book/` unless a later review explicitly promotes the asset.
- Do not state that a source snippet is locally validated without smoke-test evidence.
- WorkBuddy 2026 raw snapshots, full translated books and course transcripts are local-only provenance. Keep their paths in YAML/manifests or literal text, not public hyperlinks. Public prose uses authored Chinese method descriptions, official source URLs and selected code/assets.
- Source management, licensing, code promotion and maintenance detail belongs in appendices. Chapter25 teaches research users how to retrieve, plan, review and use templates.

## Textbook Writing Workflow

When drafting or expanding textbook chapters, work in this order:

1. Route the topic through `scst/SKILL.md` and `scst/references/workflow-routing.md`.
2. Identify source anchors from SC00/SP00, OSCA/OSTA, source summaries, method maps, pattern seeds, or case registries.
3. Write or update the chapter outline before expanding prose.
4. Save or refresh the chapter body in the same chapter directory as `正文.md`.
5. Add code blocks only with `source_path`, `data_source`, `input_object`, `expected_output`, and `validation_status`.
6. Add diagrams, schematics, or infographics only after a source-backed text brief exists.
7. Run the chapter prose through the anti-AI flavor gate before treating the draft as ready for review.
8. Record which local or external scientific skill contributed to writing, citation checking, diagramming, visual design, or prose cleanup when that contribution is material.

Keep the public textbook as a teaching and review layer. Do not use book prose to bypass `patterns/`, `examples/`, `flashcards/`, or `scst/references/` promotion rules.

## External Scientific Skill Bridge

K-Dense `scientific-agent-skills` and local scientific skills may support textbook writing only through curated routing. Use `scst/references/external-skill-routing.md` and `references/kdense_skill_audit.md` before applying an external skill.

| Textbook task | Preferred skill route | Allowed output | Boundary |
|:---|:---|:---|:---|
| Literature framing and source synthesis | local `literature-review`, `academic-research-suite`, `scientific-critical-thinking` | source map, claim-evidence notes, chapter framing | Do not invent missing citations, mechanisms, sample sizes, or evidence strength. |
| Chinese method explanations | user-selected `personal-writing-style`, `shuorenhua`, `sepia`; local `academic-chinese-style` and `scientific-writing` when appropriate | concrete Chinese method prose and restrained review | Use a matching personal corpus only when available; preserve package names, object classes, citations, paths, and validation labels. |
| Citation metadata and bibliography checks | `citation-management` | DOI/BibTeX/citation metadata checklist | Citation checks support references; they do not validate analysis results. |
| Structural chapter diagrams | `markdown-mermaid-writing` | Mermaid diagram source in `.qmd` | Mermaid is the default editable source for workflows and object maps. |
| Real-data figures | `bioinformatics-figureya-plotting`, `scientific-visualization`, K-Dense `matplotlib`/`seaborn` as reference | plot code or figure brief tied to data and command | Real-data figures require data path, command, output path, and validation status. |
| Concept schematics | `scientific-schematics` | generated schematic after source-backed brief | Must record prompt, source brief, tool/skill, date, and human review status. |
| Chapter summaries or teaching visuals | K-Dense `infographics` as external reference | generated infographic brief or reviewed asset | Infographics are communication aids, not evidence, validation, or copied paper figures. |

Do not install, mirror, or paste external K-Dense skill bodies into the book. Use only the project-level audit summaries and local skill instructions. If an individual K-Dense skill materially shapes publishable content, record skill provenance in the chapter source notes or the relevant `references/` page.

## Skill Provenance

Use this compact record when a scientific skill contributes materially:

```yaml
skill_provenance:
  skill_name:
  source: local | K-Dense scientific-agent-skills | other
  source_path_or_url:
  used_for: prose | citation | code-template | mermaid | schematic | infographic | figure
  date: YYYY-MM-DD
  output_status: draft | reviewed | rejected | promoted
  evidence_boundary:
```

Generated prose, diagrams, schematics, and infographics must remain editable and reviewable. They cannot replace SCST source provenance, smoke tests, runner logs, or citation metadata.

## Visual Asset Contract

Book figures must use one of these source labels:

1. `local-run output`
2. `source-backed schematic`
3. `generated schematic`
4. `generated infographic`

Generated schematic and infographic files should live under `book/assets/generated/` only after review. Each generated visual needs a prompt/source brief, tool or skill name, generation date, human review status, and a flag for whether it contains real data.

Use Mermaid as the default source for structural diagrams. Use generated schematics or infographics for concept diagrams, platform comparisons, workflow summaries, and teaching visuals only when they improve the book. They must not replace real-data plots, imitate copyrighted paper figures, or serve as evidence for local analysis results.

## Writing Rules

- Write Chinese-facing explanations with English package, function, class, and dataset names preserved.
- Separate observed outputs, inferred interpretation, and required validation.
- Avoid promotional claims such as "突破性", "全面揭示", "最佳", or "普遍适用".
- Prefer concrete data structure and method constraints over generic statements.

## Anti-AI Flavor Gate

The user selected `personal-writing-style`, `shuorenhua`, and `sepia` on 2026-10-03. Read their actual local instructions and applicable references before reviewing explanations. The current personal profile contains Chinese grant-application candidate observations, with no confirmed teaching-prose rules. Use the method handbook's register, the current text, and the user's explicit requirements; do not claim a learned teaching voice or scan unrelated private writing. For existing chapters use the technical-document/tutorial route, minimal refactor, and record the complete defect list before edits. For new text use the write route. Keep required chapter sections and necessary scientific comparisons. Record actual use in `references/writing_skill_provenance.md` and chapter metadata.

Available `academic-chinese-style` and `no-ai-slop` supported the initial draft. `remove-ai-flavor`/`stop-slop` were unavailable; do not claim they were executed. These earlier facts remain in the provenance record rather than becoming a prerequisite for the user-selected review.

The gate has three goals:

1. Keep the prose restrained, specific, and evidence-led.
2. Remove AI-patterned phrasing, filler, generic transitions, dramatic contrast, slogan-like sentences, and narrator-from-a-distance voice.
3. Preserve all source boundaries, technical names, paths, citations, object classes, validation labels, and claim limits.

Apply these checks during prose cleanup:

- Cut throat-clearing and meta narration such as "本章将带你", "接下来我们将", "值得注意的是", "这一点很重要", and similar setup phrases unless the sentence records a required chapter contract.
- Replace vague claims such as "具有重要意义", "全面呈现", "系统揭示", "深度解析", and "提供全景视角" with the specific object, method, comparison, or evidence boundary.
- Avoid formulaic pivots such as "不是 X, 而是 Y" when a direct statement works. State the positive claim directly.
- Avoid pull-quote style sentences. A textbook paragraph should teach a concrete distinction, decision rule, or boundary.
- Keep paragraphs focused: one paragraph handles one function, such as source, concept, step, judgment, boundary, or transition.
- Use active subjects where possible. Prefer "读者检查 metadata" or "本章记录 validation_status" over abstract phrases such as "边界被建立" or "判断得以形成".
- Do not delete scientific hedging that protects evidence boundaries. Keep phrases such as `source-backed`, `smoke-planned`, `仍需验证`, `提示`, and `支持` when they carry validation meaning.
- Do not remove package names, function names, object classes, dataset names, file paths, citation keys, YAML fields, code metadata, or `validation_status`.

When the pass materially shapes a chapter, record the actual skill files read and applied, their paths and dates. This edition records the initial `academic-chinese-style`/`no-ai-slop` pass and the user-selected `personal-writing-style`/`shuorenhua`/`sepia` review separately. Prose cleanup does not validate code, figures, biological claims or source snippets.

## Validation

Run these checks after changing `book/`:

```powershell
python scripts\book\validate_book_structure.py
python scripts\maintenance\validate_scio_wiki.py
python -m pytest -q
```

Run `quarto render book --to html` only when Quarto is installed.
