---
title: 第17章固定输入实测记录
created: 2026-10-03
type: example-case
status: complete
topics: [visium, validation, R, Python]
source_files: [visium.R, visium.py, common.R, common.py]
related: [README.md]
wiki_role: example
source_count: 4
last_reviewed: 2026-10-03
claims: []
relations: []
---

# 第17章固定输入实测记录

两份独立维护脚本退出码0，随后核对当前脚本/helper字节、运行产物hash与跨语言数值契约。验证范围仅为固定输入及所列参数；完整日志和对象保持本地。

## 数值结果

4992 spots×18085 features，总计数115297808，ID和原始counts逐元素一致，最大差0。坐标一致、QC数值一致；图像尺寸[543, 600]，scalefactors核对容限1e-12。

## 输入身份与校验值

来源：OSTA.data OSF directory Visium_HumanBreast_Janesick。数据取得时间：2026-10-03T02:50:08.077708+00:00。

| 输入 | SHA256 |
|:---|:---|
| outputs/core_validation/data/visium/Visium_HumanBreast_Janesick/outs/filtered_feature_bc_matrix.h5 | 6b00ec1f4abcafde2d2f140ea0456553dd47b8279c684a38eaa45adc09e72a4b |
| outputs/core_validation/data/visium/Visium_HumanBreast_Janesick/outs/spatial/tissue_positions.csv | fd8953276dad4f010ab1a876fb6eff78b7fca641e4ee1b268dd4d5e46fe33492 |
| outputs/core_validation/data/visium/Visium_HumanBreast_Janesick/outs/spatial/scalefactors_json.json | 050ed3a08e48bd99bb9055584b455390e7aa82c6aa8d4622676808e7145142c0 |
| outputs/core_validation/data/visium/Visium_HumanBreast_Janesick/outs/spatial/tissue_lowres_image.png | 4edf63260b792b1219b2eda3b80e246deb6898f7a46e40908d69efac8f5b5d4b |

## 实际环境与参数

- scst-ch17-visium-r：R=R version 4.6.0 (2026-04-24 ucrt), Seurat=5.5.0, DESeq2=1.52.0, SpatialExperiment=1.22.0, scDblFinder=1.26.7, Matrix=1.7.5。
  参数：`{"x": "pxl_col_in_fullres", "y": "pxl_row_in_fullres", "scale": 0.027815122, "image_origin": "upper"}`。
  维护源SHA256：`2871adbbee74d25c488d9e4064a18fa484287b34fd7cfca5e5085c1605a39dce`；helper SHA256：`2e48a16796053deb5f7a2c80612332b5d8e3d3da3b6054a6f864af94fe5e9836`。
- scst-ch17-visium-python：python=3.12.13, scanpy=1.12.4, anndata=0.13.2, numpy=2.5.3, scipy=1.18.1, pandas=3.0.6, pydeseq2=0.5.4。
  参数：`{"x": "pxl_col_in_fullres", "y": "pxl_row_in_fullres", "scale": 0.027815122, "image_origin": "upper"}`。
  维护源SHA256：`9e5a81e678357f7f0c5603cbb98a160e7fdf6032fa3affe3f2fc5daf055d258b`；helper SHA256：`86c3d282675b99b48825fed649d74e51de3dbbe6cf5920c8ace29e1d9a1e7661`。

## 警告与解释限制

R保留S4Vectors构建于R 4.6.1的提示，运行版本为4.6.0。SciPy读取MatrixMarket的返回类型出现DeprecationWarning；退出、读入与数值核对通过。警告和完整session/日志hash见JSON，不隐藏版本差异。

本轮没有自动删spot，没有验证registration、Visium HD、分割、Xenium/CosMx、SpotSweeper、hangnail或SpaceTrooper评分。QC图不能证明病理标签或空间因果关系。

页面分步代码的运行记录另见validation-record.json的inline_code_validation；来源专题保持未运行。教材语言与知识覆盖审查不替代读者反馈或专业人工审阅。
