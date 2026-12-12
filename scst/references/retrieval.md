# 代码检索接口

每条候选的 `handoff.input` 给出前置文件或对象，`output` 说明预期产物，`next` 说明交给下一步前需要核对什么。结合原件、依赖和当前项目逐项比对。固定案例的字段、供体数与分组名只适用于该例。交接说明不改变验证状态，也不能证明项目已具备这些文件。

中心库脚本：`scripts/query_code_library.py`。它读取 JSONL 索引，返回代码候选与匹配依据。无需安装 Scanpy、Seurat 或数据库服务。

在当前研究项目中，可直接通过已联接的技能目录调用原脚本。入口自动定位中心库，保留工作目录和原脚本参数。省略 `--project` 时，方案写入当前项目的 `docs/analysis_plans/`。

```powershell
python -X utf8 '<技能目录>/scripts/scst.py' query --query '供体配对 pseudobulk' --language R --json
python -X utf8 '<技能目录>/scripts/scst.py' plan --goal '供体配对 pseudobulk' --language R
```

若找不到脚本，请将技能目录重新联接到完整仓库的 `scst/`。若两份索引都缺失，请恢复公开索引或本地完整索引，不要创建空库。

完整本地索引优先。公开克隆使用 `public_code_units.jsonl`，代码候选来自随仓库提供的精选脚本。没有匹配脚本时，`source_hints` 提供可查阅的来源，`gap_reason` 说明缺口。输出的 `index_scope` 区分 `complete-local` 与 `public-metadata`。第 6、10、17 章的教学路线来自[教学案例清单](../../examples/scst_teaching_cases.json)，在两种索引模式均可按 ID 查找。

[Python 空间平台示例](../../examples/spatial/README.md)在两种索引模式都可检索。Xenium 和 CosMx 从各自的细胞导出开始。Visium HD 要先确认任务是生成核分割掩膜，还是核查已有 Space Ranger 细胞分割结果。输入、来源和实测范围由各自的案例记录给出。

Visium HD 要从核掩膜汇总 2 µm 计数时，按 `--task bin-to-cell --platform 'Visium HD'` 检索。[固定图块实例](../../examples/spatial/visium-hd-chain-guide.md)记录坐标还原、bin 归属、两种矩阵来源和官方对照。

用 DOI、论文 ID 或显著的方法名查询，可返回 `study_methods`。例如 `CAF 空间邻域`、`scTME 标签迁移`。每条方法卡包含 `path`、论文地址、`author_code_access`、`validation_status` 和项目移用步骤。已公开作者代码提供固定来源，SCST 改写的代码另列在 `adaptations`。论文方法卡独立于代码候选排名和名额。显式任务限制适用模块，语言筛选也适用于改写脚本。跨平台的论文方法卡提供研究设计参考，实际运行前按各自路线确认输入是否适用。

```text
python <真实中心库>/scripts/query_code_library.py --query "TLS 成熟分期" --language R --json
python <真实中心库>/scripts/query_code_library.py --query "H&E TLS 整片检测和成熟分期" --verify-files --json
python <真实中心库>/scripts/create_analysis_plan.py --project . --goal "TLS WSI" --task tls-he-whole --language Python
python <真实中心库>/scripts/query_code_library.py --query "H&E TLS 检测和成熟分期" --language Python --verify-files --json
python <真实中心库>/scripts/create_analysis_plan.py --project . --goal "H&E TLS 检测和成熟分期" --language Python --verify-files
python <真实中心库>/scripts/query_code_library.py --query "供体配对 pseudobulk" --language R --task pseudobulk --limit 5 --json
python <真实中心库>/scripts/query_code_library.py --query scst-ch06-normalization-r --json
python <真实中心库>/scripts/query_code_library.py --query scst-core-pseudobulk-r --verify-files --json
```

Science TLS 卡的 `author_modules` 指向作者固定提交中的具体图或脚本。语言过滤同时作用于这些模块和 `adaptations`。图 5C 的 `fixed-input-counts-checked` 仅涵盖指定行对 CRC 表的计数与比例。SCST R 示例的固定输入记录单独返回。

| 起点 | 任务 | 返回内容 |
|---|---|---|
| H&E 整片，如 `TLS WSI` 或 `TCGA 肺鳞癌 TLS 组织掩膜 重叠滑窗 跨块去重` | `tls-he-whole` | [整片案例](../../examples/studies/tls-he-whole.md)以 `tls_he_whole.py` 登记。复跑先用 `tls_he_scan.py` 扫描。 |
| 预选窗口或单结构裁图，如 `H&E TLS 检测和成熟分期` | `tls-he` | [单窗口检测与单结构分期](../../examples/studies/tls-he-guide.md)各有一份 Python 脚本。 |
| 已有 TLS 分期表 | `tls-table` | 方法卡的 `adaptations` 提供按切片汇总的 R 示例。 |

整片和单窗案例都来自同一张 TCGA 肺鳞癌切片。公开副本保留各自的固定输入记录，`historical-only` 表示当前副本没有本地运行清单。作者两份分类脚本共核对六份图像，其中三份是作者示例，另三份是同一处结构的不同裁图。

可用过滤为 `--task`、`--language R|python|shell`、`--platform`。显式参数优先。自然语言中的已识别任务和平台也用于筛选，`resolved` 显示实际采用的筛选范围。Visium 和 Visium HD 各有自己的范围。请求涉及多个平台时，逐个核对输入和脚本适用条件。精确案例 ID 仍受显式筛选约束。

返回候选包括 `unit_id`、绝对 `source_path` / `local_code_path`、`source_version`、`source_origins`、`tasks`、`language`、`framework`、`input_object`、`platform`、`dependencies`、`chapter_ids`、`validation_status`、`source_available`、`code_available` 和 `match_reason`。原来的相对路径另行保留，便于维护。

中文任务词、英文函数和多任务标签共同参与匹配。`candidate_scope: source-reference` 表示来源参考，需要核对上下文和依赖。`candidate_scope: fixed-input-reference` 表示固定教材输入的参考脚本，需要核对新项目是否适用。

`resolved` 包括实际任务、语言、平台、观测单位、操作和明确缺失的计数层。自然语言中的排除条件和单一语言选择用于过滤，显式参数可纠正推断。核对实际输入后再使用，尤其注意多个平台、否定和配对描述。`endpoint-unknown` 时先确认比较的量。`partial-match` 表示只定位到相关操作，尚未确认能完成整个请求。

`--json` 默认返回最多五条候选。普通输出与草稿默认展示一到三条。显式 `--limit` 可调整数量。`applicability` 说明初步适用范围。只有读到实际代码并核对项目对象、关键字段、前置依赖、操作和输出，才能称为可直接复用。只找到标签导入、绘图或评分时，指出还缺哪一步。双细胞检测、上游定量、速度估计等只检查部分常见调用，未命中时保留资料入口和检索范围。

按研究案例检索时先看对应方法卡的作者资料与改写脚本。普通同名工具或绘图代码不自动列为该研究的实现。`exclude_doublet` 为真时排除已识别的双细胞检测调用，仍须核对脚本是否导入外部评分。已有 Visium HD 细胞矩阵的质控与从 bin 生成细胞矩阵分开查。

`candidate_form` 说明怎样使用候选。

| 值 | 含义 |
|:---|:---|
| `standalone-script` | 有维护案例，或源脚本有可定位的输入或命令行入口。按项目说明准备输入、依赖和配套文件。 |
| `notebook-cell` | 原 Notebook 单元或按单元顺序导出的代码。回到原 Notebook 核对内核、前序单元与 magic。 |
| `context-dependent-fragment` | 教材代码块、依赖其他对象或环境的代码，或尚无法确认独立入口的文件。先读来源上下文。 |

`code_check` 记录静态检查范围。Python 普通文件检查语法，R 普通检索检查已知抽取问题。本地逐条审查可用 R 的 `parse()` 补查语法。`excluded_candidates` 保留本次遇到的待回查 ID 和原因，目录树、插图调用与已识别的抽取残缺不会占用候选名额。精确查询此类 ID 可查看原因。代码形态、语法结果和历史实测分别记录。

`historical_validation_status` 记录已有实测。`evidence_status: historical-only` 表示已匹配历史记录和维护脚本，当前没有独立核对的本地运行清单。`manifests-matched` 表示脚本与清单匹配且输入输出文件存在，文件内容哈希待检查。`--verify-files` 的 `files-verified` 表示已核对清单所列输入和输出哈希。缺失、变化或失败的证据带有具体原因。`validation_method_reviews` 保留单项方法限制，例如第 6 章 R 的 SCTransform 收敛未确认。

方法卡适配项与索引案例都要看 `historical_validation_status`、`evidence_status` 和 `evidence_reason`。适配项的 `validation_status` 保留原记录口径，单看该字段不能认定本机文件或当前项目已验证。`registered-only` 只有登记。`changed`、`missing`、`invalid` 分别表示文件变化、缺失或证据无效。原件实测范围仍按原版本记录，另行适配后需重新核对。

统计检索先看原始计数在哪一层，再核对汇总键、比较方向和配对或批次。若同一供体有两个条件，仅按供体和细胞类型求和会把两次测量并为一列。逐列核对每个样本键只对应一个条件，汇总前后逐基因核对计数。只用 condition 建模的示例还需补供体项并重查秩。比例表若只列观察到的群，必须先对齐合格样本清单，才能区分零和缺访。

候选筛选依据常见调用与字段，可能漏掉自定义函数。原 Notebook 与检查点重复时优先原本。查看指定版本直接按代码 ID 查。表格调用、聚合步骤和完整检验要分开说明。即使文件形态是独立脚本，也可能只有一行可借用。适配时分别列出原件状态、改动、固定输入实测和新项目尚缺的证据。

占比制表、双细胞检测和部分 pseudobulk 聚合会在 `match_reason` 中给出候选文件的起始行 `operation_line` 与代码 `operation_code`。按函数名复核原文，特别是换行符转换过的文件。制表与检测的同目录、同来源系列中，重复单行调用只展示一条，未审校课程汇编与摘要按同一课程系列和版本比较。已遇到的同调用 ID 见 `same_call_ids`，可逐个直查不同上下文。只合并本次借用的步骤，输入质量、后续流程和验证状态各自独立。分组后有计数操作也需核实分母，检查缺失类别是否漏记。

空间检索核对 spot、bin 或分割细胞、坐标、图像比例、分割版本和切片身份。源码文件不可访问时说明可追溯性限制。

来源关系和完整任务目录见 [来源图](source-map.md) 与 [章节目录数据](../../references/scst_chapters.json)。本地实测证据只适用于登记过的脚本与固定案例。
