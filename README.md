# SCST Single-Cell/Spatial Code Material Base

**[第一次用 `$scst`？从一条提问开始，跟着 8 行样本表核对配对和批次](docs/scst.md)**

SCST 面向有生物医学背景、掌握少量 R/Python 的研究分析用户，整理单细胞、单核 RNA、空间转录组及成像空间组学的方法与代码。可以按研究任务查代码、阅读25章方法教材，或在研究项目中用 `$scst` 生成分析方案。

仓库保留本地素材和派生 Markdown 的来源，整理可复用的 R/Python 模式、案例与闪卡，并将精选内容组织为 Quarto 在线教材。

[在线教材](https://luvega.github.io/SC_ST_skills/) · [源码仓库](https://github.com/luvega/SC_ST_skills) · [发布记录](https://github.com/luvega/SC_ST_skills/actions/workflows/publish-book.yml)

## 主要入口

| 路径 | 用途 |
|:---|:---|
| `materials/` | 原始与派生素材；大型原始文件保留在本地，公开使用前须单独选定。 |
| `knowledge/` | 来源摘要、方法笔记和维护记录。 |
| `patterns/` | 可复用代码候选及经过审查的模式。 |
| `examples/` | 候选案例与有运行记录的示例。 |
| `flashcards/` | 简短的检索卡。 |
| `scst/` | Codex skill：查来源、选择分析路线、生成方案并记录条目状态。 |
| `book/` | 公开 Quarto 教材的源文件。 |

## 教材

在线教材的源文件位于 `book/`。2026-10-03版按研究任务安排25章，任务、来源与章节迁移的对应记录在 `references/scst_chapters.json`。原12章稿件保留为历史来源。

编辑各章同目录下的 `正文.md`，再同步到 `index.qmd`。用 `python scripts/book/sync_chapter_bodies.py --check` 检查两份正文是否一致。

本地预览与渲染：

```powershell
quarto preview book
quarto render book --to html --no-execute
```

渲染前运行 `python scripts/book/stage_core_downloads.py`，准备精选脚本下载。渲染后运行 `python scripts/book/build_legacy_navigation.py`，为旧章网址添加迁移导航。课程全文、译文、镜像图片、原始数据和运行日志保留在本地来源层。

## 在研究项目中使用 `$scst`

[研究者使用指南](docs/scst.md)提供可复制的提问、跨项目命令、筛样前后的核算示例和排错方法。

运行 `./scripts/install_scst_skill.ps1` 建立本机 Codex skill 的目录联接。全局入口指向仓库维护的同一份 skill；它读取中心代码库，将方案写入当前研究项目。

**咨询具体课题时，先指定交接材料。** 例如「请用 $scst，先读项目 README 和样本表。刺激后 CD8 在 T 细胞里的份额怎么比？先核对分母和完整供体对数，只讨论，不写文件。」交接说明里写明哪些文件还没收到，能避免把计划交付的图像或坐标当作现有数据。

如果希望同一项目的简短咨询也先读资料，可以在本仓库运行 `./scripts/install_scst_skill.ps1 -CodexDirectory 'E:/Research/CurrentProject/.agents'`。先换成实际研究项目路径，确认联接可用后，在该项目的 `AGENTS.md` 中酌情加入下段。保留原有规则，只有全局入口时请使用上面的直接提问方式。

> 项目中涉及单细胞、空间组学研究判断或选图咨询时，先读 .agents/skills/scst/SKILL.md 和项目的 README，再回答。仅翻译、普通排版、通用绘图以及服务器问题不触发。尊重用户对执行、检索和文件写入的限制。

**只核对设计**时，下面的例子假设每名供体每个条件有一行 CD8 记录。`n_cells` 是该样本的 CD8 细胞数，`t_pool` 是同一样本中项目定义的 T 细胞总数。执行前按实际表替换列名与组名。

```powershell
python scripts/create_analysis_plan.py --project E:/Research/CurrentProject --check-design --goal "刺激后 CD8 在 T 细胞里的份额" --task composition --metadata subsets.csv --target-cell-type CD8 --contrast ctrl stim --count-col n_cells --denominator-col t_pool
```

若问有多少份样本检出 CD8，换用 `--task sample-detection`。各组分母包含本组所有可评价样本。若只比较完整配对，须按供体取两组可评价名单的交集。母群大于零时，目标数为零表示未检出。分母为零或记录不完整时，另列原因。命令仅核对样本表，计数来源与细胞注释仍需查原始记录。

只读检索：

```powershell
python scripts/query_code_library.py --query "供体配对 pseudobulk" --task pseudobulk --language R --json
```

生成方案初稿：

```powershell
python scripts/create_analysis_plan.py --project E:/Research/CurrentProject --goal "供体配对差异分析" --task pseudobulk --language R --metadata metadata/samples.tsv
```

Skill 先核对实际输入、样本设计和代码上下文，再完善方案，说明主路线及备选的适用条件。缺失信息保留为未决项。生成方案不执行分析；新适配代码与本地实测脚本分别记录状态。

## 核心实测

精选原创脚本位于 `examples/core/`。Python 与 R 分析环境和素材入库工具分开维护。两语言使用相同原始输入，检查 PBMC3K 基础流程、Kang 供体配对 pseudobulk，以及 breast Visium 的对象、坐标和 QC。数据、依赖、命令、输出与运行 manifest 保存在本地 `outputs/core_validation/`。

这些小数据实例的结果只支持实际测试范围。来源中的 GRN、轨迹、解卷积及其他平台代码，须单独运行后才能更改验证状态。

GitHub Pages 配置位于 `.github/workflows/publish-book.yml`。该工作流渲染 `book/`，并将 `book/_book/` 部署为 Pages 产物。

## 来源与公开使用

培训 PDF、视频、镜像图片、大型档案和重运行输出用于追溯来源，保留在本地。公开发布或推送前须单独审查并选定小型资产。

公开仓库提供25章教材、方法卡、来源登记和精选原创脚本。`public_code_units.jsonl` 保留5,007条代码的身份、来源版本、任务及对象信息，不包含第三方代码预览或正文上下文。完整索引、源代码抽取和课程全文留在维护者本地；克隆公开仓库不能取得这些来源内容。

检索优先读取本机完整索引。只有公开文件时，输出注明 `index_scope: public-metadata`。公开副本提供六个核心脚本、第 6、10、17 章的六条教学路线及 [Python 空间平台示例](examples/spatial/README.md)。遇到代码缺口时，查看 `source_hints` 给出的官方或原始来源。固定输入案例显示历史实测状态及本机证据检查结果。用 `--verify-files` 核对本机输入与输出的哈希。用法见 [SCST 检索接口](scst/references/retrieval.md)。

维护者更新完整索引后，运行 `python scripts/maintenance/export_public_code_index.py`，再用 `--check` 确认公开元数据与本地来源事实一致。方法卡中的本机源码路径用于本地追溯；公开读者使用教材中的随书脚本或官方来源入口。

来源代码先作为参考；有 runner 或 smoke test 记录后，才能注明本地验证。

## 素材清点

新增素材或原创代码后，先生成差异报告，再更新 `scst/`：

```powershell
python scripts\maintenance\catalog_new_materials.py --write-report
```

审查 `outputs/maintenance/material_inventory/new_materials_report.md`。确认可以作为后续比较基准后，再运行：

```powershell
python scripts\maintenance\catalog_new_materials.py --write-report --write-baseline
```

清点文件默认位于 `outputs/`，只在本地存放。

## 外部 skill 审查

SCST 将选定的 K-Dense skill 作为分析、解释、绘图和教材图示的外部参考：

```powershell
python scripts\maintenance\audit_kdense_skills.py --write-report
```

本地报告写入 `outputs/maintenance/external_skill_audit/`。选择规则记录在 `references/kdense_skill_audit.md` 和 `scst/references/external-skill-routing.md`。

## 检查

```powershell
python scripts\maintenance\catalog_new_materials.py --write-report
python scripts\maintenance\audit_kdense_skills.py --write-report
python scripts\maintenance\validate_scio_wiki.py
python scripts\book\validate_book_structure.py
python scripts\book\sync_chapter_bodies.py --check
python -m pytest -q
python -X utf8 C:\Users\xsui\.codex\skills\.system\skill-creator\scripts\quick_validate.py scst
python scripts\book\stage_core_downloads.py
quarto render book --to html --no-execute
python scripts\book\build_legacy_navigation.py
python scripts\book\validate_rendered_book.py
```

本地没有 Quarto 时，记录缺失环境；GitHub Actions 成功后，才能确认远程渲染完成。

完整入库测试与素材清点需要本地来源层。公开仓库的 Pages 工作流检查教材结构、正文同步、随书下载和渲染后链接，不重跑科学分析。
