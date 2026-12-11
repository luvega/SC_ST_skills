# Visium HD 整张供图拼接与细胞计数

使用 [10x Visium HD 3′ Tiny Mouse Brain，Space Ranger 4.0.1](https://www.10xgenomics.com/support/software/space-ranger/4.0/resources/visium-hd-example-data) 的公开开发归档。演示范围是归档提供的 6,000 × 5,394 像素 H&E。10x 仅保留原组织的一角，且下采样了 FASTQ。复制脚本到同一个目录，解压归档为 `outs`。本例使用 `outs/binned_outputs/square_002um/spatial/tissue_hires_image.png`，不使用 CytAssist 预览图。

## 运行三步

第一步需要 Python 3.12、StarDist 0.9.2、TensorFlow 2.19.1、CSBDeep、Pillow 和 NumPy。把 [StarDist 官方 H&E 模型归档](https://github.com/stardist/stardist-models/releases/download/v0.1/python_2D_versatile_he.zip) 解压为 `models/2D_versatile_he`，确认目录内有 `config.json`、`thresholds.json` 和 `weights_best.h5`。第二、三步使用含 NumPy、SciPy、h5py 和 PyArrow 的独立计算环境，并同目录放置 [visium_hd_bin_to_cell.py](visium_hd_bin_to_cell.py)。各步使用新的输出目录。

```text
python visium_hd_segment_tiles.py outs/binned_outputs/square_002um/spatial/tissue_hires_image.png --model-dir models/2D_versatile_he --outdir hd-segment --core 512 --halo 32 --upsample 2
python visium_hd_stitch.py --outs outs --tiles hd-segment/tiles.json --outdir hd-stitch --expand-um 2 --min-overlap-pixels 16 --min-overlap-iou 0.5
python visium_hd_audit.py --outs outs --assignments hd-stitch/assignments.parquet --outdir hd-audit --seam-um 8
```

第一步记录图幅、核心和缓冲框、模型、掩膜及 SHA-256。近空白图块的归一化以一个 8 位灰阶作为分位差下限。第二步用互斥核心框写出全图整数掩膜。核标签匹配只用重叠像素，要求每对邻块的有效匹配唯一，且并入同一个全图标签的局部核来自不同图块。第三步读取 raw 2 µm 值和同次 Space Ranger 映射，分别汇总预测和官方同范围的整数计数。把图块和矩阵输出放在容量充足的本地目录，完整核掩膜单文件约 518 MB。

## 检查结果

- `hd-stitch/components.tsv` 记录局部核到全图标签的映射，`matches.tsv` 记录重叠判定。检查同一个全图标签最多从每个图块取一个局部核。
- `hd-stitch/assignments.parquet` 是每个组织内 barcode 的唯一归属记录。0 表示未归属。图像外 bin 保留在输入及计数审计里，接缝和图内部分母排除这些 bin。
- `hd-audit/summary.json` 记录接缝带和内部的共同分母、预测与 `in_cell` 的归属重叠、逐基因守恒与官方矩阵重建。用矩阵的 feature ID 和细胞列清单共同读取稀疏矩阵。将未分配向量加回各细胞列，能检查每个基因的输入去了哪里。

固定输入的 2 µm 扩张和匹配阈值用于演示。换样本时核对实际图像尺度、配准、核形态和接缝。Space Ranger 提供同次导出的对照，真实细胞边界需独立标注。图块级敏感性实验见[多图块扩张比较](visium-hd-tiles-guide.md)。
