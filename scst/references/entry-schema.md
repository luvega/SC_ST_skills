# 条目格式

新建或审查 SCST 的 Markdown 条目时，按下列格式记录。

## 必需 frontmatter

按[笔记 frontmatter](../../schemas/note_frontmatter.md) 填写。来源摘要、方法笔记、代码模式、案例、整合页与维护笔记都要包含：

- `title`
- `created`
- `type`
- `status`
- `topics`
- `source_files`
- `related`
- `wiki_role`
- `source_count`
- `last_reviewed`
- `claims`
- `relations`

`relations` 使用 `derived_from`、`applies_to`、`extends`、`needs_review` 等具体关系类型。

## 来源摘要

写明来源身份、版本或本地路径、转换状态、可用范围及禁止的修改。正文包含：

- 来源在 SCST 中的用途。
- 本地 raw 与派生文件路径。
- 已知的外部 URL 或 manifest。
- 当前提取或转换状态。
- 代码、图像、文字属于参考、生成、候选还是已验证内容。

## 方法笔记

方法笔记说明一个研究任务如何选择方法，包括任务、平台、输入假设、优先来源、预期输出与失败情形。优先覆盖：

`qc`, `normalization`, `feature-selection`, `clustering`, `annotation`, `deconvolution`, `communication`, `niche`, `spatial-domain`, `trajectory`, `cnv`, `differential`, and `visualization`.

## 代码模式

每个代码模式写明：

- 语言与框架，如 `R/Bioconductor`、`R/Seurat`、`Python/Scanpy`、`Python/cell2location`。
- 输入对象与必需 metadata。
- 主要软件包、类与函数。
- 输出对象、表、图或文件。
- 来源片段路径或 source manifest 记录。
- 验证状态：`generated`、`needs_review`，或有明确 smoke-test 证据支持的已验证状态。

机器可读索引还保留稳定的 `unit_id`、多个 `tasks`、来源角色/版本/出处、chunk 选项、输入对象、平台、依赖、章节 ID，以及代码/输出/提及的身份。复制或翻译来源不改变验证状态。相同代码可以共用一个 canonical ID，但仍保留各个来源记录。

没有本地 runner 或 smoke test 时，状态保持为 `generated` 或 `needs_review`。

## 示例案例

每个示例案例写明：

- 公开或来源附带的数据。
- 分析目标与终点。
- 可运行入口命令，或 notebook/script 路径。
- 环境与软件包要求。
- 预期输出文件。
- Smoke-test 命令与结果。
- 与方法笔记、代码模式的来源关系。

没有 runner 和 smoke-test 记录时，标为候选案例，不能标为可运行示例。

## 闪卡

闪卡用于检索，采用简短中文并链接来源。保留软件包、函数、对象类与 assay 的英文名称。每张卡至少指向一份来源摘要、方法笔记或代码模式。

## 平台条目

按实际对象与平台分别建条目：

- `Scanpy/AnnData`
- `Seurat`
- `SingleCellExperiment/SpatialExperiment`
- `Visium/Visium HD`
- `Xenium/CosMx/CODEX`
