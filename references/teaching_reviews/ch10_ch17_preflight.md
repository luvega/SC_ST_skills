---
title: 第10与17章教学校准前缺陷及保留项
created: 2026-10-03
type: maintenance
status: active
topics: [teaching-review, pseudobulk, spatial-qc]
source_files: [../../book/chapters/10-pseudobulk-differential-expression/正文.md, ../../book/chapters/17-spatial-qc-geometry/正文.md]
related: [ch06_delivery_review.md]
wiki_role: maintenance
source_count: 2
last_reviewed: 2026-10-03
claims: []
relations: []
---

# 第10与17章教学校准前缺陷及保留项

用户认可第6章的详细讲解标准并要求继续。此反馈确认教学深度和表达方向，不替代专业审阅、SCT收敛核验或全书验收。改写前仓库与发布页面留在本地快照；历史十二章保持原样。

第10章缺少从供体相关性到统计单位的演算，未展示单细胞到样本计数的连续表格；配对模型没有符号、设计矩阵、秩和自由度的解释；只有依赖未定义变量的片段，没有分段解读完整两语言路线；结果列、NA、归一化、离散度、Wald检验、多重检验和配对图没有形成学习过程。旧OSCA代码孤立迁入且过滤后group向量存在对齐隐患，需要明确修正来源适配点；来源中因PCA不突出而删供体、将批次校正与重复处理混同的表述需要记录处理依据。

必须保留Kang八供体ctrl/stim及6小时IFN-β情境、已有固定counts和case_id、原始求和聚合、CD14+ Monocytes范围、低表达与最少细胞审核、两语言真实差异、OSCA嵌合小鼠的Mesenchyme/配对pool案例、Zeisel仅作分组入口的限制、差异表达与细胞组成/因果证据的区分。

第17章术语和几何契约以摘要出现，没有spot/细胞/分子层级的连续例子、barcode连接与坐标缩放手算；真实图缺少逐项读图；成像平台对象与QC来源代码仍整段迁入，没有分割误差改变矩阵的示意。控制探针、面积/密度、FOV接边和综合评分缺少计算、假设和处理决定；没有失败示范和带理由练习。

必须保留Visium counts/坐标/图像/scalefactors同源关系、原始矩阵、Xenium/CosMx文件差异及对象来源、RNA/control/IF/形态学层级、SpaceTrooper来源操作与状态、分割及spatial bleeding/三维叠加限制、CODEX/IMC蛋白强度入口、未运行成像平台不由Visium验证等级覆盖。补入OSTA测序型QC的组织异质性、global/local outlier、hangnail和细胞数专题。

写作继续使用personal-writing-style现有档案的适用性判断、shuorenhua保真回读和sepia技术教程路线。旧事实先定位，新背景和演算使用write路线；初学者需要的定义与方法背景优先于熟练读者的省略建议。原书、转录、译文和AI整理分别记录，不把整理稿当方法证据。
