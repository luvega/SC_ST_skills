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

## [2026-10-03] teaching-rewrite | 第6章详细样章与素材使用台账

- 在专用分支保存重写前仓库、来源索引、代码索引及本地发布页面快照。按新计划先交付第6章，等待样章反馈后再推进第10、17章和全书。
- 第6章沿实验采样、矩阵手算、方法假设、双语言操作、真实图表、排错与练习展开；补入旧稿方法和来源案例，七幅自制图、十组练习答案与完整R/Python脚本已配套。
- 逐知识点素材台账56项，涉及16份来源身份；保留原书、译文、旧稿和课程转录的关系，逐项记录采用位置、重复合并去向或不采用理由。本轮不声称已审完全部388份材料。
- 固定PBMC两语言读取、QC、总量归一化、log1p及对象一致性检查通过。SCT最终对象检查通过，但原生拟合有迭代上限和NaN警告，收敛待核验；来源专题继续标为未本地运行。
- 旧生成器仅允许本地迁移预览，停止覆盖现行正文。正文同步、素材台账、wiki、书籍结构、skill和107项测试通过；本地HTML渲染36页，5306个本地链接检查通过。
- 页面复核：七图加载、23个公式无渲染错误，练习答案可展开；代码下载及ZIP与维护源一致。技术检查与读者教学审阅分开记录，当前状态为pending-user-sample-review。
- 交付入口：[第6章详细样稿交付审阅记录](references/teaching_reviews/ch06_delivery_review.md)。本地预览已准备，公开网站待全书审阅后统一更新。

## [2026-10-03] teaching-calibration | 第10/17章详细教程与全书逐节方案

- 用户认可第6章实际教学标准后，保存仓库和发布页面快照，按同一标准展开第10、17章。两章有完整背景、手算、双语言分步操作、12幅教学图及24道带理由练习；历史十二章保留。
- 95条逐知识点记录连接来源位置、版本/hash、正文、图表、代码与练习。保留原书、译文、原始转录和整理稿身份；配对设计、过滤及SpaceTrooper版本/阈值分歧有明确处理理由。
- 四份教学脚本实际运行；Kang保留八供体ctrl/stim，R/Python聚合counts逐元素差0，模型秩9；Visium 4992 spots的counts、坐标、图像、scalefactors与QC一致。页面四条语言路线也从新会话连续运行并核对；分开保留语言日志，来源专题仍未运行。
- 下载脚本/helper及精选ZIP与维护源和实测记录核对；方法卡、案例目录与skill内部来源图同步。旧代码ID、5007条JSONL索引及检索接口保持稳定。
- 正文同步、三份台账及来源hash、wiki/book/skill检查通过；113项测试通过；本地HTML36页，5531处本地链接无失败。浏览器五图/七图、45/63个公式正常，练习答案可展开。
- 建立25章200项知识点的逐节方案、前置关系与连续案例。第10/17章内容审阅待反馈，其余22章仍待详细改写；当前没有将阶段样稿视为全书完成。公开网站按已批准计划待全书验收后统一更新。
- 交付入口：[第10与17章详细样稿审阅记录](references/teaching_reviews/ch10_ch17_delivery_review.md)。运行对象、日志、快照、截图和验收记录保留本地outputs目录。

## [2026-12-11] skill | 设计核对、平台筛选与实测证据

- 检索与规划共用任务和平台判断。方案按单张样本表、目标细胞类型及明确对比检查供体覆盖。检索结果作为参考，配对和非配对项目给出不同的设计核对步骤。
- 历史实测与当前文件证据分别显示。普通检索核对清单、脚本和文件存在性，`--verify-files` 复用原运行检查核对实际输入和输出的哈希。
- 第 6、10、17 章六条教学路线可按 ID 查找，并保留案例限定与 SCT 收敛限制。公开索引继续保留原代码 ID。无匹配脚本时可查阅对应来源。
- 本轮改动与验收在本地完成。输入示例、反例复跑和干净公开副本的记录保存在 `outputs/maintenance/scst_pstack_implementation_20261211/`。

## [2026-12-11] skill | 代码候选形态与前五条核查

- 按可定位的入口、Notebook 出处和前置上下文标注代码形态。检索跳过文件目录、单独插图与已识别的抽取残缺，记录条目和原因后顺次补位。Python 静态解析不导入模块或运行分析。
- 核查常用单细胞、差异分析与空间任务的前五条。结果及 R 静态解析记录保存在 `outputs/maintenance/scst_candidate_forms_20261211/`。候选形态与执行验证继续分别记录。

## [2026-12-11] skill | Python 空间平台示例

- 补入 Xenium 细胞表质控、CosMx RNA 细胞与 FOV 质控，以及 Visium HD 分割输出核查和 H&E 图块核分割。来源、输入契约、命令和验证限度见[空间平台示例](examples/spatial/README.md)。
- 本地用三份公开平台输入核对计数、标识符和导出结构。原始数据与运行产物位于 `outputs/maintenance/scst_spatial_python_20261211/`，公开仓库提供维护脚本和固定输入记录。

## [2026-12-11] 教材 | Visium HD 从 H&E 掩膜到细胞计数

- 用同一份 10x Tiny Mouse Brain 数据重跑 StarDist，通过 crop/fullres 变换和 bin 中心归属汇总稀疏矩阵。用同一图块对照预测与官方覆盖，再用整份 raw 2 µm 输入和官方映射逐元素重建官方过滤矩阵。
- 第 17 章新增手算、步骤、同框读图和固定数据记录。案例 ID `scst-spatial-visium-hd-bin-to-cell-python`。本地验收保存在 `outputs/maintenance/visium_hd_chain/`。

## [2026-12-11] 教材 | Visium HD 多图块扩张敏感性

- 在同一 10x 开发切片的三个核心框比较 0、2、4、8 µm。每个框分别做独立推断和有缓冲区推断，再固定同一掩膜拆开扩张边缘效应。
- 同范围对照 Space Ranger，独立逐项复算 42 份稀疏矩阵并核对守恒。第 17 章新增对照图、用法和边界，固定输入记录见 `scst-spatial-visium-hd-tile-sensitivity-python`。

## [2026-12-12] 教材 | Visium HD 整张供图的拼接与计数核对

- 从同一 10x 开发归档推断全部 132 个重叠图块，核对核心覆盖、跨块核标签与每个组织内 bin 的唯一归属。接缝对照和计数分别使用对应范围的 Space Ranger 输出。
- 在 32,285 个 feature 上精确核对原始计数和去向，并逐项重建官方原始、过滤细胞矩阵。第 17 章新增步骤、对照图和证据边界，检索案例 ID 为 `scst-spatial-visium-hd-whole-stitch-python`。本地验收保存在 `outputs/maintenance/visium_hd_whole/`。

## [2026-12-12] skill | CAF 空间亚型和泛癌 TME 图谱两项研究

- 校对用户提供的两篇论文 PDF，以及作者公开的原文、补充方法、代码版本和数据入口。研究方法卡和移用步骤经检索与方案命令读取，独立于本地可执行代码候选。
- [Cancer Cell 路线](scst/references/study-caf-spatial-2025.md)保留作者代码按申请提供的状态，SCST 以模拟坐标核对独立编写的 CAF 邻域向量脚本。[Nature 路线](scst/references/study-nature-11270-2026.md)固定 scTME v1.1.1 并记录对象、数据及移用条件。

## [2026-12-12] skill | 泛癌 TLS 成熟分期与组织位置

- [Science 方法卡](scst/references/study-tls-atlas-2026.md)按已有注释表、空间表达或 H&E 分流。检索和方案保留作者固定提交、脚本入口、许可和分模块验证状态。
- 在作者 CRC 表直接运行图 5C 的计数与比例计算。SCST 的独立 [R 示例](examples/studies/tls_maturation_by_section.R)用三张原始注释表核对了 33 张切片、145 个 TLS 的分母及汇总。输入哈希与检查范围见[运行记录](examples/studies/tls-maturation-validation.json)。

## [2026-12-12] 教材与 skill | H&E 局部检测与两步分期

- [第 24 章](book/chapters/24-spatial-joint-case/正文.md#sec-ch24-tls-he)增加 TCGA-LUSC 局部检测、原图坐标演算、两种裁图和两步分期。第 17 章从图像坐标处衔接。[来源台账](references/teaching_coverage/ch24.md)按知识点记录取舍。
- [实测](examples/studies/tls-he-validation.json)覆盖三张作者示例和同一处的两个裁图。两份作者脚本与 SCST 逐项核对了十组分数顺序及两位小数。窗口按公开标注预选，尚无整片盲检或独立成熟分期评估。
- [检索](scst/references/retrieval.md)区分 `tls-he` 和 `tls-table`。生成方案可用 `--verify-files` 只读核对文件，当前项目仍保持未执行状态。此次只在本地验收。

## [2026-12-12] 第 24 章与 scst | 肺鳞癌 H&E 整片 TLS

- [整片实例](book/chapters/24-spatial-joint-case/正文.md#sec-ch24-tls-whole)延续 TCGA-56-8628。先按图像选窗，整片合并概率后再按结构裁图分期，人工轮廓只用于事后对照。[两张表和运行说明](examples/studies/tls-he-whole.md)配有[逐项记录](examples/studies/tls-he-whole-validation.json)。
- 115 个窗口覆盖掩膜内 38,897,680 个像素。3 次局部检出归入一个全局候选。人工标注匹配 1 个，交并比 0.610892，未匹配预测和未匹配标注均为 0。模型预测 P-TLS。作者同片 E/P/S 也是 0/1/0，缺少独立成熟分期真值。
- 随书版从原片重跑，115 份窗口概率与两张表均逐字节相同。`tls-he-whole` 独立于单窗 `tls-he` 和已有分期表 `tls-table`。本轮仅本地验收。
