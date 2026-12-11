---
title: 第6章固定PBMC实测记录
created: 2026-10-03
type: example-case
status: complete
topics: [validation, normalization, feature-selection]
source_files: [normalization.R, normalization.py]
related: [README.md]
wiki_role: example
source_count: 2
last_reviewed: 2026-10-03
claims: []
relations: []
---

# 第6章固定PBMC实测记录

2026-10-03，两份独立脚本退出码均为0，随后核对输入、当前脚本、对象/表格hash和两语言矩阵。下面是实际运行摘要；完整命令和结果在validation-record.json，完整对象及日志保留本地。

## 输入

10x PBMC3k v1/hg19：2700细胞、32738基因。QC条件为检测基因数>200且<2500、线粒体比例<5%，然后至少3细胞检出。

| 输入文件 | SHA256 |
|:---|:---|
| matrix.mtx | 7d92358b9d29128a225c50f2a662d6ccca9c71bc665e0af82692ed1361eb94e4 |
| genes.tsv | 8778dd78085086be6dcafa8334f95f7cf76b25526e8ef2b63186db5127a1492c |
| barcodes.tsv | 58c2a224a2b4258f7e8799a18890bda6d23824b247b80db2b08a0dcc36a4c660 |

## 数值结果

QC后2638细胞、13656基因；ID顺序相同，原始counts最大差0，缩放后最大差2.27×10⁻¹³，自然log1p后最大差8.88×10⁻¹⁶。主路线各选2000个HVG，交集1508，Jaccard约0.605。算法分别为Seurat VST和Scanpy seurat分箱，名单不同不能直接判错。

## 实际环境与脚本

- scst-ch06-normalization-r：R=R version 4.6.0 (2026-04-24 ucrt), Seurat=5.5.0, Matrix=1.7.5, SingleCellExperiment=1.34.0, scran=1.40.0, scuttle=1.22.0, sctransform=0.4.3；脚本SHA256=f73466e298906512e0507df82f2db9a74ab92c639c31d5a35f57daf533280614。
- scst-ch06-normalization-python：scanpy=1.12.4, anndata=0.13.2, numpy=2.5.3, scipy=1.18.1；脚本SHA256=fc775f0e55f4e929479e3317524167c98cb4a7b8b5a46fea4d8d1fb555ccb90a。

R还检查scran正因子、原始counts保留、SCT残差有限；Python还检查解析Pearson特征表。scran/scuttle有API弃用提示，S4Vectors提示构建于R 4.6.1；当前R为4.6.0。glmGamPoi未安装，SCT使用原生拟合。SCT拟合产生iteration/alternation limit及NaNs produced警告：最终残差有限，但模型收敛尚未确认，不把它标为拟合诊断通过。SciPy读取出现稀疏矩阵默认返回类型的DeprecationWarning，但读取与数值检查通过。

## 结果范围

通过状态仅适用于当前脚本、固定输入和参数。没有执行批次比较、DE、聚类优劣或生物学正确性的验证。来源专题Zeisel、Richard、416B、Segerstolpe、CellBench、scry和seurat_v3未运行。用户已认可讲解标准；专业人工审阅与SCT收敛限制仍保留。
