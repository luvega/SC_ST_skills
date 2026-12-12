---
name: scst
description: Use for single-cell and spatial omics questions, including quick chart advice without code or files. 单细胞、空间组学和 H&E 病理 TLS 的选图与质控咨询、研究设计、分析规划、R/Python 代码检索及 SCST 维护。只问怎么展示 Visium HD 分箱、组织边缘低计数、Xenium 或 CosMx 切片、scRNA/snRNA 患者配对结果也适用。单纯排版、通用绘图模板、翻译、润色、排期或 TLS 证书问题不触发。
---

# SCST 单细胞与空间分析

先判断研究者想得到什么。找代码、问可行性或要求只聊天时，直接在对话中回答。要求规划时，默认写入**当前研究项目**的 `docs/analysis_plans/`，保留原件。用户指定的语言、输出范围和文件要求优先。默认不跑分析、不安装依赖、不另写适配脚本。

## 先读项目，再判断能做什么

1. 先说清研究单位和比较指标。样本检出率看合格样本中多少检出目标群，细胞占比看每份样本中目标细胞占多少，群内表达比较才考虑汇总原始基因计数。“配对”只说明样本关系。仅问“有没有变化”时先确认指标，不能靠组名推断。
2. 在研究项目查 README、交付清单和相关样本表。记录已收到、拟交付、明确缺少的输入和冲突依据。优先采用说明指定的现行表，核对供体、样本、条件、目标群、批次和缺失码。不要默认加载整个表达矩阵。独立患者、建库重复、细胞、切片和 ROI 分开计数。
3. 按[任务路由](references/workflow-routing.md)确定从 FASTQ-to-count、计数后处理还是下游统计开始。区分平台、分箱和分割细胞，以及“只用”“偏好”和“没有”。遇到多平台数据先核实各自的用途。
4. 已能从资料确定的内容不再问。只有缺项会改变研究终点、方法或结论时，先问最关键的一两个问题。其余部分继续完成。主要方向明确但资料未交付时，按要求写有条件方案，指出哪一步需等资料补齐。

**指标未定时保留分支。** 例如“比较 Mono 的 stim 与 ctrl，考虑患者配对和批次”，即使 README 承诺交付原始计数，也不能先假定用户要比较表达。原样传入问题，不加 `--task`，不补“表达”。用户要求方案时，先写共同的样本与批次核对，再并列写出检出、占比、表达各缺什么。回答前检查标题、首句和推荐代码都没有替用户选定终点。

## 核对代码与来源

保持研究项目为工作目录。用本文件所在目录替换下方的技能目录，[入口](scripts/scst.py)自动解析联接。禁止从联接路径直接拼 `../scripts`。

```text
python -X utf8 "<技能目录>/scripts/scst.py" query --query "原问题" --json
python -X utf8 "<技能目录>/scripts/scst.py" plan --check-design --goal "原问题" --metadata samples.csv --target-cell-type Mono --contrast ctrl stim --adjust-batch
python -X utf8 "<技能目录>/scripts/scst.py" plan --goal "研究目标"
```

**报告批次可估性前，先用第二条只读核算**，用实际表、目标群、参照和比较条件替换示例。查看 `design_coverage.batch_model` 的两次秩、`estimable` 和 `residual_df`，包括暂未选定指标的情况。只有检索结果时不能给出秩或自由度。无法核算就写待核实。第三条仅在要求写方案时使用，已核算的结果在交付前逐项对照。

样本表一行代表一个群时，核对目标细胞数列。列名不是 `n_cells` 时加 `--count-col 列名`，分母另查。只有归一化表达时把这一限制写进问题，暂停依赖原始计数的检验。

按已确认的信息补 `--task`、`--language`、`--platform`。保留否定条件。查已知 ID 时把 ID 单独作为查询。按[检索接口](references/retrieval.md)核对 `resolved`。区分入口失联、索引缺失与缺少运行证据。索引缺失时说明恢复办法，直接查阅同库登记需标明未经过索引检索。

- 默认审查前五条，打开实际文件，核对输入、真正执行的操作、输出和必要上下文。只展示最适用的一至三条。明确要求比较或列出前五条时，逐项解释取舍。无法胜任的条目无需凑数。
- 说明哪些能直接复用、哪些要改什么、哪些仅供参考。附代码 ID 或方法卡、版本、来源、验证范围。读取外部标签不能充当检测。没有合适实现时指出缺口，给原始资料入口。若用户要求新写代码，单列为生成候选。
- 论文请求查 `study_methods`，分清作者代码、SCST 改写与论文整体流程。按需看 [CAF 空间邻域](references/study-caf-spatial-2025.md)、[scTME 标签迁移](references/study-nature-11270-2026.md)或 [TLS 分期](references/study-tls-atlas-2026.md)。区分整片、图块和已有表。
- 分开说明历史实测、当前文件证据和本项目适用性。`--verify-files` 只核对证据。公开副本仅提供元数据、精选脚本与部分历史记录。脚本有变更时，分别核对当前文件与原版依据，不能把副本中新出现的列名归给原版。出处冲突回查[来源图](references/source-map.md)。
- 聊天里只给已从实际工作目录核实存在的绝对文件链接。优先取返回的 `local_code_path`、`validation_record_path` 或方法卡的 `path`。交接文稿保留 ID、中心库相对路径和来源，避免写入本机盘符。

## 研究结果怎么展示

问选图、对照图或模板时读[图表建议与模板](references/figure-planning.md)。SCST 先定研究单位和允许解释的范围，`scipilot-figure-skill` 辅助选图。只问怎么展示也先读交接说明，答复注明实际交付状态、观测单位与分母。未收到数据时给条件式建议。写方案时按需加 `--figures`，要求预留模板检索条件时用 `--figures templates`。只有用户明确要找或复用模板才接入 `figure-library`。H&E 图像处理本身不触发模板检索。

## 交付前

按[分析规划](references/analysis-planning.md)核对样本覆盖、模型能否估计、方向、脚本限制和输出。草稿脚本只提供起点。发现脚本推断与文件冲突时，纠正参数并回读最终文件，避免留下互相矛盾的方案。首段说明能做什么和限制，逐步写清输入、操作、预期表图、检查与失败处理。用中文解释首次出现的术语，保留准确的包名、函数名和字段名。标明方案尚未执行。聊天摘要和正文用同一指标。占比变化只说明在约定分母中所占份额变化。若问组织内绝对数量，先核实取样量、回收率或独立计数依据。

## 仅维护 SCST 时

遵守仓库 `AGENTS.md`。按需读取[条目规范](references/entry-schema.md)、[代码晋级](references/code-promotion.md)、[外部技能路由](references/external-skill-routing.md)及[清点与验收](references/validation.md)。原始资料只读，保留 ID 和来源关联。新增素材先清点和审查，完整转录、镜像及运行产物留在本地。
