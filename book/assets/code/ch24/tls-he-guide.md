# 从作者的三张图到一处有参考轮廓的 TLS

在 Windows PowerShell 里建立一个空目录，把 `tls_he_classify.py`、`tls_he_detect.py` 和 `tls-he-validation.json` 放在一起。下列命令从这个目录运行。先跑分类就可以检查 E、P、S 三条路径。第二节才需要原始切片和检测环境。每次复跑请给新的结果文件名或目录。

## 一、用 Cho 等的两个权重分期

安装 [uv](https://docs.astral.sh/uv/) 后，建立独立的 CPU 环境。用记录中的固定版本获取文件并比对 SHA-256。原仓库标注 [AGPL-3.0](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/LICENSE.txt)。仅加载核对过来源的模型。这里不重新分发权重或原图。

```powershell
uv venv --python 3.12.13 .classify
$cls = ".classify/Scripts/python.exe"
uv pip install --python $cls --torch-backend cpu ultralytics==8.3.176 torch==2.8.0 torchvision==0.23.0 numpy==2.2.6 opencv-python==4.12.0.88 Pillow==13.0.0
$record = Get-Content -Raw -Encoding utf8 tls-he-validation.json | ConvertFrom-Json
$base = 'https://raw.githubusercontent.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/8f376e89eb378e000fd410e691993392e81474c8'
foreach ($item in $record.author_files) {
    $path = "author/$($item.file)"
    New-Item -ItemType Directory -Force -Path (Split-Path $path) | Out-Null
    if (!(Test-Path -LiteralPath $path)) {
        Invoke-WebRequest -Uri "$base/$($item.file)" -OutFile $path
    }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash -ne $item.sha256) { throw $path }
}
$env:YOLO_CONFIG_DIR = Join-Path (Get-Location) 'config'
$env:YOLO_OFFLINE = 'true'
$env:YOLO_AUTOINSTALL = 'false'
$env:OMP_NUM_THREADS = '4'
$env:MKL_NUM_THREADS = '4'
$images = @('author/data/TLS1.jpeg','author/data/TLS2.jpeg','author/data/TLS3.jpeg')
& $cls tls_he_classify.py --weights-dir author/data --out gated.json @images
& $cls tls_he_classify.py --weights-dir author/data --audit-all --out audit.json @images
(Get-Content -Raw gated.json | ConvertFrom-Json).predictions | Format-Table image,step1_top,step2_top,step2_used,stage
```

在 `gated.json` 找到 S-TLS、P-TLS、E-TLS。最后一行的 `step2` 是空值。`audit.json` 额外记录早期图块的第二步，`step2_used` 仍为 `false`。第一次推断的类别次序是 Immature、Mature、Primary、Secondary。只有 Mature 获胜时才用第二次推断。遇到意外的最高类别或最高分并列，脚本输出 `review`。用其他图块时，保留唯一的文件名及其与切片和结构的对应表。对同一张图，文件哈希比文件名更可靠。

### 单独核对作者脚本

作者的两个 Python 入口按当前目录寻找相对路径 `./data`。将执行目录切换到 `author`，再分别指定输入图和输出目录。`Fig6.sh` 包含多种语言的示意语句，这里只执行两份 Python 文件。每次核对请用空的输出目录，避免旧的 `predict` 与新的 `predict2` 混用。

```powershell
$python = (Resolve-Path $cls).Path
Push-Location author
try {
    & $python code/yolo_step1.py data ../author-out/step1
    & $python code/yolo_step2.py data ../author-out/step2
} finally { Pop-Location }
Get-Content author-out/step1/predict/labels/TLS3.txt
Get-Content author-out/step2/predict/labels/TLS3.txt
```

核对 `author_labels` 中各图各类的顺序和两位小数。原脚本会对传入的每张图输出结果。它没有自动决定哪张图可以采用第二步。

## 二、从 TCGA 原片得到候选图块

检测依赖 TensorFlow 和另一组 NumPy、OpenCV 版本。请单独安装。首次运行 `--download` 会获取五个文件，包括一张 SVS、模型、参考注释压缩包和两份上游 Python 源码。脚本校验哈希后才导入。它只在临时副本中调整 TensorFlow 2.15 的 Tensor 导入位置。

```powershell
uv venv --python 3.11.15 .detect
$det = ".detect/Scripts/python.exe"
uv pip install --python $det tensorflow==2.15.1 numpy==1.26.4 openslide-python==1.4.7 openslide-bin==4.0.1.2 opencv-python-headless==4.10.0.84 pillow==13.0.0
& $det tls_he_detect.py --inputs detector --download --outdir window
& $cls tls_he_classify.py --weights-dir author/data --out paired.json window/candidate_001.png window/reference_crop.png
```

复跑时去掉 `--download` 并另设 `--outdir`。`window/summary.json` 中的 `level0_xywh` 依次是原图左上角 x、y 和框宽、高。`predicted.png` 和 `reference.png` 是同一网格上的两张二值掩膜。`probability.png` 存储下取整的 255 倍 TLS 分数。`target.png` 的中心 1024 × 1024 才与掩膜对齐。检查候选数为 1、`touches_edge` 为 false、两个掩膜交集 176805、并集 274641。两个裁图在 `paired.json` 均为 P-TLS。硬件、浮点运算或依赖变化可改变像素和分数，需记录差异后复核。

还可以把两份裁图分别交给作者程序，和三张 JPEG 一起完成十组核对。

```powershell
Push-Location author
try {
    foreach ($name in 'candidate_001','reference_crop') {
        foreach ($step in 1,2) {
            & $python "code/yolo_step$step.py" "../window/$name.png" "../author-roi/$name/step$step"
        }
    }
} finally { Pop-Location }
```

## 三、核对范围与出处

- [Cho 等，Science，图 6 和 Methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC13656019/)说明研究设计。[固定提交](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/tree/8f376e89eb378e000fd410e691993392e81474c8)提供三张已裁图和两步分类权重。核查记录中 `classification` 是默认流程，`comparison_only` 是额外跑过第二步的 TLS3，`paired_crops` 是同一处的两种裁图。
- [TCGA Research Network，GDC 公开肺鳞癌原片](https://portal.gdc.cancer.gov/files/f8127af7-a598-48bf-94f7-f7d395ba0b52)提供另一份独立来源的图像。按 [HookNet-TLS 配置](https://github.com/DIAGNijmegen/pathology-hooknet-tls/blob/573680a5b962b1acae88cdeb6f8b1c9597570539/hooknettls/configs/config.yml)和 [HookNet 模型代码](https://github.com/DIAGNijmegen/pathology-hooknet/tree/3f2a28a4e91c7d4e70502ee11a50fb10c798ef65)适配单个窗口。Mart van Rijthoven 发布的[权重](https://doi.org/10.5281/zenodo.10614942)和[参考标注](https://doi.org/10.5281/zenodo.10614928)按 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 使用。
- 该窗口按参考标注预选，只适合演示局部检测、坐标还原和两种裁图。原作者全切片检测另需组织掩膜、滑窗及去重。对照记录缺少独立成熟分期真值，不能估计临床准确率。从图像转到患者统计前要重新审核分期、去重、阴性切片和随访信息。
