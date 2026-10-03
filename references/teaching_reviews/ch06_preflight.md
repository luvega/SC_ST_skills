---
title: 第6章详细样章改写前问题与保留项
created: 2026-10-03
type: maintenance
status: active
topics: [textbook, normalization, teaching-review]
source_files:
  - ../../book/chapters/06-normalization-feature-selection/正文.md
related: [../writing_skill_provenance.md]
wiki_role: maintenance
source_count: 1
last_reviewed: 2026-10-03
claims: []
relations:
  - type: applies_to
    target: ../../book/chapters/06-normalization-feature-selection/正文.md
---

# 第6章改写前问题与保留项

用户于2026-10-03确认按单细胞初学者起点重写，先审阅完整第6章，再推进第10、17章。当前阶段交付本地样章，公开网站在全书完成内容验收后统一更新。改写前版本为d86e57c8ff095963a9fedfde2ebc744abba88a8b；完整仓库快照及本地完整代码索引快照保存在`outputs/maintenance/teaching_rewrite_20261003/`。

## 改写前缺陷

1. 原正文第32行将library size、log1p、scran与Pearson路线压入一段，实验采样背景、术语与方法假设未展开。
2. `target_sum=1e4`及2000个HVG直接出现，缺少数值演算、参数影响和输出字段解释。
3. 缺少归一化前后分布、均值—方差和HVG图，读者无法根据要求实际判读。
4. 原稿4.4整块迁入，主线和Zeisel案例之间缺少概念衔接；Richard/spike-in背景及OSCA进阶解释未充分进入正文。
5. Python片段依赖未定义的adata和sample_id，基础案例仅提供下载入口。
6. scran、residual、HVG以操作和限制摘要为主，缺少从输入到模型输出的推理。
7. 课程来源介绍与其他24章相同，章级引用无法证明逐点吸收。
8. 缺少练习、答案和典型错误；3500字符门槛及工程测试没有衡量可理解性。

## 必须保留并重新组织的信息

- 原始counts的来源地位、矩阵输入语义、全基因对象与HVG标记。
- library-size、scran、spike-in的不同假设，原稿的Zeisel来源代码及其未实测状态。
- `modelGeneVarWithSpikes`、`modelGeneVarByPoisson`和rowSubset/rowData保存策略。
- PBMC固定输入、两语言同一QC规则、原有case_id和真实验证范围。
- 数据、引用、参数、对象、函数名、代码契约及结果解释边界。

## 本轮写作操作

语言场景为中文技术教程。旧文本先提取事实、解释边界与缺陷，按用户要求重新组织；新增背景、公式、演算与读图说明采用write操作。personal-writing-style核对已有档案，但没有已确认的教学语料，按用户明确的读者与深度要求写作。shuorenhua先保真后审阅表达；sepia使用professional/technical tutorial路由，避免套话和虚构经历。初学者所需定义、背景和递进结构按用户要求保留，不能套用面向熟练工程师的省略建议。

本记录是改写依据，不是教学质量已通过的证明。样章审阅状态仍待用户反馈。
