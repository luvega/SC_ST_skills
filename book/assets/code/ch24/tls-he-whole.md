# 在同一张 TCGA 肺鳞癌整片上找 TLS、分期并汇总

这个例子只接受 `TCGA-56-8628-01Z-00-DX1.svs` 的固定版本。先在全图确定哪些地方需要扫描，冻结候选和两步分数，最后才打开参考 XML。把 `tls_he_detect.py`、`tls_he_scan.py`、`tls_he_whole.py`、`tls_he_classify.py` 和 `tls-he-whole-validation.json` 放在同一目录。用 Windows PowerShell 在这个目录运行。结果写入新目录，复跑前请换路径。

## 准备两个环境和固定输入

已经照 `tls-he-guide.md` 准备过 `.detect`、`.classify`、`detector` 和 `author/data` 的读者，可以跳过安装和下载。下列命令只下载本例需要的输入。模型来自固定版本，载入前核对 SHA-256。原始图像、权重、标注和预测数组只留在本地。仅 `scan` 中 115 份三通道浮点数组合计就约 1.35 GiB，另外预留环境、输入文件和处理空间。

```powershell
$det = '.detect/Scripts/python.exe'
$cls = '.classify/Scripts/python.exe'
uv venv --python 3.11.15 .detect
uv pip install --python $det tensorflow==2.15.1 numpy==1.26.4 openslide-python==1.4.7 openslide-bin==4.0.1.2 opencv-python-headless==4.10.0.84 pillow==13.0.0
uv venv --python 3.12.13 .classify
uv pip install --python $cls --torch-backend cpu ultralytics==8.3.176 torch==2.8.0 torchvision==0.23.0 numpy==2.2.6 opencv-python==4.12.0.88 Pillow==13.0.0
& $det -c "from pathlib import Path; from tls_he_detect import check_inputs; check_inputs(Path('detector'), True)"
if ($LASTEXITCODE) { throw '请检查检测输入的下载和校验值' }
$rec = Get-Content -Raw -Encoding utf8 tls-he-whole-validation.json | ConvertFrom-Json
$base = 'https://raw.githubusercontent.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/8f376e89eb378e000fd410e691993392e81474c8'
New-Item -ItemType Directory -Force author/data | Out-Null
foreach ($item in $rec.classification.weights_sha256.PSObject.Properties) {
    $path = "author/data/$($item.Name)"
    if (!(Test-Path -LiteralPath $path)) { Invoke-WebRequest "$base/data/$($item.Name)" -OutFile $path }
    if ((Get-FileHash -LiteralPath $path).Hash -ne $item.Value) { throw $path }
}
```

`check_inputs` 只负责按文件名下载和核对五个输入。扫描阶段不需要 XML 的内容。要物理隔离标注，可以把除 `data.zip` 外的四份文件放入独立目录，扫描和合并时让 `--inputs` 指向该目录。报告阶段再指向含 `data.zip` 的目录。

## 先检测再分期，最后核对人工轮廓

```powershell
$det = '.detect/Scripts/python.exe'
$cls = '.classify/Scripts/python.exe'
$env:YOLO_CONFIG_DIR = Join-Path (Get-Location) 'config'
$env:YOLO_OFFLINE = 'true'
$env:YOLO_AUTOINSTALL = 'false'
$env:OMP_NUM_THREADS = '5'
$env:MKL_NUM_THREADS = '5'
$env:TF_NUM_INTRAOP_THREADS = '6'
$env:TF_NUM_INTEROP_THREADS = '1'
$env:CUDA_VISIBLE_DEVICES = '-1'
& $det tls_he_scan.py --inputs detector --outdir scan
if ($LASTEXITCODE) { throw '扫描中断，检查输入和磁盘' }
& $det tls_he_whole.py merge --inputs detector --scan scan --outdir merged
if ($LASTEXITCODE) { throw '请检查 scan.json、各窗口及掩膜' }
$images = @(Get-ChildItem merged -Filter TLS_*.png | Sort-Object Name | ForEach-Object { $_.FullName })
$extra = @()
if ($images.Count -gt 0) {
    & $cls tls_he_classify.py --weights-dir author/data --out stages.json @images
    if ($LASTEXITCODE) { throw '请检查裁图与权重' }
    $extra = @('--stages', 'stages.json')
}
& $det tls_he_whole.py report --inputs detector --scan scan --merged merged @extra --outdir report
if ($LASTEXITCODE) { throw '请检查候选、两步分数与 XML' }
Import-Csv report/structures.csv | Format-List
Import-Csv report/slide.csv | Format-List
```

按顺序检查四组文件。

1. `scan/scan.json` 写出 115 个窗口的网格起点和校验值。扫描完毕才生成这个文件。打开 `thumbnail.png` 与 `tissue.png` 时先对齐尺度，前者来自第 2 层，后者在每像素 0.504 µm 的检测网格上。
2. `merged/detections.json` 中 `coverage_histogram` 的索引是覆盖次数。第一个值为 0 表示掩膜内没有漏扫。`local_detections` 是局部通过阈值的轮廓，只用于追踪重复。`candidates` 才是全局列表。`labels.png` 为 16 位编号图，值 1 代表 TLS_001。用数组读取，普通看图软件可能把它显示成黑色。
3. `stages.json` 的文件名与 SHA-256 应逐一对应全局裁图。默认只给第一步 Mature 的候选用第二步。这里需要常规报告，别把 `--audit-all` 产生的额外分数当作正式分期。没有候选就跳过分类，仍要保留切片并检查漏检。
4. `report/audit.json` 对所有原始人工轮廓做一对一匹配。`structures.csv` 的 x、y、w、h 是第 0 层像素。`slide.csv` 中 `per_mm2` 为全部候选数除以估计组织面积。`review` 是模型未决数。`review_status` 独立记录人工是否复核。已定分期数为 0 时，成熟比例留空。分母为 1 时，比例只描述这个候选。

## 对照作者发布的切片汇总

从[固定版本的作者数据](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/blob/8f376e89eb378e000fd410e691993392e81474c8/data/TLS_classification_TCGA.rds)获取 RDS。用 SHA-256 `1d0ff638466b0fa235e94e408256b7c8eb3c3f5e6e93e19e58fafe686a46cfcb` 核对，再在 R 中运行。

```r
x <- readRDS("TLS_classification_TCGA.rds")
y <- x[x$Slide_ID == "TCGA-56-8628-01Z-00-DX1", ]
stopifnot(nrow(y) == 1, y$Cancer_type == "LUSC")
print(y)
```

本片为第 175 行。按 Immature、Primary、Secondary 的顺序与 `slide.csv` 里的 E、P、S 比较，均为 0、1、0。表中没有逐结构人工分期。要对照分类器本身，在 `tls-he-guide.md` 的作者脚本核查命令中改用 `../merged/TLS_001.png`，两份新输出目录要分开。原脚本给 Mature 0.98、Primary 0.96。完整精度见本例实测记录。

## 数据与方法

- 原片来自 [TCGA Research Network / GDC](https://portal.gdc.cancer.gov/files/f8127af7-a598-48bf-94f7-f7d395ba0b52)。Mart van Rijthoven 的 [HookNet-TLS 权重](https://doi.org/10.5281/zenodo.10614942)及[公开人工轮廓](https://doi.org/10.5281/zenodo.10614928)按 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 使用。图中对轮廓做了缩放、栅格化和叠加。
- [检测论文](https://doi.org/10.1038/s43856-023-00421-7)及[检测测试表](https://github.com/DIAGNijmegen/pathology-hooknet-tls/blob/573680a5b962b1acae88cdeb6f8b1c9597570539/paper/datasources.zip)用于对照检测。`Figures/F1_perslide_TCGAtest.csv` 中同片 IT1 行的 TP、FP、FN 为 1、0、0。SCST 单独定义了组织筛选、1024 输出与 768 步长、全图平均及 IoU ≥ 0.50 的匹配规则。
- [Cho 等的 Science 论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC13656019/)及[作者仓库](https://github.com/Coolgenome/Pan-Cancer_Spatial_Atlas_TLS/tree/8f376e89eb378e000fd410e691993392e81474c8)提供两步分期与同片汇总。作者仓库标注 AGPL-3.0。换片必须重新检查像素尺度、组织范围、阈值、独立人工标注与模型训练集关系。
