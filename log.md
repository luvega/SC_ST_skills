---
title: SCIO Project Log
created: 2026-06-21
type: maintenance
status: active
topics: [log, maintenance]
source_files: []
related: []
wiki_role: maintenance
source_count: 0
last_reviewed: 2026-10-03
claims: []
relations: []
---

# SCIO Project Log

## [2026-06-21] init | Project skeleton and Bioconductor ingest pipeline

- Input: user request to initialize a single-cell/spatial code-material base in `E:\Codex_Projects\SC_ST_skills`.
- Output: root LLM Wiki files, raw/wiki/pattern/example/flashcard directories, Bioconductor ingest script, tests, and maintenance validator.
- Scope: prepare OSTA/OSCA ingestion and first-pass code/context extraction.
- Result: initialized project skeleton and reproducible ingest/test/validation scripts.

## [2026-06-21] ingest | Bioconductor OSTA/OSCA material import

- Output: {'workflow_case_count': 69, 'pattern_group_count': 18, 'flashcard_count': 136}
- Versions: current Bioconductor 3.23 metadata resolved `OSTA 1.2.1`, `OSCA 1.22.0`, `OSCA.intro/basic/multisample/workflows 1.20.0`; `OSCA.advanced` is absent/404 in this release.
- Extracted: OSTA 43 pages, 785 code blocks, 244 image records; OSCA 43 pages, 1065 code blocks, 180 image records.
- Code metadata: 1850 snippets total, with language labels and source-context fields in `materials/markdown/bioconductor_books/code_snippets.jsonl`.
- Image status: 420 existing/downloaded local assets and 4 failed upstream Bioconductor sticker GIF links left as external references.
- Validation: `python -m pytest -q` passed; `python scripts/maintenance/validate_scio_wiki.py` passed.
- Generated: `materials/markdown/bioconductor_books/`, `patterns/bioconductor_code_patterns.md`, `flashcards/bioconductor_osta_osca_seed_cards.tsv`.
- Boundary: source code is extracted and classified, not yet locally validated as runnable examples.

## [2026-06-21] ingest | 2025 单细胞空间培训 MinerU 素材入库

- 清点：PDF 133 个，视频 14 个，代码/表格/课件 61 个。
- 视频：移动/隔离到 `media/videos/2025年单细胞空间培训/`，manifest 为 `references/training_2025_video_manifest.csv`。
- MinerU：Markdown 输出位于 `materials/markdown/training_2025/mineru/`；PDF 状态 {'converted': 133}，记录在 `pdf_manifest.json` 和 `mineru_runs.jsonl`。
- 信息抽取：MinerU Markdown 133 个，方法/任务图谱、案例目录、代码模式和闪卡已生成。
- 边界：培训代码只索引分类，尚未作为本地可复现实例运行。

## [2026-06-22] ingest | SCIO unified code library

- 代码单元：1049 个，写入 `materials/markdown/code_library/code_units.jsonl` 和 `snippets/`。
- 代码/工具 mention：24183 条，写入 `materials/markdown/code_library/code_mentions.jsonl`。
- 模块页：14 个，位于 `materials/markdown/code_library/modules/`。
- 边界：所有代码均为源材料抽取态，尚未升级为本地验证示例。

## 2026-06-22 - G Bioinform code logic ingest

- Scanned `G:\Bioinform` read-only.
- Indexed 687 code candidates and generated 12 logic units.
- Duplicate groups: 228.
- Source code remains outside this repository; generated patterns are not locally validated runners.

## [2026-06-22] book | SCST Quarto Book 发布层

- Output: `book/` Quarto Book scaffold, `.github/workflows/publish-book.yml`, project `README.md`, `CONTRIBUTING.md`, `CITATION.cff`, and `LICENSE`.
- Scope: public-facing online methods handbook for SCST with chapter frontmatter, validation badge language, GitHub Pages workflow, and local book-structure validator.
- Boundary: the book publishes curated prose, lightweight code metadata, and source-backed case summaries; raw PDFs, videos, image mirrors, archives, and rerun outputs remain local provenance layers unless explicitly promoted.

## 2026-06-22 - Wolai revised course ingest

- Ingested final Wolai page `orKswgbfNbH4deAxcn43KW` as the SC00 revised course source.
- Generated 17 page Markdown files and 334 unique blocks in raw page tree JSON.
- Added course explanation anchors for `G:/Bioinform` code logic without changing local validation status.
- Images were not mirrored; image provenance remains metadata-only.

## [2026-06-22] ingest | wolai SP00 空间转录组课程素材入库

- wolai 页面：41 个，原始 API 位于 `materials/raw/wolai_sp00/pages/`。
- 附件：4 个，下载状态 {'downloaded': 4}。
- 百度网盘：blocked-missing-cookie，manifest 为 `outputs/wolai_sp00/baidu_download_manifest.json`。
- 派生层：`materials/markdown/wolai_sp00/`、`knowledge/sources/Wolai_SP00_Spatial.md`、`knowledge/methods/wolai_sp00_method_map.md`。
- 边界：网盘下载内容、大附件和课程代码仍为 local-only/source snippet，未声明本地可复现。

## [2026-06-22] maintenance | material inventory gate

- Added `scripts/maintenance/catalog_new_materials.py` to scan source/material/code/book layers, compare against a local baseline, and write JSON plus Markdown reports.
- Added `references/material_inventory_workflow.md` and linked the gate from `scst/SKILL.md`, `scst/references/source-map.md`, `scst/references/validation.md`, `README.md`, `CONTRIBUTING.md`, and `AGENTS.md`.
- Initialized local baseline at `outputs/maintenance/material_inventory/material_inventory_baseline.json`; current refreshed scan covers 9191 files and the report has 0 new/changed/removed files.
- Boundary: generated inventory reports and the default baseline live under `outputs/maintenance/material_inventory/` and are local-only unless manually reviewed and promoted.

## [2026-06-22] maintenance | K-Dense external skill audit

- Added `scripts/maintenance/audit_kdense_skills.py` to scan K-Dense `scientific-agent-skills` frontmatter and route selected skills into SCST analysis, downstream interpretation, and book visual communication layers.
- Generated local-only audit outputs under `outputs/maintenance/external_skill_audit/` from commit `209390194c85b3466259853417eeac81ea4f0976`; observed 147 upstream skills and audited 17 SCST-relevant candidates.
- Added `references/kdense_skill_audit.md` and `scst/references/external-skill-routing.md`.
- Updated book visual rules for `local-run output`, `source-backed schematic`, `generated schematic`, and `generated infographic`; generated visuals are book communication artifacts, not validation evidence.

## [2026-10-03] integration | 25章教材、代码检索与分析规划 skill

- 按已确认方案完成25章方法稿和同步 Quarto 页面；56个旧方法专题迁入核心，11个维护专题集中附录。重构前119个仓库文件已快照，旧12章的24个正文文件与该快照逐字节一致。
- WorkBuddy 原始快照2029文件；388份派生 Markdown 保留英文、译文、转录和整理稿身份，OSTA版本并存。原始文件及完整课程保持本地。
- 统一代码索引5007条元数据、4977个检索候选、85方法卡、27闪卡，原1049 ID保留。六个核心适配脚本已实测，其余5001条仍保持 source-extracted-not-validated。
- 仓库 scst 通过全局 Junction 从其他研究项目检索和生成未执行方案；默认方案位于当前项目 docs/analysis_plans/，来源冲突和设计缺项显式保留。
- 用户指定 personal-writing-style、shuorenhua、sepia，已逐章审校并记录保护项；个人档案仅覆盖基金候选观察，本轮不宣称拟合教学个人风格。使用记录见 references/writing_skill_provenance.md。
- 六项 R/Python 固定数据实例及三组跨语言核对通过；95项项目测试、结构/sync/wiki/skill/外部审计通过。公开HTML36页、旧网址导航12页；5144本地链接无失败，14个精选下载文件及ZIP与维护源一致。
- 运行状态限定于PBMC基础、Kang八供体配对pseudobulk和单切片Visium基础；专项、联合建模及其生物学结论没有因此获得验证。本轮完成本地渲染，未对外发布。
- 交付入口：[实施交付说明](实施交付说明.md)。快照、来源缺口、全部运行产物与审查记录保留 outputs/ 本地目录。
