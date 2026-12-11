# Visium HD 多图块核扩张比较

沿用 [10x Visium HD 3′ Tiny Mouse Brain，Space Ranger 4.0.1](https://www.10xgenomics.com/support/software/space-ranger/4.0/resources/visium-hd-example-data) 和第 17 章的核分割脚本。三块核心区的位置见 `visium-hd-tiles.json`。核心框互不重叠，所有参数共用原始 2 µm bin 的计数和 Space Ranger 的组织标记。

## 准备两套掩膜

把图块配置放在工作目录。配置内的 PNG 和 NPY 路径相对于该文件。对每个图块，从 `outs/spatial/tissue_hires_image.png` 裁出带缓冲框的图像，以两倍尺寸重采样后，再从这张图截取核心区。送进模型的共同像素值一致。

```python
import json
from pathlib import Path
from PIL import Image

config = Path("visium-hd-tiles.json")
spec = json.loads(config.read_text(encoding="utf-8"))
with Image.open("outs/spatial/tissue_hires_image.png") as source:
    for tile in spec["tiles"]:
        region = tile["context_xyxy"]
        image = source.crop(region)
        scale = spec["upsample"]
        context = image.resize((image.width * scale, image.height * scale), Image.Resampling.BICUBIC)
        offset = region[:2] * 2
        core = context.crop(tuple((v - start) * scale for v, start in zip(tile["core_xyxy"], offset)))
        for mode, result in (("core", core), ("context", context)):
            destination = config.parent / tile[f"{mode}_image"]
            destination.parent.mkdir(parents=True, exist_ok=True)
            result.save(destination)
```

用同一个 [StarDist 模型](https://github.com/stardist/stardist-models/releases/download/v0.1/python_2D_versatile_he.zip) 和相同环境分别运行这六个图像。保留原图坐标和两份掩膜。模型与运行环境见[单图块案例](visium-hd-chain-guide.md)。

```text
python visium_hd_nuclei.py IMAGE.png --model-dir models/2D_versatile_he --output MASK.npy
python visium_hd_tile_sensitivity.py --outs outs --tiles visium-hd-tiles.json --outdir hd-tiles
```

第二条命令在包含 SciPy、h5py、PyArrow 和 NumPy 的计数环境中运行。`visium_hd_bin_to_cell.py` 和多图块脚本应在同一目录。

## 读出四个距离的结果

`radius_summary.tsv` 按图块、掩膜处理方式、半径和区域保存分配 bin 数、已分配 UMI、未分配 UMI，以及 Space Ranger 同范围的核与细胞参照。`edge_transitions.tsv` 提供两种边缘比较。只在同一标签体系的先裁后扩与先扩后裁之间，直接统计从一个标签换到另一个标签。

每个图块保留逐 bin 表与稀疏整数矩阵。给不同半径比较时读取同一模式的列标签和特征表。比较已分配矩阵与未分配 UMI 时，沿用同一图块的组织内输入，不能把缓冲区或组织外的原始计数加进分母。半径是演示参数。审阅新数据时结合 H&E、组织密度和独立边界标注判断。
