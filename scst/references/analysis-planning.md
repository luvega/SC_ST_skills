# 分析规划输出

## 默认输出

普通找代码请求返回候选列表。分析规划请求生成当前项目 `docs/analysis_plans/YYYYMMDD-task.md`，包含研究目标、已发现输入、设计与待确认条件、主路线及有条件备选、来源代码和适配点、预计输出、环境、检查标准、解释边界与未决项。保留原方案，新版本另存。

先查项目事实，再问影响分析的缺失信息。数据或设计尚未确定时，方案写明成立条件，不能补造供体、配对、QC 阈值、疾病标签、结果或机制。

## 辅助入口

```text
python <真实中心库>/scripts/create_analysis_plan.py --project <当前项目绝对目录> --goal "供体配对条件差异分析" --task pseudobulk --language R --input data/counts.h5ad --metadata metadata/samples.tsv --target-cell-type Mono --contrast ctrl stim
```

列名不同可用 `--donor-col`、`--condition-col`、`--sample-col`、`--cell-type-col`、`--batch-col` 显式指定。`--contrast REF TEST` 以 `REF` 为参照。未指定表格时，最多检查项目根、`data`、`metadata` 中名字匹配的四个 CSV/TSV 文件。设计核对使用一张表，遇到多个可用表时先指定 `--metadata`。每表最多检查 50,000 行，截断时完整覆盖仍待核实。`--input` 可指文件或平台导出目录，命令只检查路径。

草稿的 `design_status` 与 `design_coverage` 分别描述设计状态和观测覆盖。配对、非配对和部分配对由目标类型在指定条件中的供体分布计算。空表、缺组、冲突样本映射和明显混杂会写明原因。最终方案须核实统计单位、批次、设计矩阵秩与 contrast 可识别性，并查看 QC 后实际数据。固定案例代码列在参考候选区。

辅助脚本提供可编辑初稿，不能代替方法选择。交付前逐项完善具体步骤与语言/包选择、输入输出、raw counts 检查、样本设计、适配点、失败模式及为何采用备选。不要只交付通用的“QC→降维→差异”列表。

## 关键设计条件

- Pseudobulk：按真实供体/样本×条件×细胞类型聚合 raw counts。配对条件考虑供体阻断，并审核设计矩阵、缺失组合、批次混杂和 contrast。
- Annotation：记录参考适配、marker 支持、置信度和未确定标签。保留人工审查环节。
- Integration：说明批次变量及生物差异，保留未整合表达数据供统计。
- Trajectory/velocity：检查 root、状态与时间证据；velocity 另需 spliced/unspliced 输入。
- Spatial：记录观测单位、坐标、scale factors、切片/供体和 segmentation。空间邻近、解卷积和通信分数分别解释。

## 缺口与验证

找不到可信代码时列出本地库缺口、待核实的官方资料和下一步，不补造现成实现。新适配代码是生成候选，语法检查与实际运行分开。方案正文必须写“尚未执行”；候选保留各自的来源与实测状态。
