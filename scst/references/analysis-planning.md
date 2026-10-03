# 分析规划输出

## 默认输出

普通找代码请求返回候选列表。分析规划请求生成当前项目 `docs/analysis_plans/YYYYMMDD-task.md`，包含研究目标、已发现输入、设计与待确认条件、主路线及有条件备选、来源代码和适配点、预计输出、环境、检查标准、解释边界与未决项。保留原方案，新版本另存。

先查项目事实，再问影响分析的缺失信息。数据或设计尚未确定时，方案写明成立条件，不能补造供体、配对、QC 阈值、疾病标签、结果或机制。

## 辅助入口

```text
python <真实中心库>/scripts/create_analysis_plan.py --project <当前项目绝对目录> --goal "供体配对条件差异分析" --task pseudobulk --language R --input data/counts.h5ad --metadata metadata/samples.tsv
```

可显式指定 `--donor-col`、`--condition-col`、`--sample-col`、`--cell-type-col`，以及 `--platform`、`--limit`、`--output`。未指定 metadata 时只检查项目根、data、metadata 目录下名称明确的 CSV/TSV，最多四个文件；每表最多读 50,000 行并标明是否截断。它不读取表达矩阵、RDS 或图像，不执行来源代码。

辅助脚本提供可编辑初稿，不能代替方法选择。交付前逐项完善具体步骤与语言/包选择、输入输出、raw counts 检查、样本设计、适配点、失败模式及为何采用备选。不要只交付通用的“QC→降维→差异”列表。

## 关键设计条件

- Pseudobulk：按真实供体/样本×条件×细胞类型聚合 raw counts。配对条件考虑供体阻断，并审核设计矩阵、缺失组合、批次混杂和 contrast。
- Annotation：记录参考适配、marker 支持、置信度和未确定标签。保留人工审查环节。
- Integration：说明批次变量及生物差异，保留未整合表达数据供统计。
- Trajectory/velocity：检查 root、状态与时间证据；velocity 另需 spliced/unspliced 输入。
- Spatial：记录观测单位、坐标、scale factors、切片/供体和 segmentation。空间邻近、解卷积和通信分数分别解释。

## 缺口与验证

找不到可信代码时列出本地库缺口、待核实的官方资料和下一步，不补造现成实现。新适配代码是生成候选，语法检查与实际运行分开。方案正文必须写“尚未执行”；候选保留各自的来源与实测状态。
