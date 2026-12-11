---
title: 第10与17章详细样稿交付审阅记录
created: 2026-10-03
type: maintenance
status: needs_review
topics: [teaching-review, pseudobulk, spatial-qc, source-coverage]
source_files: [../../book/chapters/10-pseudobulk-differential-expression/正文.md, ../../book/chapters/17-spatial-qc-geometry/正文.md]
related: [ch06_delivery_review.md, ch10_ch17_preflight.md, ../teaching_coverage/ch10.md, ../teaching_coverage/ch17.md, ../teaching_coverage/book_section_plan.md]
wiki_role: maintenance
source_count: 2
last_reviewed: 2026-10-03
claims: []
relations: []
---

# 第10与17章详细样稿交付审阅记录

用户已认可第6章的实际讲解标准并要求继续。本轮把第10、17章写成完整的详细教程，补足背景、手算、原理、分步操作、读图、排错和练习答案。两章的教学内容等待读者反馈；运行与工程检查分别记录。25章的逐节改写方案已建立，其余22章尚未按这次标准完成改写。

## 阅读入口与保存范围

- [第10章正文](../../book/chapters/10-pseudobulk-differential-expression/正文.md)：从供体相关性到Kang八供体配对统计。
- [第17章正文](../../book/chapters/17-spatial-qc-geometry/正文.md)：从空间输入和几何到Visium QC及成像专题。
- [第10章来源台账](../teaching_coverage/ch10.md)、[第17章来源台账](../teaching_coverage/ch17.md)：逐项定位讲解来源与采用方式。
- [全书逐节方案](../teaching_coverage/book_section_plan.md)：25章200项计划知识点及前置、来源与连续案例。
- 本地 HTML 生成在 `book/_book/`，公开版见 [SCST 在线教材](https://luvega.github.io/SC_ST_skills/)。

重写前仓库提交为`524e8948e35359604103d89aa932bdcd2233c5aa`，已跟踪仓库文件及已渲染页面的快照保存在`outputs/maintenance/teaching_calibration_20261003/`。快照记录用户的原话和适用范围。历史十二章、完整课程转录、原书和镜像保持原样。

## 第10章形成的学习过程

以八位供体的ctrl/stim实验说明细胞、样本和供体的关系，先讲同供体相关性，再用简化方差演算解释伪重复。两个供体、八个细胞、两个基因的示意矩阵连续聚合成四个样本，检查每基因和总体计数守恒。

配对模型逐项解释计数、均值、供体基线、条件效应与size factor；通过两供体编码过渡到实际16×9设计矩阵。明确秩9、残差维数7与默认Wald正态近似的区别。样本缺失、细胞类型缺失和零计数基因分别处理。

样本尺度从median-of-ratios演算进入；负二项的均值与离散度用数值例子解释。拟合、预过滤、独立过滤、Cook’s处理、Wald、BH、NA及效应收缩按发生顺序讲解。R和Python各自从固定输入读入，前置变量连续，短代码之后解释参数、对象与输出。

五幅图包括示意聚合、实际样本覆盖/设计、ISG15供体配对、火山/MA式图和离散度/两语言对照。每幅图说明轴、点、颜色、参考线与异常复核。十二道练习提供答案、理由和常见错误。OSCA嵌合小鼠、Mesenchyme、edgeR、多标签比较和Zeisel入口作为独立来源专题，保留数据差异和未本地运行的状态。

## 第17章形成的学习过程

先解释spot、bin、分割细胞与分子的观测单位，再连接counts、barcode、坐标、图像和scalefactors。用错序barcode例子说明相同行数不代表正确对应；用fullres→lowres、轴交换、距离/面积和仿射手算说明几何含义。

R路线从H5读入到SpatialExperiment、图像、基础QC及overlay；Python独立完成AnnData路线。两者保留原始坐标，在绘图副本中缩放。FFPE/CytAssist探针输入的QC解释与PBMC不同，feature目标集、组织覆盖、图像方向及标记大小均作明确说明。

七幅图中六幅是新绘的示意或本地结果，另复用已有、带来源与CC BY记录的同源Visium组织overlay。正文从分布到空间位置、组织图及探索性global/local flags连续读图。k=6的教学标记不冒用SpotSweeper名称，也不自动排除spot。

分割专题用六个分子与移动边界演示3/3变为5/1，解释欠分割、过分割、spatial bleeding与z方向混合。Xenium/CosMx专题保留输入、控制探针、面积/密度、IF、FOV局部/全局坐标、border及综合评分。旧SpaceTrooper来源与当前上游在API、评分方向及阈值定义上的差异有处理依据。十二道练习包含几何、控制分母、边界、参数和解释题，均有答案和理由。

## 素材采用与来源分歧

| 章节 | 逐点记录 | 不同来源文档 | 具体记录内容 |
|:---|---:|---:|:---|
| 第10章 | 41 | 9 | 原书/译文、旧稿、课程转录、配对设计、过滤与FDR分歧 |
| 第17章 | 54 | 13 | OSTA新旧来源/译文、旧稿、课程入口、输入、分割与评分版本 |

每条记录保留source ID、版本、文件和片段hash、位置、教学问题、正文锚点、采用方式、处理理由及关联图表/代码/练习。译文用于定位和辅助表达，官方核对笔记标为二级材料，专业陈述回到原书和原始方法资料。合并记录保留去向，不采用有具体理由。

Python来源中因PCA不突出而删去供体项的示例，本章按实际配对保留供体。OSCA来源适配修复过滤后设计与group的对齐风险。成像来源把0.5称为percentile的注释与发布版默认绝对分数设置不同，正文分别说明两种规则。没有声称本轮已经系统审完388份材料，也没有将来源全部运行输出搬入教材。

## 实际运行和结果

四份完整教学脚本及页面中四条独立语言路线均在固定输入上实际运行。页面R各4段、Python各3段，从新会话连续运行，结果与同语言维护脚本核对。复核时发现两种语言的日志原来共用文件名，已改为各自保留`.R.log`/`.py.log`并重跑四条路线；最终记录保存各自命令、脚本hash和日志hash。

| 案例 | 固定输入及检查 | 实际结果 |
|:---|:---|:---|
| Kang R/DESeq2与Python/PyDESeq2 | 8供体16样本；同一细胞筛选、求和、基因过滤和配对设计 | 原始聚合15706×16、总量13052326、逐元素差0；3765拟合基因；设计秩9 |
| 两语言DE输出 | 相同基因、样本与contrast后比较效应 | log2FC相关0.999968215、绝对差中位数0.001460；padj<0.05为2353/2421 |
| Visium R/SpatialExperiment与Python/AnnData | 同一乳腺来源的矩阵、位置、图像和比例 | 4992 spots×18085 features、总量115297808；counts差0、坐标及QC一致；scale容限1e-12 |

数据版本、输入hash、环境、参数、命令和输出在[第10章运行记录](../../examples/chapter10/validation.md)、[第17章运行记录](../../examples/chapter17/validation.md)及其随书JSON中。R保留S4Vectors构建版本提示，SciPy保留稀疏读取弃用提示；没有隐去警告。标准误和FDR名单差异的具体贡献尚未逐项隔离。

未执行的OSCA/Zeisel、效应收缩、Xenium/CosMx、registration、SpotSweeper、hangnail和SpaceTrooper评分继续保持来源或适配候选状态。第6章SCT拟合警告与收敛未确认状态不因用户认可讲解而提升。图表的可读性与数值核对不替代病理、生物学或统计假设验证。

## 工程检查与页面回读

正文同步25章、三份来源台账及本地来源hash、book结构、wiki本地链接、skill检查通过；项目测试113项通过。36页HTML完整渲染，5531处本地链接无失败；原14份核心下载及第6/10/17章4/6/6份精选文件、ZIP与维护源一致。

浏览器实际查看第10/17章：五图/七图全部加载，45/63个MathJax公式无错误；每章十二个练习答案结构齐全，分别展开设计矩阵题、缩放题确认答案显示。逐幅检查新图，修正颜色、顺序、边界及轴的正文描述。页面截图与详细技术记录保存于`outputs/maintenance/teaching_calibration_20261003/`。

素材清点报告审阅结果为16011个文件、相对旧baseline新增88/变化96/删除0；这些数字包含此前阶段，不代表本轮新增素材数。本轮未重置baseline，原始来源文件不改写。七个方法卡连接详细正文、案例、台账和验证；既有code/unit IDs及JSONL检索接口保持。

继续使用personal-writing-style适用性判断、shuorenhua保真回读与sepia技术教程路线，记录于[写作skill使用说明](../writing_skill_provenance.md)。必要背景、公式符号、因果条件和前置操作均保留。当前个人档案没有已确认的教学文风，未以基金材料代替教学个人风格。

## 后续内容审阅与全书改写

本轮完成第10、17章的具体样稿和本地预览。接下来从读者反馈核对：供体与模型是否能够逐步理解；空间输入与几何操作能否独立完成；成像来源专题的背景和界面是否足够清楚；习题答案是否解释了原因。自动测试和篇幅均不能替代这些判断。

其余22章的176项计划知识点等待逐点阅读素材并建立实际采用记录。按已批准顺序推进第1—9、10—15、16—22、23—25章，同时更新代码说明、方法卡、案例与skill关系。全书内容审阅与必要检查完成后统一更新公开网站。
