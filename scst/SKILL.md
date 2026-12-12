---
name: scst
description: 检索本地单细胞与空间组学 R/Python 代码及来源，按研究目标、对象、平台和样本设计生成可编辑分析方案。适用于 scRNA/snRNA、空间 QC、注释、整合、pseudobulk、GRN、轨迹、niche、H&E 整片 TLS 检测与分期和联合分析。保留代码验证状态，方案生成不执行分析。
---

# SCST：检索代码与设计分析方案

面向生物医学研究分析用户，读取中心知识库，按研究任务选择 R/Python 实现。普通检索返回代码候选；分析规划默认在当前研究项目写入可编辑方案。用户指定仅聊天、特定语言或范围时遵循其要求。

## 跨项目入口

本机全局入口是指向本仓库 `scst/` 的目录联接。先解析联接的真实路径，其父目录即中心库。不要将当前研究项目的相对目录误当中心库。

必要时用 Python 解析：`Path(skill_directory).resolve().parent`。中心库应含有 `scripts/query_code_library.py`，以及完整本地索引 `materials/markdown/code_library/code_units.jsonl` 或公开元数据索引 `public_code_units.jsonl`；两份索引均不可访问时报告路径问题，不创建替代空库。

优先使用完整本地索引。`index_scope: public-metadata` 表示当前可查到公开元数据、精选脚本和来源链接。`source_hints` 是供查阅的来源。没有可用脚本时，返回这些链接并说明代码缺口。

中央检索脚本提供 `--query`、`--task`、`--language`、`--platform`、`--limit`（默认 5）、`--json`。已知案例 ID 时直接精确查询。普通检索显示清单核对范围，`--verify-files` 检查当前输入及输出哈希。两种检索都不会运行分析。字段见[检索接口](references/retrieval.md)。

用户给出论文、DOI 或图谱名称时，先读命中的 `study_methods` 方法卡。CAF 空间邻域关注单个成纤维细胞周围的组成，scTME 以参考图谱辅助细胞标签迁移，TLS 成熟分期则以一个淋巴结构为观测单位。按自己的观测单位选择路线，再补项目的输入、样本设计与检验。方法卡分别说明作者代码、论文整体流程和 SCST 示例的来源与验证状态。[CAF 空间邻域](references/study-caf-spatial-2025.md) · [scTME 参考迁移](references/study-nature-11270-2026.md) · [TLS 成熟分期](references/study-tls-atlas-2026.md)

按 TLS 输入选择检索任务。

- H&E 整片（WSI）用 `--task tls-he-whole`。先检查组织掩膜和滑窗覆盖，跨块去重后逐个分期。固定预测后再比对参考轮廓。[整片实例](references/study-tls-atlas-2026.md#he-tls-whole)
- 预选视窗或单结构裁图用 `--task tls-he`。已裁图直接分期。只有第一步为 `Mature` 才采用第二步。保留未决结构和独立病理复核字段。[局部检测与两步分类](references/study-tls-atlas-2026.md#he-tls)
- 已有逐结构分期表用 `--task tls-table`，先确定按切片还是按组织区计算分母。

## 分析规划

1. 从用户问题与当前项目 README、文件目录、样本表发现研究目标、输入路径/对象、平台、物种、样本/供体/条件设计与语言偏好。不要默认加载整个表达矩阵。
2. 按 [任务路由](references/workflow-routing.md) 区分 FASTQ-to-count、post-count 和 downstream statistics。上游提供输入输出说明；核心方案从 counts/对象/空间导出进入。
3. 用中心库检索，核对 `candidate_form`、完整代码及上下文、[来源图](references/source-map.md)、相关方法卡和验证记录。Notebook 回到原单元检查，依赖上下文的片段先补齐前置对象。R 基础以 Seurat 为主，Bioconductor 支持统计与空间专项，Python 基础用 Scanpy/AnnData。
4. 先核对对象、平台、观测单位和实验设计，再决定主方案。检索排名用于阅读候选。配对比较需确认一张相关样本表、目标细胞类型及对比方向，并检查供体、缺组、批次和设计矩阵。设计待确认时保留参考候选和缺项。
5. 按 [方案输出](references/analysis-planning.md) 完成可编辑方案、代码候选、适配点、输出、检查与解释边界。辅助脚本 `scripts/create_analysis_plan.py` 只生成初稿；用实际研究目标和候选上下文补全各步骤后交付。

供体、条件、配对/批次、目标细胞类型或原始 counts 缺失且影响模型时，保留未决项并询问缺失信息。metadata 列名自动匹配只能提供候选，不能据此确认实验设计。不要将细胞、spots 或多个 ROI 自动当成独立生物重复。

讲解与方案使用中文技术说明语体，按用户指定的 `personal-writing-style`、`shuorenhua`、`sepia` 处理表达。先保护数据、术语、代码、引用和解释限制，再去掉套话与不必要的工程比喻。个人风格档案须与当前文体匹配；没有教材或分析说明档案时，以用户要求和当前原稿为准，不声称已匹配个人风格。不复制共享 skill 正文，也不为学习风格扫描私人语料。

## 来源与状态

- 没有匹配代码时说明缺口，给需核实的官方资料入口；不把新生成代码说成来源中的现成实现。
- 原始转录、译文、校正稿、AI 摘要分别保留身份。整理稿用于定位，专业表述和 API 回到原始来源/对应版本官方资料核对。
- 分别读取历史实测、当前文件证据与项目适用条件。固定输入实测范围以案例记录为准。来源片段可以供阅读，新生成代码另行标注。
- 默认不执行分析，不安装研究项目依赖，不生成适配脚本。用户另行明确请求这些工作时按相应项目规则处理。
- 中心原始库只读；方案写入当前研究项目 `docs/analysis_plans/`。保留已有方案版本。

## 维护模式

用户请求入库、教材或代码库维护时，再读取以下规范。日常检索不需要加载全部维护文档。

## 维护规则

- 原始来源保持不变，不改写或手工清理 raw/source 文件。
- 中文说明保留准确的英文软件包、对象、类和函数名。
- 分别记录 FASTQ-to-count、post-count QC/annotation/UMAP 和 downstream statistics 三行分析模型。
- 来源代码先作为参考；有 runner 或 smoke test 记录后，才能注明本地验证。
- 每个晋级条目保留源文件、来源 URL 或 manifest、转换状态与验证状态。

## 按维护任务阅读

- 查本地来源位置、入库范围与使用限制：`references/source-map.md`。
- 选择单细胞、空间、成像空间、联合分析或下游统计路线：`references/workflow-routing.md`。
- 新建或审查方法笔记、代码模式、案例、闪卡和平台条目：`references/entry-schema.md`。
- 将来源片段整理为可复用模式、可运行示例或 runner-backed 工作流：`references/code-promotion.md`。
- 使用 K-Dense 或本地分析、绘图、示意图、信息图、Mermaid skill：`references/external-skill-routing.md`。
- 检查 skill 或 wiki 的变更是否完成：`references/validation.md`。

## 素材维护步骤

1. 新增素材或原创代码后，先清点并审查，再编辑 skill：
   - `python scripts\maintenance\catalog_new_materials.py --write-report`
   - 审查 `outputs/maintenance/material_inventory/new_materials_report.md`。
2. 确定输入层级和目标输出。
   - FASTQ 或原始测序输入：规划计数生成。
   - Count matrix、`.h5`、`.h5ad`、`.rds`、Seurat、SCE、AnnData 或 Cell Ranger 输出：开展 post-count QC 与注释。
   - 空间对象、坐标、图像、bins、分割细胞或平台导出：按具体平台处理。
   - 条件比较、markers、丰度变化、domain、niche、通讯、CNV、轨迹或预后：进入下游统计。
3. 先查带来源的索引。
   - 优先查看项目索引、来源摘要、工作流目录、代码 manifest 和模式候选。
   - 索引缺少来源或代码上下文时，再查原始文件。
4. 按实际对象和平台选择条目。
   - `Scanpy/AnnData`、`Seurat`、`SingleCellExperiment/SpatialExperiment`、`Visium/Visium HD` 和 `Xenium/CosMx/CODEX` 保持分别可检索。
5. 保存与任务相符的输出。
   - 检索：返回路径与来源。
   - 综述或整合：新建或更新带 frontmatter 的 Markdown。
   - 可运行示例：写明数据、环境、预期输出和 smoke-test 证据。

## 必须保留的限制

- 培训脚本、教材片段或生成模式没有验证记录时，不注明已在本地验证。
- 来源身份、单细胞/空间配对支持、下游或预后证据分别记录，不能合并为一个是/否标签。
- FASTQ-to-count 参数、post-count QC 阈值与生物学解释分别说明，不混成一个未记录的步骤。
- 大型原始档案、解压包、镜像图片、视频和运行输出保持本地存放；只有后续明确选定的资产可以进入跟踪目录。
