# Python 空间平台示例

先在同一张切片或同一次导出内核对细胞 ID、计数和几何信息。三种平台的文件结构不同，请使用与平台对应的脚本。

| 平台与任务 | 必要输入 | 输出与核查范围 |
|:---|:---|:---|
| [Xenium 细胞质控](xenium_qc.py) | 一个 XOA 的 `cells.csv.gz` 或 `cells.csv`，包含细胞 ID、计数、质心与面积 | JSON 汇总 RNA 转录本、负控制、零计数细胞、面积与坐标范围。控制比例的分母为导出表里的总计数。 |
| [CosMx 细胞与 FOV 质控](cosmx_qc.py) | 同一张切片的 RNA `exprMat` 和 `metadata` 平面文件，保留 FOV、细胞 ID 与全局像素质心 | 细胞和 FOV 两张 CSV。视野内 ID 成对匹配，单独统计仅出现在其中一张表的细胞。 |
| [Visium HD 细胞分割结果核查](visium_hd_segmentation.py) | 同一次 Space Ranger 运行的 `segmented_outputs/`，包含 `cell_segmentations.geojson` 和 `filtered_feature_cell_matrix.h5` | JSON 报告含边界的过滤矩阵细胞数、只出现在边界文件里的细胞数及几何类型。 |
| [Visium HD H&E 核分割](visium_hd_nuclei.py) | 一张无网格标记的 RGB H&E 小图块和解压后的 StarDist `2D_versatile_he` 模型 | 像素级 `.npy` 整数标签掩膜。0 为背景，正整数区分预测的核实例。 |
| [H&E 三级淋巴结构](../studies/tls-he-guide.md) | 单视窗检测用指定 TCGA 原片。分期用单结构图块和两套权重 | 自动与参考轮廓、原图裁剪、两步分数及 E/P/S 或待复核。只核对一个标注引导视窗和固定图块。 |

通过 `$scst` 查询 `Xenium QC`、`CosMx 空间质控` 或 `Visium HD segmentation`，语言选择 Python。也可用 [登记的 ID](cases.json)查单个案例。

## 用法

```powershell
python examples/spatial/xenium_qc.py --cells cells.csv.gz --output xenium-qc.json
python examples/spatial/cosmx_qc.py --counts exprMat_file.csv.gz --metadata metadata_file.csv.gz --outdir cosmx-qc
python examples/spatial/visium_hd_segmentation.py segmented_outputs --output visium-hd-qc.json
python examples/spatial/visium_hd_nuclei.py he-crop.png --model-dir models/2D_versatile_he --output nuclei.npy
```

Xenium 与 CosMx 使用 Python 标准库。Visium HD 输出核查使用 `h5py`。参数说明可用 `--help` 查看。

遇到旧版 CosMx 文件缺少 `assay_type` 时，先用实验记录确认导出的是 RNA，再追加 `--assume-rna`。面板中有额外的非 RNA 靶标列时，核对列名后用 `--exclude-feature` 明确排除。对照命名与格式差异见 [NanoString 平面导出比较](https://nanostring-biostats.github.io/CosMx-Analysis-Scratch-Space/posts/flat-file-exports/flat-files-compare.html)。

Visium HD 输出核查读取已有的矩阵和边界。核分割脚本使用 StarDist 0.9.2 和 TensorFlow 2.19.1，只输出图块像素坐标下的预测核。固定图块在约 1.003 µm/像素没有核预测，插值到约 0.500 µm/像素后得到 385 个核预测。插值不会恢复显微图像细节。核对新图块时记录像素尺寸、检查叠加效果，再判断掩膜能否用于后续配准和 bin 归属。[StarDist 官方模型归档](https://github.com/stardist/stardist-models/releases/download/v0.1/python_2D_versatile_he.zip) · [10x 的 StarDist Python 教程](https://www.10xgenomics.com/analysis-guides/segmentation-visium-hd)

需要原生 Space Ranger 流程时，4.0 的 `segment` 以 H&E 图像生成核掩膜，带图像的 `count` 可生成细胞分割结果及表达矩阵。[Space Ranger segment](https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/running-pipelines/space-ranger-segment) · [Visium HD count](https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/running-pipelines/count-visium-hd)

## 数据与验证

固定输入的来源、文件哈希、运行环境、核查结果和限制见[实测记录](validation-record.json)。公开仓库提供脚本和小型记录。原始导出、图像、模型缓存和运行产物由维护者保存在本地。

[Visium HD 从 H&E 核掩膜到细胞计数](visium-hd-chain-guide.md)在同一 10x 图块上贯通坐标、bin 归属和稀疏矩阵，并用全片官方映射验证计数聚合。

[Visium HD 多图块核扩张比较](visium-hd-tiles-guide.md)复用同一份切片，在三个独立裁框内比较 0、2、4、8 µm，分别核对图像上下文、扩张边缘和逐基因计数守恒。

[Visium HD 整张供图拼接](visium-hd-whole-guide.md)沿用同一开发归档，拼接重叠核标签，在唯一核心归属下汇总 2 µm bin，再用 Space Ranger 核对接缝和逐基因计数。可用「Visium HD 整片拼接和跨块细胞去重」检索。
