# Visium HD 从 H&E 核掩膜到细胞计数

案例 ID 为 `scst-spatial-visium-hd-bin-to-cell-python`。固定输入为 [10x Visium HD 3′ Tiny Mouse Brain，Space Ranger 4.0.1](https://www.10xgenomics.com/support/software/space-ranger/4.0/resources/visium-hd-example-data)，归档 SHA-256 为 `38be766fc4fa077f083b74d9a6746ab6db985838dbbba3006b5a36c51a3c5a50`。开发数据的图像和测序数据都经过缩减，许可为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。

## 运行

1. 解压数据到 `outs/`，保留原目录结构。从 `outs/spatial/tissue_hires_image.png` 用 Pillow 裁出 `(1000,4550,1512,5062)`，再用双三次插值重采样至 `1027 × 1027`，保存为 `he-resized.png`。尺寸参数使用左右和上下像素边缘，右边和下边为排除边界。
2. 解压 [StarDist 官方模型](https://github.com/stardist/stardist-models/releases/download/v0.1/python_2D_versatile_he.zip) 至 `models/2D_versatile_he/`。运行分割脚本。实测环境为 Python 3.12.13、StarDist 0.9.2、TensorFlow 2.19.1、CSBDeep 0.8.2、NumPy 2.1.3、Pillow 13.0.0 和 Keras 3.16.0。
3. 在含 NumPy、SciPy、h5py 和 PyArrow 的 Python 环境运行矩阵脚本。指定新的输出目录，保留裁图范围。输出目录的 `summary.json` 保存两个计数参照及图块内的匹配数。

```text
python visium_hd_nuclei.py he-resized.png --model-dir models/2D_versatile_he --output labels.npy
python visium_hd_bin_to_cell.py --outs outs --labels labels.npy --crop 1000 4550 1512 5062 --expand-um 2 --outdir hd-crop
```

维护脚本位于 `examples/spatial/`。随教材下载时，将 `visium_hd_nuclei.py` 和 `visium_hd_bin_to_cell.py` 放在当前目录。一份环境也可运行两步，需同时满足两类依赖的版本要求。开发数据和模型通过来源入口单独取得。

## 核对与读取

- 先复核 `bins.tsv` 的 barcode、fullres 像素、掩膜行列、组织标记与两种归属。预测标签 0 表示未分配。
- 用 `scipy.sparse.load_npz` 读取 `predicted_cell.npz`。行顺序见 `features.tsv`，列顺序见 `predicted_cells.tsv`。本次为 32,285 × 385，1,337 个 UMI。仅核矩阵的相同形状中有 513 个 UMI。官方同范围矩阵的列顺序见 `space_ranger_crop_cells.tsv`，共有 1,634 个 UMI。
- 用官方全片映射汇总 raw 2 µm 箱后，对齐官方过滤细胞列和特征。10,823 个 UMI 逐元素一致。filtered 2 µm 作为输入的对照为 10,800 个 UMI，涉及 23 个少计元素。
- `cell_overlap.tsv` 用共享的组织内 bin 描述成对覆盖，可有一对多关系。IoU 为交集 bin 数除以并集 bin 数。分母来自同一个图块并由组织范围限定。

官方部分验证文件和计数身份。自建分割部分保留核掩膜、距离规则和计数守恒，适用范围为该图块。本地复核使用原图裁块，部署此案例时要重新核对实测尺度和组织边界。

格式和模型来源见 [Space Ranger 4.0 空间文件](https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/spatial-outputs)、[分割与映射](https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/segmented-outputs)和 [10x Python 教程](https://www.10xgenomics.com/analysis-guides/segmentation-visium-hd)。
