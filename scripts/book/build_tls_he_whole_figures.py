"""Draw only the fixed whole-slide outputs. Classifier env + matplotlib and OpenSlide."""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch, Rectangle
import numpy as np
import openslide
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "book/assets/figures/ch24"
RECORD = ROOT / "examples/studies/tls-he-whole-validation.json"
INK, TEAL, GOLD = "#18354b", "#006b64", "#ffdc49"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def raster(path):
    return cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_UNCHANGED)


def overview(folder, report, tissue, coverage):
    w, h = report["scan"]["level0_wh"]
    extent = (0, w, h, 0)
    fig, axes = plt.subplots(1, 2, figsize=(14.8, 4.85))
    fig.subplots_adjust(left=.055, right=.985, top=.865, bottom=.23, wspace=.15)
    a, b = axes
    a.imshow(Image.open(folder / "scan/thumbnail.png"), extent=extent)
    a.contour(tissue[::4, ::4], levels=[.5], colors=[TEAL], linewidths=.85, extent=extent, origin="upper")
    a.set_title("A    原片与组织掩膜", loc="left")
    a.set_ylabel("原图 y（像素）")
    colors = ["#eef2f4", "#afd9dd", "#389295", "#104966"]
    palette = ListedColormap(colors)
    values = np.where(tissue[::6, ::6], coverage[::6, ::6], 0)
    b.imshow(np.minimum(values, 3), extent=extent, cmap=palette, vmin=0, vmax=3, interpolation="nearest")
    b.set_title("B    每个组织像素被几个窗口覆盖？", loc="left")
    b.legend(handles=[Patch(color=c, label=l) for c, l in zip(colors, ["掩膜外", "1 次", "2 次", "4 次"])],
             ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.21), fontsize=11)
    candidate, = report["detection"]["candidates"]
    x, y, width, height = candidate["level0_xywh"]
    for ax in axes:
        ax.add_patch(Rectangle((x, y), width, height, fill=False, edgecolor="#cf4b1b", lw=2))
        ax.annotate("TLS_001", xy=(x+width/2, y), xytext=(x-4700, 3450), color=INK,
                    bbox=dict(fc="white", ec="none", alpha=.94, pad=2), fontsize=11,
                    arrowprops=dict(arrowstyle="->", color=INK, lw=1.3))
        ax.set(xlim=(0, w), ylim=(h, 0), xticks=range(0, 32001, 8000), yticks=range(0, 15001, 5000))
        ax.tick_params(labelsize=9)
        ax.set_xlabel("原图 x（像素）")
    a.text(0, -.31, f"绿色线内共 {report['detection']['tissue_mm2']:.3f} mm²，橙框标出合并后的候选。",
           transform=a.transAxes, color=TEAL, fontsize=11)
    return fig


def details(folder, slide_path, report, scan, tissue):
    origin = np.array([4900, 5760])
    side = 960
    left, top = origin
    region = np.s_[top:top+side, left:left+side]
    with openslide.OpenSlide(slide_path) as slide:
        image = slide.read_region(tuple(2*origin), 0, (2*side, 2*side)).convert("RGB")
    extent = (2*left, 2*(left+side), 2*(top+side), 2*top)
    predicted = raster(folder / "merged/labels.png")[region] > 0
    ref = raster(folder / "report/reference_001.png")[region] > 0
    fig, axes = plt.subplots(2, 3, figsize=(13.6, 10.4))
    fig.subplots_adjust(left=.065, right=.985, top=.94, bottom=.085, wspace=.16, hspace=.36)

    def border(ax, mask, color):
        ax.contour(mask, [.5], extent=extent, origin="upper", colors=[INK], linewidths=3.5)
        ax.contour(mask, [.5], extent=extent, origin="upper", colors=[color], linewidths=2)

    for ax in list(axes.flat)[:-1]:
        ax.imshow(image, extent=extent)
        ax.set(xticks=[10000, 10800, 11600], yticks=[11600, 12400, 13200])
        ax.tick_params(labelsize=9)
    for ax in axes[:, 0]:
        ax.set_ylabel("原图 y（像素）")
    for ax in axes[1, :2]:
        ax.set_xlabel("原图 x（像素）")
    for letter, ax, hit in zip("ABC", axes[0], report["detection"]["local_detections"], strict=True):
        tile = scan["windows"][hit["window"]-1]
        path = folder / "scan" / tile["file"]
        if sha(path) != tile["sha256"]:
            raise ValueError(path)
        x, y = tile["x"], tile["y"]
        scores = np.load(path, allow_pickle=False)
        mask = tissue[y:y+1024, x:x+1024]
        tls = (scores.argmax(-1) == 1).astype(np.uint8) & mask
        heat = (255*scores[:, :, 1]).astype(np.uint8)
        contours, _ = cv2.findContours(tls, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            local = cv2.fillPoly(np.zeros_like(tls), [contour], 1) & mask
            if np.count_nonzero(local & (heat >= 210)) == hit["high_pixels"]:
                break
        else:
            raise ValueError("Local contour differs from the measured window")
        shift = np.float32([[1, 0, x-left], [0, 1, y-top]])
        inside = cv2.warpAffine(np.ones_like(mask), shift, (side, side))
        ax.imshow(np.full((side, side, 3), .93), alpha=.93*(1-inside), extent=extent)
        ax.contour(inside, [.5], extent=extent, origin="upper", colors=[INK], linestyles="--", linewidths=1)
        border(ax, cv2.warpAffine(local, shift, (side, side)), GOLD)
        ax.set_title(f"{letter}    窗口 {hit['window']}   ·   {hit['high_pixels']:,} 个高分像素", loc="left", fontsize=13)
    a, b, c = axes[1]
    border(a, predicted, GOLD)
    a.set_title("D    合并后只计 1 处", loc="left")
    border(b, predicted, GOLD)
    border(b, ref, "#50fff0")
    b.set_title("E    自动轮廓与人工标注", loc="left")
    row, = report["classification"]["predictions"]
    c.imshow(Image.open(folder / "merged" / row["image"]))
    c.set_title(f"F    原图裁剪   ·   {row['stage']}", loc="left")
    c.set_xticks([])
    c.set_yticks([])
    c.set_xlabel(f"Mature {row['step1']['Mature']:.4f}    →    Primary {row['step2']['Primary']:.4f}", labelpad=10)
    fig.text(.066, .017, "灰色为当前窗口以外。黄色为模型轮廓，青色为公开人工标注。A 至 E 使用相同的原图坐标。F 只保留候选内部。", fontsize=12)
    return fig


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, default=ROOT / "outputs/maintenance/tls_whole_20261212")
    parser.add_argument("--inputs", type=Path, default=ROOT / "outputs/maintenance/tls_he_20261212/detector")
    args = parser.parse_args()
    data = json.loads(RECORD.read_bytes())
    for name, digest in data["results_sha256"].items():
        if sha(args.run / name) != digest:
            raise ValueError(name)
    slide = args.inputs / (data["scan"]["slide"] + ".svs")
    if sha(slide) != data["detector_inputs"][slide.name]["sha256"]:
        raise ValueError(slide)
    if sha(args.run / "scan/scan.json") != data["detection"]["scan_sha256"]:
        raise ValueError("Different window cache")
    scan = json.loads((args.run / "scan/scan.json").read_bytes())
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    font = next(f for f in ("Microsoft YaHei", "Noto Sans CJK SC", "PingFang SC") if f in fonts)
    plt.rcParams.update({"font.family": font, "text.color": INK, "axes.titlecolor": INK,
                         "axes.titlesize": 14, "axes.titlepad": 11, "axes.labelcolor": INK,
                         "axes.edgecolor": "#96aeb8", "xtick.color": INK, "ytick.color": INK})
    tissue = raster(args.run / "scan/tissue.png") // 255
    coverage = raster(args.run / "merged/coverage.png")
    if set(np.unique(coverage[tissue > 0])) != {1, 2, 4}:
        raise ValueError("Recheck coverage legend")
    figures = {"coverage": overview(args.run, data, tissue, coverage),
               "comparison": details(args.run, slide, data, scan, tissue)}
    provenance = dict(record_sha256=sha(RECORD), script_sha256=sha(Path(__file__)), font=font,
                      matplotlib=matplotlib.__version__, opencv=cv2.__version__, real_data=True,
                      study=data["study"], slide=data["detector_inputs"][slide.name]["url"],
                      source="TCGA Research Network. Tissue mask, window overlays, mapped crop and scores by SCST.",
                      annotation="Mart van Rijthoven, doi:10.5281/zenodo.10614928 and 10614942, CC BY-NC 4.0. Rasterized and overlaid.",
                      license="https://creativecommons.org/licenses/by-nc/4.0/", sha256={})
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fig in figures.items():
        path = OUT / f"tls-he-whole-{name}.png"
        fig.savefig(path, dpi=170)
        plt.close(fig)
        provenance["sha256"][path.name] = sha(path)
    (OUT / "tls-he-whole.provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
