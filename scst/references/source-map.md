# 来源图

查找素材时，先确认它属于哪一层，再判断可用于定位、解释还是验证。

## 现有来源

| 来源层 | 本地入口 | 当前范围 | 使用限制 |
|:---|:---|:---|:---|
| 项目索引 | [SCIO index](../../index.md) | 当前目录概况与入口 | 内容整合层，需继续追溯原始来源 |
| 项目日志 | [log](../../log.md) | 导入事件、数量与验证说明 | 维护记录 |
| Bioconductor OSTA | [OSTA summary](../../knowledge/sources/OSTA.md) | 空间教材页面、代码、图像和工作流目录 | 带版本的参考代码，尚不能视作本地运行输出 |
| Bioconductor OSCA | [OSCA summary](../../knowledge/sources/OSCA.md) | 单细胞教材系列页面、代码和工作流章节 | 带版本的参考代码，尚不能视作本地运行输出 |
| SC00_2026 WorkBuddy 快照 | [WorkBuddy source summary](../../knowledge/sources/WorkBuddy_SC00_2026.md) | 课程转录、中英文 OSCA/OSTA、Single-cell Best Practices 和来源代码块 | 英文原稿、未审校译文、生成摘要分别记录；完整文本保留在本地 |
| 2025 培训 | [training source summary](../../knowledge/sources/Training_2025_Single_Cell_Spatial.md) | 中文单细胞/空间培训 PDF、视频、代码、表、幻灯片和 MinerU Markdown | 中文案例与素材；代码已索引，尚未验证 |
| 代码模式 | [pattern index](../../patterns/_index.md) | Bioconductor 与培训的模式候选 | 达到晋级要求前保留候选状态 |
| 案例 | [example index](../../examples/_index.md) | 候选案例与可运行示例 | 没有 runner 和 smoke test 的条目仍是候选 |
| 在线教材 | [SCST Quarto Book](../../book/index.qmd) | 公开方法手册源文件 | 使用精选内容，不复制大型或非公开原始素材 |
| 素材清点 | [inventory workflow](../../references/material_inventory_workflow.md) | 新素材与原创代码的本地差异报告 | 用于维护检查，不证明来源中的方法或结果 |
| 外部 skill 审查 | [K-Dense skill audit](../../references/kdense_skill_audit.md) | K-Dense `scientific-agent-skills` 的分析、下游与教材图示参考 | 外部选择索引，不是本地验证证据 |

## 已索引材料

- Bioconductor 导入包含 OSTA/OSCA 的1850个片段和69个工作流类章节。
- 培训导入记录包含133个 PDF、14个视频和61个代码/表/幻灯片文件。转换状态须查看当前 source manifest，不能由旧导入数量推断。
- 培训方法关键词包括 `SpatialExperiment`、`SingleCellExperiment`、`Seurat`、`Scanpy`、`10X HD`、`Visium`、`CellChat`、`CODEX`、`Xenium`、`CNV`、`RCTD`、`cell2location`、`CosMx`、`NMF`、`scVelo`、`Cellpose`、`Hotspot`、`BANKSY`、`iStar`、`COMMOT`、`NicheNet` 和 `Spotiphy`。

## 各层使用规则

- `materials/raw/` 与原培训目录用于追溯来源，原文件保持不变。
- `materials/markdown/` 是可检索派生文本，未必经过人工校正。
- `knowledge/`、`patterns/`、`examples/` 和 `flashcards/` 可按 schema 与来源规则维护。
- `book/` 是公开 Quarto 教材层，只使用精选正文、轻量代码元数据、来源支持的摘要与已批准资产。
- `outputs/`、视频、大型档案、解压包与镜像图片保留在本地；后续明确选定的小型资产可单独晋级。
- OSCA/OSTA 快照保留原版本。API 和在线结构可能已有变化，运行前查对应软件文档并记录实测版本。

## 按研究任务检索

用中心库 `scripts/query_code_library.py` 按任务、语言和平台只读检索。JSONL 索引保留来源记录和稳定 ID，支持多个任务标签与验证状态。[25章目录](../../references/scst_chapters.json) 记录任务对应的章节。

`examples/core/` 保存精选原创脚本；实际案例日志和数据位于 `outputs/core_validation/`。运行状态只适用于相应案例，不能据此认定教材来源片段也已验证。

归一化与特征选择的详细教学入口为[第6章正文](../../book/chapters/06-normalization-feature-selection/正文.md)，配套[逐知识点素材台账](../../references/teaching_coverage/ch06.md)与[两语言示例](../../examples/chapter06/README.md)。完整脚本从同一份PBMC3k counts读取，保留全部QC后基因；[实测记录](../../examples/chapter06/validation.md)限定到该数据、脚本和参数。

这份详细样章的讲解标准已获用户认可，专业核验及SCT收敛仍按实测记录保留状态。规划时可检索原有normalization、feature-selection候选，再读样章核对矩阵、算法及适配位置；来源Zeisel、Richard、416B、Segerstolpe、CellBench和未运行方法继续保留来源支持状态。不要把样章的PBMC通过项推广到所有来源片段或批次分析。

## 检索顺序

1. 项目索引：`index.md`、`knowledge/_index.md`、`patterns/_index.md`、`examples/_index.md`、`flashcards/_index.md`、`references/_index.md`。
2. 来源摘要：`knowledge/sources/*.md`。
3. 从新增文件开始维护时，查看清点报告：`outputs/maintenance/material_inventory/new_materials_report.md`。
4. 选择外部 skill、教材图示或绘图方法时，查看 `references/kdense_skill_audit.md` 与 `scst/references/external-skill-routing.md`。
5. 工作流与模式目录：`materials/markdown/bioconductor_books/workflow_case_catalog.md`、`patterns/*.md`、`examples/*.md`。
6. Manifest：`materials/markdown/**/source_manifest.json`、`code_snippets.jsonl`、`code_manifest.jsonl`、`pdf_manifest.json` 与视频/参考资料 manifest。
7. 派生层缺少来源或代码上下文时，再查原始文件。


## 按详细样章使用素材与教学代码

第6章讲解标准已获用户认可；新增[第10章](../../book/chapters/10-pseudobulk-differential-expression/正文.md)与[第17章](../../book/chapters/17-spatial-qc-geometry/正文.md)补齐背景、手算、连续R/Python操作、读图与练习。[方法关系](../../references/teaching_coverage/calibration_method_map.md)连接任务、原方法卡、教学脚本、逐点台账和实际验证。

pseudobulk/differential请求同时查看[8供体配对实例](../../examples/chapter10/README.md)；spatial-qc/image请求查看[同源Visium实例](../../examples/chapter17/README.md)。[教学登记](../../examples/scst_teaching_case_registry.md)保留新case ID，既有core ID和来源unit_id不改写。固定输入实例只作适配参照，skill给当前研究项目的方案仍是“尚未执行”。

成像分割、FOV和QC score专题保留source-backed未运行状态。SpaceTrooper旧/新API、分数方向和阈值语义须按安装版本核对；Visium成功不能证明Xenium/CosMx或HD可用。逐点台账说明采用/合并/不采用理由，译文/摘要没有整体人工审查保证。全书其他章节的待改写知识点见[逐节方案](../../references/teaching_coverage/book_section_plan.md)。

## 论文分析路线

- [Cancer Cell CAF 空间亚型与邻域](study-caf-spatial-2025.md)依据论文、STAR Methods 和补充材料。作者分析代码按申请提供，SCST 邻域向量脚本独立标注为改写。
- [Nature scTME 参考图谱](study-nature-11270-2026.md)依据论文和固定版本作者代码，保留 GitHub/Zenodo 及参考数据入口，分别核对图谱迁移与重建。
- [Science 三级淋巴结构](study-tls-atlas-2026.md)关联作者固定版本的图 1–6、图 5C 局部核对和三个队列的 R 注释表实测。同一张 TCGA-LUSC 切片分别用于[单窗检测与图块分期](../../examples/studies/tls-he-validation.json)和[整片扫描、跨块去重与分期](../../examples/studies/tls-he-whole-validation.json)。该切片没有独立病理分期真值。
