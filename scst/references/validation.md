# 验证与验收

交付 SCST skill 或 wiki 变更前，检查本次改动涉及的项目。

## 素材清点

新增 PDF、视频、转换 Markdown、原创代码、案例、模式或教材章节后，先运行以下命令，再编辑 `scst/`：

```bash
python scripts\maintenance\catalog_new_materials.py --write-report
```

审查 `outputs/maintenance/material_inventory/new_materials_report.md`，确认哪些来源摘要、代码提取、模式、案例、章节或 `scst/references/` 文件需要更新。

审查报告并接受当前状态为下一次比较基准后，再更新本地 baseline：

```bash
python scripts\maintenance\catalog_new_materials.py --write-report --write-baseline
```

Baseline 默认保存在 `outputs/`，防止原始素材文件名和本地来源信息被意外公开。

## Skill 格式检查

修改 `scst/SKILL.md`、`scst/agents/openai.yaml` 或配套参考文件后，运行：

```bash
python -X utf8 C:\Users\xsui\.codex\skills\.system\skill-creator\scripts\quick_validate.py scst
```

验证器检查 skill 命名与必需 frontmatter。修复失败项后再交付；Windows 使用 `-X utf8` 读取中文文件。

## 外部 skill 审查

修改 K-Dense 路由、教材图示 skill 规则或外部 skill 索引后，运行：

```bash
python scripts\maintenance\audit_kdense_skills.py --write-report
```

先审查 `outputs/maintenance/external_skill_audit/kdense_skill_audit.md`，再修改 `references/kdense_skill_audit.md` 或 `scst/references/external-skill-routing.md`。

## Wiki 检查

新增或修改 Markdown 链接后，运行：

```bash
python scripts\maintenance\validate_scio_wiki.py
```

该命令检查必需根目录/索引文件、本地 Markdown 链接和核心 JSONL 格式。

## 测试

Skill 变更涉及 wiki 结构、source manifest、入库脚本或验证器时，运行现有解析与维护测试：

```bash
python -m pytest -q
```

## 实际请求检查

用真实请求检查 skill 是否选对任务路线，例如：

- `Use $scst to find source-backed material for post-count scRNA-seq QC and annotation.`
- `Use $scst to design a Visium HD spatial annotation source map with validation status.`
- `Use $scst to classify Xenium/CosMx neighborhood and communication materials into pattern candidates.`

检查应返回来源路径、路线选择与验证限制，不能补造本地运行证据。

## 完成条件

- `SKILL.md` 的 YAML frontmatter 只含 `name` 与 `description`。
- 参考文件位于 `SKILL.md` 下一级，并从 skill 正文链接。
- 来源素材变化后，已审查新增素材报告。
- K-Dense 桥接变化后，已更新外部 skill 路由。
- 本地 Markdown 链接可解析。
- 来源代码没有 runner 证据时，仍标为参考、生成、候选或待审查。
- 大型原始素材、视频、生成输出与缓存保持本地存放；明确晋级前不放入跟踪源目录。

## 检索与方案验收

修改检索或方案接口后，运行 `python -m pytest -q`。在干净公开副本运行 `python -m pytest -q tests/test_cross_project_retrieval.py tests/test_create_analysis_plan.py tests/test_public_code_index.py tests/test_scst_routing.py tests/test_scst_teaching_retrieval.py tests/test_scst_spatial_retrieval.py tests/test_scst_design_cli.py`。核对平台与语言、缺失设计、教学和空间案例 ID，以及公开候选缺失时的来源链接。

方案辅助脚本保留旧方案，限制写入当前项目，并保持 `analysis_executed: false`。用目标类型和指定对比检查完整配对、非配对、缺组、样本冲突和批次混杂。核对本地文件时用 `--verify-files`，再用缺失文件、内容变更和失败检查验证状态是否正确变化。

全局 skill 检查要从无关项目目录解析联接并定位真实中心库。中心索引不可访问时，报告路径问题，不创建替代库。

教材下载从维护中的核心脚本逐项选定。运行 `python scripts/book/stage_core_downloads.py --check` 比较 hash。核心运行证据位于 `outputs/core_validation/`，公开摘要分别报告成功与失败案例。
