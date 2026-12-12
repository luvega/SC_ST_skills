# 在研究项目中使用 `$scst`

已安装 `$scst` 时，在 Codex 打开研究项目，把这段话贴进对话框。这个问题无需准备数据。首次安装请先看[在 Windows 上连接代码库](#在-windows-上连接代码库)。

```text
$scst 同一批供体在刺激前后各采一次血。我想知道 CD8 有没有变化。
请举例区分样本检出率、CD8 在 T 细胞中的占比和 CD8 群内基因表达。
分别需要哪些数据？只讨论，不读项目文件，不执行命令，不写文件。
```

`$scst` 是 Codex 的对话入口。它能帮你选指标、查 R 或 Python 脚本、核对样本设计、写分析方案。提问时说清手头有什么、希望得到什么、允许它做什么。

## 在 Windows 上连接代码库

下载并解压[完整仓库](https://github.com/luvega/SC_ST_skills)，或使用已有的本地仓库。保留 `scst/`、`scripts/`、索引和示例。安装脚本只建立目录联接。只复制 `scst/` 会找不到中心库脚本。以下命令使用 PowerShell 和 Python 3.10 或更高版本。检索和核对样本表无需安装 Seurat 或 Scanpy。

先把两个路径换成本机已有的目录。在同一个 PowerShell 窗口执行后续步骤。

```powershell
$repo = 'E:\Tools\SC_ST_skills'
$project = 'E:\Research\CurrentProject'
python --version
```

选择一种安装范围。

**本机多个项目共用**时，默认入口在用户目录下的 `.codex\skills\scst`。设置过 `CODEX_HOME` 时使用该目录。

```powershell
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
& "$repo\scripts\install_scst_skill.ps1" -CodexDirectory $base
```

**只在当前项目使用**时，把入口装到该项目的 `.agents\skills\scst`。

```powershell
$base = Join-Path $project '.agents'
& "$repo\scripts\install_scst_skill.ps1" -CodexDirectory $base
```

看到 `SCST skill entry` 后，确认箭头右侧指向仓库里的 `scst`。在 Codex 里打开研究项目的新对话，试用开头的提问。要亲自核对入口，可在研究项目中运行下面的只读查询。

```powershell
Set-Location -LiteralPath $project -ErrorAction Stop
$entry = Join-Path $base 'skills\scst\scripts\scst.py'
python -B -X utf8 $entry query --query scst-core-pseudobulk-r
```

应看到 `Library` 和案例 ID。后面的命令都在这个研究目录运行，样本表和方案路径以这里为准。重新打开 PowerShell 时，重新设置路径和 `$base`，再运行上面这段即可。

## 换成自己的课题，怎样提问

需要判断当前课题时，指明 README、交接清单或样本表的版本。区分已收到、待交付和确定缺失的材料。用代号替代真实标识，映射表单独保管。只提供获准共享的必要字段。下面的文件名可以替换。

| 想要的结果 | 贴给 Codex 的问题 |
|---|---|
| 只找脚本 | `$scst 只查供体配对的 R pseudobulk 脚本。列出脚本 ID、输入、输出、需要改的地方和实测范围。不跑候选，不写文件。` |
| 只读核算 | `$scst 先读 scst-demo.csv。比较 CD8 群内表达，pre 为参照，控制供体和批次。若去掉 P4_post，只看完整配对，还能估计刺激效应吗？允许只读核算，不拟合，不写文件。` |
| 要书面方案 | `$scst 读 scst-demo.csv，按 t_pool 作分母比较 pre 和 post 的 CD8 占比。给出配对规则、检查点和建议图，另存到当前项目的 docs/analysis_plans/。不要执行分析。` |
| 禁止命令 | `$scst 只根据我贴出的表头和记录手算。不要执行任何命令、读取其他文件或写文件。标明哪些判断仍待核实。` |

“不跑分析”仍允许只读核算设计。禁止任何命令时要明确写出这一点。直接用 PowerShell 核算时，脚本不会读取项目 README，需要你指定表和比较条件。

空间组学请写明平台、观察单位、切片与供体的关系，以及坐标、图像或分割结果是否齐全。

```text
$scst Visium HD 有 8 µm bin 的计数和坐标，尚未收到配准图像和分割结果。
两张切片来自同一供体。想展示组织边缘低计数，现在哪些图可以画？
哪些判断要等图像和组织边界核对后再做？只给选图建议，不画图。
```

## 准备一张能核对的样本表

用 UTF-8 的 CSV 或 TSV。下面的虚构汇总表每位供体每个条件有一份生物样本，每份样本一条 CD8 记录。`donor` 标识独立供体，`sample` 标识这次取样，`condition` 区分刺激前后，`batch` 是批次。`cell_type` 写目标群，`n_cells` 是该群通过质控的细胞数，`t_pool` 是同一样本合格 T 细胞总数。

以下步骤会在当前目录新建 `scst-demo.csv`。同名文件已存在时会停止写入。

```powershell
@'
donor,sample,condition,cell_type,batch,n_cells,t_pool
P1,P1_pre,pre,CD8,X,20,100
P1,P1_post,post,CD8,Y,30,150
P2,P2_pre,pre,CD8,X,12,80
P2,P2_post,post,CD8,Y,18,90
P3,P3_pre,pre,CD8,X,15,100
P3,P3_post,post,CD8,Y,22,110
P4,P4_pre,pre,CD8,Y,10,50
P4,P4_post,post,CD8,X,15,60
'@ | Out-File -LiteralPath .\scst-demo.csv -Encoding utf8 -NoClobber
```

每次只选一个指标。以 P1 为例，两个条件都检出了 CD8，细胞数从 20 增至 30，占比却同为 20%。这张表不能告诉你 CD8 内的哪个基因变了。

| 要回答的问题 | 任务与核对方法 |
|---|---|
| 有多少样本检出 CD8？ | `sample-detection` 在有合格母群的样本中，统计至少有 1 个 CD8 的样本数。只看完整配对时，按组用 `paired_detected_by_condition` 除以 `complete_pairs`。 |
| 每份样本中 CD8 占 T 细胞的多少？ | `composition` 逐份计算 `n_cells / t_pool`。与检出任务一样，传入 `--count-col n_cells --denominator-col t_pool`。 |
| CD8 群内基因表达是否变化？ | `pseudobulk` 先核对两侧都有 CD8 的供体。实际分析还要按细胞 ID 对齐注释和原始基因计数，在每份样本的 CD8 内逐基因求和。 |

示例里 pre 和 post 各有 4 份合格样本，检出率都是 4/4。没有供体改变检出状态，只能描述检出情况。想看同一供体的占比是否变化，可看 P2，刺激前为 12/80（15%），刺激后为 18/90（20%）。

母群大于零且确认 CD8 为零时，占比记 0，检出记否，该侧没有可汇总的 CD8 表达。分母为零、缺访或记录缺失时，先查清原因。不要补零。重复建库先核对是否来自同一份样本。

## 排除一个样本后，还能分开刺激和批次吗

在上面的表里，假设质控决定排除 `P4_post`。以 `pre` 为参照，比较 `post`。下面的命令只读样本表，返回 JSON，不改原表、不写方案、不拟合模型。

```powershell
python -B -X utf8 $entry plan --check-design --goal '比较 CD8 群内基因表达' --task pseudobulk --adjust-batch --metadata scst-demo.csv --target-cell-type CD8 --contrast pre post --exclude-samples P4_post
```

`--exclude-samples` 后写一个或多个样本 ID，用空格分隔。若要排除 P4 的全部样本，改用 `--exclude-donors P4`，也可列多个供体。先用 `--task` 明确比较指标，再给出 `--metadata`、`--target-cell-type` 和 `--contrast`。不筛选时去掉整个排除参数及其 ID。

样本 ID 要能唯一对应供体、条件和批次。两个供体都用了同一个样本编号时，先回到交接清单查清对应关系，在工作副本中建立唯一编号。不要拿 `NA` 一类缺失标记当作要排除的样本。若同一份样本的 CD4、CD8 各占一行，先按样本核对两行是否齐全、是否重复，再计算 CD4 与 CD8 合计数作为分母列。缺行时先查明原因。

先核对筛后完整配对数 `design_coverage.complete_pairs`。再把筛前的 `before_filter.design_assessment` 和筛后的 `design_assessment` 放在一起看。两次都只用完整配对建立设计矩阵。

| 纳入范围 | pre / post 样本数 | 完整配对 | 供体和批次的秩 | 加入条件后的秩 | 剩余自由度 | `status` |
|---|---|---|---|---|---|---|
| 筛前 | 4 / 4 | 4 | 5 | 6 | 2 | `estimable` |
| 排除 P4_post 后 | 4 / 3 | 3 | 4 | 4 | 2 | `confounded` |

秩表示模型能分辨的独立信息有多少。筛前有 4 位供体和 1 个批次差异。P4 的批次顺序与另外三人相反，加入条件后秩增加 1，刺激效应可估计。8 份样本减去秩 6，剩余 2 个自由度。

筛后 `P4_pre` 仍在样本表里，但没有配对对象。参与模型的 6 份样本只有 P1、P2、P3 的记录。三人都在 X 测 pre，在 Y 测 post。此时条件列和批次列相同，秩停在 4。**即使还剩 2 个自由度，也无法区分刺激和批次的影响。** 应暂停这项校正批次的条件检验。更换保留样本后需重新核算。

## 读懂结果，再决定是否写方案

`design_status` 保留旧版的总体提示，`design_issues` 列出具体问题。判断能否继续要分开看两件事。

1. **保留的样本能回答问题吗？** 在 `design_assessment` 里先看 `scope`，确认核算范围。`rank_without_condition` 和 `rank_with_condition` 是上表的两个秩，`estimable` 表示能否单独估计条件效应。若 `status` 为 `saturated`，即使条件可估计，剩余自由度 `residual_df` 也已用完，不能据此检验。遇到 `unknown` 或 `no-pairs`，先查缺失信息或配对关系。
2. **有合适的原始基因计数吗？** 比较群内表达时，把已确认的计数交付情况写进 `--goal`，再看 `raw_counts_status`。示例没有交代，返回 `unknown`。`reported` 表示已声明有原始计数，`missing` 表示缺失，`conflict` 表示信息冲突。`--input` 只检查路径。先核实矩阵内容、计数层的出处和细胞 ID，再决定能否用计数模型。归一化表达不能取整代用。

确实要写方案时，在同一条命令中去掉 `--check-design`，保留筛选条件。查看返回的 `plan` 路径。默认在当前研究项目的 `docs/analysis_plans/` 新建 Markdown 初稿，重名时另存版本。受阻的比较仍须在方案中写明限制。`analysis_executed: false` 表示没有跑分析。

## 核对脚本证据和隐私

```powershell
python -B -X utf8 $entry query --query scst-core-pseudobulk-r --verify-files --json
```

先看 `index_scope` 确认使用了哪个索引，再看 `resolved` 里的任务、平台和语言。按 ID 查询时，这些筛选项可以为空。展开 `candidates`，按候选的 `handoff` 逐项比对输入、输出和下一步检查。`historical_validation_status` 记录固定案例的历史实测。`evidence_status` 说明本机能核实到哪一步。

- 刚下载公开仓库时，这个案例通常显示 `public-metadata` 和 `historical-only`。本机能核对历史记录及所列脚本，缺少本地运行清单。
- `manifests-matched` 表示脚本与运行清单匹配，输入输出文件存在，内容哈希仍待检查。
- `files-verified` 表示已核对清单所列输入输出的哈希。`--verify-files` 不会重跑案例。固定输入的结果只适用于相应脚本和案例。换成自己的数据或改过脚本后，需要另行验证。

打开检索到的 [Kang 配对示例](../examples/core/kang_pseudobulk.R)，可以看到它指定了 8 位供体的 `CD14+ Monocytes`，读取 `counts.mtx` 和配套基因、细胞信息表，使用 `~ replicate + label`，没有批次项。前面的 4 人 CD8 样本表只够核对设计，不能直接交给这个脚本做差异表达。

转发 JSON、截图或方案前检查供体和样本 ID、文件路径与自由文本。只读核算也可能在结果中显示这些信息。

## 遇到问题时

| 看到的现象 | 先查什么 |
|---|---|
| Codex 找不到 `$scst`，或提示找不到中心库脚本 | 在研究项目中运行 `Test-Path -LiteralPath $entry`。核对安装范围和联接目标。仓库移动过时，恢复完整仓库并重新联接。若提示已有其他入口，先核对它的目标，保留原目录。 |
| 找不到索引或只有公开元数据 | 核对仓库 `materials/markdown/code_library/` 下的 `public_code_units.jsonl` 或 `code_units.jsonl`。`index_scope: public-metadata` 是公开副本的正常结果。未分发的源码按 `source_hints` 追溯。 |
| 样本数不对，或设计状态为 `unknown` | 确认表版本、组名顺序、目标群拼写、缺失码和技术重复。列名不同时显式传入 `--donor-col`、`--sample-col`、`--condition-col`、`--cell-type-col`、`--batch-col`。若 `truncated` 为真，先整理完整样本汇总表。 |

更多用法见[分析规划与样本设计](../scst/references/analysis-planning.md)、[检索结果字段](../scst/references/retrieval.md)和[空间平台实例](../examples/spatial/README.md)。
