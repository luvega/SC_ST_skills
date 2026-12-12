# 分析任务路由

先确定研究者要比较的量，再选择输入层级、平台和代码。询问“治疗后 T 细胞有没有变化”时，先看表里是细胞总数、分群数还是基因计数。只有配对信息时先确认终点。已有分期表、图块和整片分别用 `tls-table`、`tls-he`、`tls-he-whole`。明确没有细胞级分割时保留原始分箱作为观测单位。

## 三行分析模型

| 层级 | 输入 | 典型输出 | 要求 |
|:---|:---|:---|:---|
| FASTQ-to-count | FASTQ、chemistry、barcode/UMI 结构、参考基因组、样本表 | Count matrix 与 feature/barcode metadata | 与下游生物学解释分开记录 |
| Post-count QC/annotation/UMAP | 矩阵、`.h5`、`.h5ad`、`.rds`、Seurat、SCE、AnnData、Cell Ranger 输出 | QC 决定、doublet/ambient 处理、注释、聚类、UMAP | 保留 raw counts 和逐样本 metadata |
| Downstream statistics | QC 后对象、标签、条件、空间坐标、metadata | Markers、pseudobulk DE、差异丰度、niche、domain、通讯、CNV、轨迹 | 记录统计单位与比较设计 |

## 按任务选择

- scRNA-seq/snRNA-seq 的 QC、注释、聚类、UMAP、markers 与整合：按任务和语言检索。R 基础优先 Seurat，R 统计/SCE 使用带版本的 Bioconductor 素材；Python 基础使用 Scanpy/AnnData 与英文 Single-cell Best Practices。SC00 课程条目用于补充操作语境。
- 空间表达矩阵或分箱数据：查 OSTA 连续工作流，以及 Visium、Visium HD、SpatialExperiment 的平台条目。
- 成像空间转录组或空间蛋白组：查 OSTA 成像章节，以及 Xenium、CosMx、CODEX、IMC、Cellpose、形态 QC 与邻域分析。
- 单细胞与空间联合：查解卷积、label transfer、RCTD、cell2location、Xenium 与 Visium 聚合、iStar 或匹配单细胞参考的工作流。
- Niche、细胞邻域、共定位与通讯：查空间图、距离、密度、ligand-receptor、CellChat、COMMOT、NicheNet 或 imcRtools 类素材。
- CNV、轨迹、hotspot、spatial domain 与预后解释：进入下游统计，写明比较设计；来源论文结论不能视作本地已验证发现。
- 教材概念图、平台比较、流程示意或章节概括图：先使用可编辑的 Mermaid 源文件；确有图像表达需要时，再生成 schematic/infographic。

涉及论文方法时，带来源检索会返回可移用的步骤和适用条件。CAF 空间亚型从单细胞表达或空间质心开始，整合 Visium 时需明确使用 spot 去卷积结果。[Cancer Cell 方法卡](study-caf-spatial-2025.md)

泛癌和跨物种 TME 比较先做物种内 QC、注释和样本整理，再决定同源基因限制、参考迁移或重建图谱。空间定位需要另有相应平台数据。[Nature scTME 方法卡](study-nature-11270-2026.md)

已有逐 TLS 标签时，先按切片、组织区统计成熟构成。从头定位 TLS 时，有空间表达数据的项目走表达与形态联合路线，只有 H&E 的项目走图像检测。比较患者结局还需核对未检出 TLS 的切片、患者身份和随访。[Science TLS 方法卡](study-tls-atlas-2026.md)

H&E 整片用 [`tls-he-whole`](../../examples/studies/tls-he-whole.md)。先用 `tls_he_scan.py` 从图像生成组织掩膜，核对尺度与滑窗覆盖。用 `tls_he_whole.py merge` 合并重叠预测，在全局网格提取轮廓并裁图。用 `tls_he_classify.py` 逐个分期，再由 `tls_he_whole.py report` 读取参考 XML 比对。复核未匹配结构，分开记录检测结果与独立病理分期。

已选好窗口或已有裁图时用 `tls-he`。`tls_he_detect.py` 只演示固定窗口检测与原图裁剪。单结构图块可从 `tls_he_classify.py` 开始，只有 `Mature` 进入 P/S 判断。复裁保留同一结构 ID。

## 对象与平台条目

- `Scanpy/AnnData`：Python 对象 IO、QC、归一化、聚类、embedding、空间绘图与 AnnData 互操作。
- `Seurat`：R 单细胞/空间工作流、整合、聚类、注释与可视化。
- `SingleCellExperiment/SpatialExperiment`：Bioconductor 对象构建、QC、归一化、降维、空间坐标与 metadata。
- `Visium/Visium HD`：spot/bin 工作流、图像/坐标处理、考虑分割的映射、解卷积、空间 domain 与样本比较。
- `Xenium/CosMx/CODEX`：细胞级空间表、形态/蛋白特征、分割、细胞邻域、共定位、细胞通讯与跨平台整合。

## 外部 skill 参考

- Python/scverse：外部 `scanpy`、`anndata`、`scvi-tools`、`scvelo` 与 `cellxgene-census` 可供方法参考；SCST 来源与验证状态单独记录。
- 下游统计：按统计单位和比较设计使用 `pathway-enrichment`、`pydeseq2`、`statsmodels`、本地 `statistical-analysis`、本地 `networkx` 和 `umap-learn`。
- 真实数据图：生物信息模块模板优先 `bioinformatics-figureya-plotting`，发表用图优先本地 `scientific-visualization`；K-Dense `matplotlib`/`seaborn` 作为参考。
- 教材图示：本地 `markdown-mermaid-writing` 保存可版本管理的图源；本地 `scientific-schematics` 用于生成概念/流程图；K-Dense `infographics` 可供章节概括图参考。
- 生成示意图或信息图只用于表达，不能验证生物学结果、复刻论文图片或替代本地数据图。

## 选择依据

- 先查带来源的本地索引，再补充方法知识。
- 已知对象类型、平台或坐标系时，优先使用相应平台条目。
- 带版本的 R/SCE/SpatialExperiment 示例优先查 Bioconductor。
- 中文案例与操作方法入口优先查课程素材。
- 样本 metadata 缺失会影响路线、比较设计或验证状态时，再询问。

## 25章任务对应

[章节目录](../../references/scst_chapters.json) 连接任务标签、新旧章节、方法卡与核心案例。按实际研究任务选择章节，不能只按 `06-seurat-bioconductor` 等旧目录名判断内容。

规划条件比较的 pseudobulk 时，先确认 donor/sample、condition、cell type、raw counts、配对和批次，再建议模型公式。配对条件要检查供体阻断与设计矩阵满秩，不能直接复制非配对来源模型。单供体 PBMC 或单张空间切片不能支持有生物重复的条件效应推断。

核心脚本是经适配并在指定数据上运行的实现。两语言先检查共同原始输入与设计是否一致；不同实现的 UMAP、聚类、系数估计或显著性可以不同，须解释差异，不能把完全相同的输出作为验收要求。
