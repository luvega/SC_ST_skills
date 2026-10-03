# 代码检索接口

中心库脚本：`scripts/query_code_library.py`。它读取 JSONL 索引，返回代码候选与匹配依据。无需安装 Scanpy、Seurat 或数据库服务。

完整本地索引优先；公开克隆使用 `public_code_units.jsonl`。公开索引保留代码身份、来源、版本与任务事实，不分发第三方源码和正文上下文，实际代码候选限于随仓库提供的精选脚本。输出的 `index_scope` 区分 `complete-local` 与 `public-metadata`。公开实测摘要不能代替当前机器的输入及运行证据；缺少这些文件时 `validation-evidence-stale` 保持未确认状态。

```text
python <真实中心库>/scripts/query_code_library.py --query "供体配对 pseudobulk" --language R --task pseudobulk --limit 5 --json
```

可用过滤：`--task`、`--language R|python|shell`、`--platform`。任务标签以索引 `tasks` 为准，常见为 `qc`、`annotation`、`integration`、`pseudobulk`、`differential`、`trajectory`、`grn`、`communication`、`niche`、`deconvolution`、`spatial-domain`。显式过滤保持严格；无匹配时不能悄悄换语言或平台。

返回候选包括 `unit_id`、绝对 `source_path` / `local_code_path`、`source_version`、`source_origins`、`tasks`、`language`、`framework`、`input_object`、`platform`、`dependencies`、`chapter_ids`、`validation_status`、`source_available`、`code_available` 和 `match_reason`。原来的相对路径另行保留，便于维护。

中文任务词、英文函数和多任务标签共同参与匹配。代码输出、口播提及和重复译文不会作为独立可执行候选。拿到候选后，仍需检查来源上下文、对象类型与依赖；函数调用片段可能只覆盖流程中的一步。

统计检索必须继续检查样本层级、raw counts、contrast 与配对/批次；空间检索必须检查 spot/bin/cell、坐标、图像比例、segmentation 与切片身份。源码文件不可访问时说明可追溯性限制。

来源关系和完整任务目录见 [来源图](source-map.md) 与 [章节目录数据](../../references/scst_chapters.json)。本地实测证据只适用于登记过的脚本与固定案例。
