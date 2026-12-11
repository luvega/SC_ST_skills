---
title: 第17章乳腺Visium空间QC与几何信息运行说明
created: 2026-10-03
type: example-case
status: active
topics: [visium, teaching, R, Python]
source_files: [visium.R, visium.py, common.R, common.py]
related: [validation.md]
wiki_role: example
source_count: 4
last_reviewed: 2026-10-03
claims: []
relations: []
---

# 第17章乳腺Visium空间QC与几何信息运行说明

这套脚本与教材分步操作配套，使用固定输入做可重复的小实例。R/Python维护脚本分别实际运行，页面中的主路线代码另外在新会话连续运行。数据、完整对象、日志和源文件留在本地；下载包只提供代码、说明与小型实测记录。

## 先准备环境和输入

两种语言各选一条完整路线。Python使用独立环境，依赖见SCST仓库`environments/core-python/requirements.lock.txt`；R使用项目renv库，版本见`environments/core-r/renv.lock`。下载代码不会安装软件或数据，其他项目也必须显式指定输入/输出。

脚本和对应的common.py/common.R必须放在同一目录。不要改文件名后继续依赖helper的入口识别。输出目录应为新目录，重跑同一路径会覆盖对应生成结果，输入不会改写。

在SCST仓库根目录，固定数据可由`outputs/core_validation/python/.venv/Scripts/python.exe scripts/validation/prepare_core_data.py --dataset visium`明确下载/导出。此准备工具有自己依赖和source_manifest；在其他项目可直接提供满足契约的文件，并先核对版本/hash。

输入根目录下应有Visium_HumanBreast_Janesick/outs/filtered_feature_bc_matrix.h5，及outs/spatial/tissue_positions.csv、scalefactors_json.json、tissue_lowres_image.png。文件必须同源，GEO GSM7782699/OSTA.data OSF 5n4q3。本例为FFPE/CytAssist探针式常规Visium；脚本固定检查4992 spots×18085 features，不适用于直接读取HD、Xenium或CosMx。

坐标x=pxl_col_in_fullres、y=pxl_row_in_fullres，对象保存fullres坐标，绘图副本乘tissue_lowres_scalef=0.027815122。lowres图像宽543、高600，原点在左上。array_row/col不是像素，scalefactor也不是微米换算。

## 从其他项目运行

以下路径为示意，替换为自己的独立环境、文件和项目库；把Python或R中的一条命令作为完整路线。

```powershell
& 'E:/my-project/.venv/Scripts/python.exe' 'E:/my-project/scripts/visium.py' --input 'E:/shared-data/visium' --output 'E:/my-project/outputs/ch17_python'
& 'C:/Program Files/R/R-4.6.0/bin/Rscript.exe' --vanilla 'E:/my-project/scripts/visium.R' --input 'E:/shared-data/visium' --output 'E:/my-project/outputs/ch17_r' --r-library 'E:/my-project/renv/library/windows/R-4.6/x86_64-w64-mingw32'
```

## 产物与检查

输出包括原始counts/两轴ID、metadata.csv、coordinates.csv、scalefactors.json、spatial_qc.png、SpatialExperiment rds或AnnData h5ad与validation_manifest.json。检查barcodes、非负整数、坐标顺序/范围、图像、scale与QC，再复核组织overlay。

脚本保留全部spots，QC_review_required表示要审阅指标，不能理解为全部spots已通过质量判定。教材的6近邻/全片最低5%教学flags由独立图表脚本生成，明确为演示，没有运行SpotSweeper或自动修改基础对象。

## 来源与范围

[OSTA.data](https://bioconductor.org/packages/OSTA.data/)、[官方OSF来源](https://osf.io/5n4q3/)、[GEO GSM7782699](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM7782699)与[Janesick等2023](https://doi.org/10.1038/s41467-023-43458-x)。来源目录LICENSE.txt声明10x CC BY和归属要求；正文复用已选overlay时注明来源。完整来源包、图像目录和对象不随书镜像。

维护脚本为SCST原创教学适配，代码遵循仓库MIT边界。没有验证registration、HD、分割、成像FOV、negative probes、SpaceTrooper评分、domain/niche或通讯。数值QC与几何一致不证明病理标签或生物因果关系。
