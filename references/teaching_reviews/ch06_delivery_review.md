---
title: 第6章详细样稿交付审阅记录
created: 2026-10-03
type: maintenance
status: needs_review
topics: [teaching-review, normalization, feature-selection]
source_files:
  - ../../book/chapters/06-normalization-feature-selection/正文.md
  - ../teaching_coverage/ch06.jsonl
  - ../../examples/chapter06/validation.md
related: [ch06_preflight.md, ../writing_skill_provenance.md]
wiki_role: maintenance
source_count: 3
last_reviewed: 2026-10-03
claims: []
relations:
  - type: applies_to
    target: ../../book/chapters/06-normalization-feature-selection/正文.md
---

# 第6章详细样稿交付审阅记录

本轮按用户确认的顺序完成第6章详细样稿。第10、17章及其余章节在样章反馈后推进；25章结构、旧稿目录、代码ID和检索接口保持。公开网站在全书内容审阅后统一更新。本轮只提供本地预览。

## 原问题与实际处理

| 改写前问题 | 实际处理 | 复核范围 |
|:---|:---|:---|
| 多种方法挤在摘要中 | 从采样、矩阵与手算进入方法假设和选择 | 原书相关段落与来源台账 |
| 数值参数没有解释 | 演算library size、定标、目标总量、log1p、残差及deviance | 明确标为示意，数值复核 |
| 没有图可读 | 七幅自制图，区分示意与实际运行 | 坐标、点、颜色、参考线、输入hash |
| 原稿孤立迁入 | Zeisel、Richard、416B、Segerstolpe、CellBench融入概念或同章专题 | 没有将未运行案例标为本地实测 |
| Python没有前置变量 | R/Python从读取开始，保存counts、metadata和完整对象 | 固定PBMC独立完整脚本 |
| 残差与HVG只有提醒 | 补模型预期、方差、输出字段、排名、选择条件与矩阵用途 | 与原书及官方接口核对 |
| 章级引用不显示采用细节 | 56项逐点记录、来源身份、精确位置、hash、锚点与处理理由 | 源文件/片段及关联位置校验 |
| 没有理解练习 | 十组手算、读图、选矩阵、改参数练习，附答案与常见错误 | 练习与答案对应；扩展重跑不虚列为通过 |

## 旧稿保留

旧4.4的原始counts、全基因对象、rowData/rowSubset策略、modelGeneVarWithSpikes、modelGeneVarByPoisson、Zeisel读取/聚合/QC/scran及特征代码均有正文去向。来源代码按专题分段解释；未执行的代码继续保持source-backed。本轮不改动十二个历史来源目录。

## 素材检查

源素材身份与版本从现有manifest读取。六份译文通过derived_from关联原书，只记录身份，不声称全文翻译已经人工核对。课程采用原转录的条件性经验；精修稿辅助定位；AI摘要的批次泛化有不采用理由。来源缓存输出、导航和完整SessionInfo保留本地，当前环境以实际运行记录为准。

清点报告已生成并审阅，未更新baseline。它仍包含此前阶段相对于旧baseline的差异，不能把其中全部变更归因于本次改写。新脚本为原创教学实现，raw来源未新增或改写；台账、方法卡、案例和skill内部入口同步维护。

## 写作与图表回读

按personal-writing-style、shuorenhua、sepia回读。保留背景、术语、公式、因果条件和操作前置；没有借用基金范例来拟合教学风格。删去孤立的原稿迁入外壳，保留其有效事实和代码；把必要原理、数学深读和来源案例按学习顺序组织。

七幅图已经逐幅查看。修正scran对数轴刻度拥挤、伪计数符号及Pearson选择颜色与正文不一致。图注区分模型参照与显著性阈值、初始分组与细胞类型、示意与实验。图源记录保存数据及生成代码hash，人工教学审阅仍为pending。

## 技术验证与教学验收

固定PBMC两语言实际运行和数值核对的范围记录在examples/chapter06/validation.md。下载脚本与维护源逐项核对；R拟合警告另行保留并解释。正文同步、来源台账、本地链接、书籍结构、测试和HTML检查的最终结果保存于outputs/maintenance/teaching_rewrite_20261003/acceptance.json。

技术检查不能代替读者理解。仍需用户审阅：是否能沿采样→手算→方法→代码→读图连续学习；深读专题的深度与主线是否合适；R/Python分段说明是否足够独立。第10、17章等待这份具体样稿的反馈，而不是以字数或自动测试通过作为全书写作标准。

本地HTML已渲染36页，5306个本地链接检查无失败。第6章浏览器复核确认七图加载、23个公式无渲染错误，练习1答案能够展开并显示演算理由；其余九题都有答案结构。四份精选下载及ZIP逐字节对应维护源。页面截图保存在本地acceptance记录列出的路径。


## 用户反馈与续写，2026-10-03

用户已反馈“很好，按照这种标准继续”，认可第6章实际讲解标准，授权按此继续第10/17章。讲解反馈不改变SCT拟合警告、收敛未确认和未运行来源专题的状态；后续样章分别保留内容审阅与工程验证记录。
