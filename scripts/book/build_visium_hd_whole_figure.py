"""Plot whole-frame coverage, a common seam window and the assignment audit."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import PercentFormatter
import numpy as np
from PIL import Image
import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "outputs/maintenance/visium_hd_whole"
DATA = "https://www.10xgenomics.com/support/software/space-ranger/4.0/resources/visium-hd-example-data"
MAPPING = "https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/segmented-outputs"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def grid(ax, seams_x, seams_y, *, overview=False):
    style = {"color": "#426777" if overview else "#ad5821", "lw": 0.65 if overview else 1.2,
             "alpha": 0.7 if overview else 0.95, "ls": "--", "zorder": 4}
    for coord in seams_x:
        ax.axvline(coord, **style)
    for coord in seams_y:
        ax.axhline(coord, **style)


def assigned_view(ax, image, box, select, x, y, identifiers, title, seams_x, seams_y):
    left, top, right, bottom = box
    ax.imshow(image.crop(box), extent=(left - 0.5, right - 0.5, bottom - 0.5, top - 0.5), alpha=0.62)
    ax.scatter(x[select], y[select], s=2, color="#55565a", alpha=0.42, linewidths=0, rasterized=True)
    valid = select & (identifiers > 0)
    colors = plt.get_cmap("tab20")((identifiers[valid] * 7 % 20) / 19)
    ax.scatter(x[valid], y[valid], s=9, color=colors, linewidths=0.18, edgecolors="#16151b",
               alpha=0.94, rasterized=True)
    grid(ax, seams_x, seams_y)
    ax.set(xlim=(left - 0.5, right - 0.5), ylim=(bottom - 0.5, top - 0.5),
           title=title, xlabel="fullres x（像素）", ylabel="fullres y（像素）")


def rates(ax, regions):
    colors = ("#007b76", "#464d96", "#a55329")
    labels = ("拼接后归属率", "Space Ranger 归属率", "归属集合 Jaccard")
    positions = np.arange(2)
    rows = [regions[key] for key in ("seam", "interior")]
    fields = ("stitched_assigned_bins", "space_ranger_assigned_bins")
    for j, (label, color) in enumerate(zip(labels, colors, strict=True)):
        values = [row[fields[j]] / row["bins"] if j < 2 else row["cell_overlap"]["jaccard"] for row in rows]
        bars = ax.bar(positions + (j - 1) * 0.25, values, width=0.22, color=color, label=label)
        ax.bar_label(bars, labels=[f"{value:.1%}" for value in values], fontsize=8, padding=3)
    ax.set(xticks=positions,
           xticklabels=[f"{name}\nn = {row['bins']:,}" for name, row in zip(("接缝带", "内部"), rows, strict=True)],
           title="B  同一批组织内 2 µm bin 的核查", ylim=(0, ax.get_ylim()[1] * 1.20))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(frameon=False, loc="upper center", ncols=2, fontsize=8)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)


def run(args):
    summary = json.loads(args.audit.read_text("utf-8"))
    manifest = json.loads(args.tiles.read_text("utf-8"))
    with Image.open(args.image) as source:
        image = source.convert("RGB")
    cores = [tile["core_xyxy"] for tile in manifest["tiles"]]
    seams_x = [v - 0.5 for v in sorted({core[0] for core in cores}) if v != 0]
    seams_y = [v - 0.5 for v in sorted({core[1] for core in cores}) if v != 0]
    columns = ["x_fullres", "y_fullres", "cell_id", "sr_cell_id"]
    bins = pq.read_table(args.bins, columns=columns)
    x, y, local = (bins[key].to_numpy() for key in columns[:3])
    sr = np.array([int(s.split("_")[1].split("-")[0]) if s else 0 for s in bins["sr_cell_id"].to_pylist()])
    width, height = image.size
    inside = (x >= -0.5) & (x < width - 0.5) & (y >= -0.5) & (y < height - 0.5)
    if int(inside.sum()) != sum(summary["regions"][key]["bins"] for key in ("seam", "interior")):
        raise ValueError("Figure and audit in-image denominators differ.")
    x, y, local, sr = (array[inside] for array in (x, y, local, sr))

    size = 160
    # Select by the density of tissue bin centers alone, before looking at cell IDs.
    windows = [(int(cx) - size // 2, int(cy) - size // 2) for cx in seams_x for cy in seams_y
               if x.min() <= cx <= x.max() and y.min() <= cy <= y.max()]
    if not windows:
        raise ValueError("No internal seam crossing lies in the tissue bounding box.")

    def within(left, top):
        return (x >= left - 0.5) & (x < left + size - 0.5) & (y >= top - 0.5) & (y < top + size - 0.5)

    left, top = max(windows, key=lambda point: within(*point).sum())
    box = (left, top, left + size, top + size)
    focus = within(left, top)
    fonts = {font.name for font in font_manager.fontManager.ttflist}
    font = next(font for font in ("Microsoft YaHei", "SimHei", "Noto Sans CJK SC") if font in fonts)
    plt.rcParams.update({"font.family": font, "font.size": 10, "axes.unicode_minus": False})
    fig, ((overview, bars), (stitched, official)) = plt.subplots(2, 2, figsize=(11, 9.4))
    fig.subplots_adjust(left=0.08, right=0.97, bottom=0.14, top=0.95, wspace=0.28, hspace=0.31)
    small = image.resize((width // 5, height // 5), Image.Resampling.LANCZOS)
    extent = (-0.5, width - 0.5, height - 0.5, -0.5)
    overview.imshow(small, extent=extent)
    overview.scatter(x[::30], y[::30], s=0.25, alpha=0.37, color="#692e61", linewidths=0)
    grid(overview, seams_x, seams_y, overview=True)
    overview.add_patch(Rectangle((left - 0.5, top - 0.5), size, size, fill=False,
                                 edgecolor="#b25a1e", lw=2, zorder=5))
    overview.set(title="A  开发样本供图的完整范围", xlabel="fullres x（像素）", ylabel="fullres y（像素）",
                 xlim=extent[:2], ylim=extent[2:])
    assigned_view(stitched, image, box, focus, x, y, local, "C  拼接后 2 µm bin 归属", seams_x, seams_y)
    assigned_view(official, image, box, focus, x, y, sr, "D  Space Ranger 同范围归属", seams_x, seams_y)
    rates(bars, summary["regions"])
    fig.legend(handles=[Line2D([], [], ls="--", color="#ad5821", label="算法内部接缝"),
                        Line2D([], [], marker="o", ls="", ms=4, color="#55565a", label="未归属 bin"),
                        Line2D([], [], marker="o", ls="", ms=5, color="#007b76", label="彩点按各自细胞 ID 着色")],
               loc="lower center", bbox_to_anchor=(0.51, 0.065), frameon=False, ncols=3, fontsize=9)
    fig.text(0.08, 0.055, "C、D 的颜色分别按各自标签编码。B 的 Jaccard 分母是两种方法已归属 bin 的并集。", fontsize=8)
    fig.text(0.08, 0.030, "H&E：10x Genomics，Visium HD 3′ Tiny Mouse Brain，Space Ranger 4.0.1，CC BY 4.0。图像已缩放、裁剪并加标注。", fontsize=8)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=176)
    plt.close(fig)
    files = (args.image, args.tiles, args.bins, args.audit)
    record = {
        "asset": args.output.resolve().relative_to(ROOT).as_posix(),
        "figure_source_label": "local-run output",
        "sha256": digest(args.output),
        "generator": Path(__file__).relative_to(ROOT).as_posix(),
        "code_sha256": digest(Path(__file__)),
        "source_urls": [DATA, MAPPING, LICENSE],
        "microscopy_credit": "10x Genomics, Visium HD 3′ Tiny Mouse Brain, Space Ranger 4.0.1, CC BY 4.0; scaled, cropped and annotated.",
        "third_party_microscopy_pixels": True,
        "command": ["python", Path(__file__).relative_to(ROOT).as_posix(), *sys.argv[1:]],
        "environment": {"python": sys.version.split()[0], "matplotlib": matplotlib.__version__, "font": font},
        "inputs": [{"path": file.resolve().relative_to(ROOT).as_posix(), "sha256": digest(file)} for file in files],
        "zoom_xyxy_hires": box,
        "zoom_bins": int(focus.sum()),
        "figure_scope": "Same in-tissue 2 µm bin universe. Full delivered H&E canvas, reduced developer sample. Zoom maximizes tissue bin count among internal grid crossings.",
    }
    args.output.with_suffix(".provenance.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                                                           encoding="utf-8")
    print(json.dumps({"asset": record["asset"], "zoom_bins": record["zoom_bins"], "zoom_xyxy_hires": box}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, default=ROOT / "outputs/maintenance/scst_spatial_python_20261211/visium_hd/tissue_hires_image.png")
    parser.add_argument("--tiles", type=Path, default=WORK / "segmentation/tiles.json")
    parser.add_argument("--bins", type=Path, default=WORK / "audit/bins.parquet")
    parser.add_argument("--audit", type=Path, default=WORK / "audit/summary.json")
    parser.add_argument("--output", type=Path, default=ROOT / "book/assets/figures/ch17/visium-hd-whole.png")
    run(parser.parse_args())
