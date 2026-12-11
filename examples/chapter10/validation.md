---
title: 第10章固定输入实测记录
created: 2026-10-03
type: example-case
status: complete
topics: [kang, validation, R, Python]
source_files: [kang_pseudobulk.R, kang_pseudobulk.py, common.R, common.py]
related: [README.md]
wiki_role: example
source_count: 4
last_reviewed: 2026-10-03
claims: []
relations: []
---

# 第10章固定输入实测记录

两份独立维护脚本退出码0，随后核对当前脚本/helper字节、运行产物hash与跨语言数值契约。验证范围仅为固定输入及所列参数；完整日志和对象保持本地。

## 数值结果

原始聚合矩阵15706×16，全部8供体ctrl/stim配对；counts总量13052326、逐元素最大差0。模型矩阵秩9，残差维度7；同一3765基因拟合，log2FC相关0.999968215、绝对差中位数0.001460。padj<0.05时R/Python分别为2353/2421。

## 输入身份与校验值

来源：Kang 2018, Single-cell best practices public Lamin artifact。数据取得时间：2026-10-03T02:55:17.950737+00:00。

| 输入 | SHA256 |
|:---|:---|
| outputs/core_validation/data/kang/counts.mtx | f855656ae96d86671860072424e9ea40f2dcf903c062ab05e2b18f2bd2b17231 |
| outputs/core_validation/data/kang/cell_metadata.csv | bcf91df74887f8299931d771954a0a1e724db5c2001d1c588ad87e43203bd995 |
| outputs/core_validation/data/kang/genes.csv | a771dec414f707d60755ce549cedb367ac97a4a24b643bb66a31bbf00968fdf7 |

## 实际环境与参数

- scst-ch10-pseudobulk-r：R=R version 4.6.0 (2026-04-24 ucrt), Seurat=5.5.0, DESeq2=1.52.0, SpatialExperiment=1.22.0, scDblFinder=1.26.7, Matrix=1.7.5。
  参数：`{"cell_type": "CD14+ Monocytes", "cell_min_genes": 200, "gene_filter": ">=10 counts in >=8 pseudobulks", "design": "~ replicate + label", "contrast": ["label", "stim", "ctrl"]}`。
  维护源SHA256：`bc860d4874ce7225f10a69f031bb93bc76ac30a219cf1fba414a3627b3d4c77a`；helper SHA256：`b02ab33c16cc7e092286c1563afb965f5e8102b3d2eeab050abdab9481dc642a`。
- scst-ch10-pseudobulk-python：python=3.12.13, scanpy=1.12.4, anndata=0.13.2, numpy=2.5.3, scipy=1.18.1, pandas=3.0.6, pydeseq2=0.5.4。
  参数：`{"cell_type": "CD14+ Monocytes", "cell_min_genes": 200, "gene_filter": ">=10 counts in >=8 pseudobulks", "design": "~ replicate + label", "contrast": ["label", "stim", "ctrl"]}`。
  维护源SHA256：`2fbf688ee2a2d644b643dcfe7013b2a288d6d45c0102f6d6032f726db7b588d2`；helper SHA256：`b0358c28c802a10cf4ffed85e0ab1a9d59050bcb721116fe53872e283fc861d4`。

## 警告与解释限制

R保留S4Vectors构建于R 4.6.1的提示，运行版本为4.6.0。SciPy读取MatrixMarket的返回类型出现DeprecationWarning；退出、读入与数值核对通过。警告和完整session/日志hash见JSON，不隐藏版本差异。

两实现效应高度一致，但标准误、离散度、过滤/异常处理与优化可能使FDR名单不同。本轮未逐项隔离这些实现差异的贡献，没有判定某个实现更正确。未运行效应收缩、OSCA嵌合小鼠/Zeisel专题或其他细胞类型。

页面分步代码的运行记录另见validation-record.json的inline_code_validation；来源专题保持未运行。教材语言与知识覆盖审查不替代读者反馈或专业人工审阅。
