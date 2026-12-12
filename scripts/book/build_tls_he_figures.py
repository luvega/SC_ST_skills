"""Plot the measured TCGA window and Cho et al. checkpoint scores, without rerunning inference."""

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "examples/studies/tls-he-validation.json"
OUT = ROOT / "book/assets/figures/ch24"
INK = "#152f43"
BLUE = "#15579a"
TEAL = "#006b60"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def detection(folder, result):
    def array(name):
        path = folder / (name + ".png")
        if sha(path) != result["outputs"][path.name]:
            raise ValueError(f"Image differs from the fixed-input record: {path}")
        return np.asarray(Image.open(path))

    tissue = array("target")[110:-110, 110:-110]
    predicted, reference = array("predicted") > 0, array("reference") > 0
    heat = array("probability")
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 5.25))
    fig.subplots_adjust(left=.046, right=.99, top=.88, bottom=.17, wspace=.12)
    titles = ["A   H&E 原图局部", "B   TLS 像素得分", "C   在原图上核对边界"]
    for ax, title in zip(axes, titles):
        ax.set_title(title, loc="left", fontsize=14, pad=10, weight="bold")
        ax.set_xticks([0, 256, 512, 768, 1023])
        ax.set_yticks([0, 256, 512, 768, 1023] if ax is axes[0] else [])
        ax.tick_params(length=2, labelsize=9, colors=INK)
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[0].imshow(tissue)
    axes[0].add_patch(Rectangle((42, 892), 255, 110, color="white", alpha=.9))
    axes[0].plot([70, 70 + 100/result["model_input_mpp"][0]], [967, 967], color=INK, lw=3)
    axes[0].text(169, 933, "100 µm", ha="center", va="center", fontsize=11)
    scores = axes[1].imshow(heat, cmap="magma", vmin=0, vmax=255)
    bar = fig.colorbar(scores, cax=axes[1].inset_axes([.02, -.165, .96, .033]), orientation="horizontal",
                       ticks=[0, 64, 128, 192, 210, 255])
    bar.outline.set_visible(False)
    bar.ax.tick_params(labelsize=9, length=2)
    axes[2].imshow(tissue)
    for mask, color in [(predicted, "#00646b"), (reference, "#bc4707")]:
        for width, stroke in [(3.4, "white"), (1.9, color)]:
            axes[2].contour(mask, levels=[.5], colors=[stroke], linewidths=width)
    axes[0].text(.5, -.16, "横向 x，纵向 y  ·  像素", transform=axes[0].transAxes, ha="center", fontsize=11)
    for x, label, color in [(.03, "自动", "#00646b"), (.30, "参考", "#bc4707"), (.58, f'IoU  {result["iou"]:.3f}', INK)]:
        axes[2].text(x, -.16, label, transform=axes[2].transAxes, color=color, fontsize=12, weight="bold")
    return fig


def stages(report):
    fig, ax = plt.subplots(figsize=(13.6, 5.1))
    fig.subplots_adjust(left=.015, right=.985, top=.98, bottom=.02)
    ax.set(xlim=(-2.05, 7.38), ylim=(5.95, -1.4))
    ax.axis("off")

    def label(x, y, value, color=INK, size=12, bold=False, align="center"):
        ax.text(x, y, value, ha=align, va="center", fontsize=size, color=color,
                weight="bold" if bold else "normal")

    label(-2, -.56, "输入图块", bold=True, align="left")
    label(1.5, -1.08, "第一步    哪一类得分最高？", BLUE, 14, True)
    label(4.79, -1.08, "第二步    仅成熟时采用", TEAL, 14, True)
    label(6.52, -.56, "最终分期", bold=True)
    first = ["Immature", "Mature", "Primary", "Secondary"]
    second = ["Primary", "Secondary"]
    for j, key in enumerate(first + second):
        label(j + (.29 if j >= 4 else 0), -.43, key, size=11)
    names = ["TLS1", "TLS2", "TLS3", "肺鳞癌 · 自动轮廓", "同一处 · 参考轮廓"]
    rows = report["classification"]["predictions"] + report["paired_crops"]
    for i, (name, row) in enumerate(zip(names, rows, strict=True)):
        y = i + .28 + (.34 if i >= 3 else 0)
        label(-2, y, name, align="left")
        use = row["step2_used"]
        if not use:
            row = report["comparison_only"]
        for j, key in enumerate(first + second):
            step = "step1" if j < 4 else "step2"
            x = j + (.29 if j >= 4 else 0)
            ignored = j >= 4 and not use
            won = row[step+"_top"] == key and not ignored
            bg = "#e6e8ec" if ignored else (BLUE if j < 4 else TEAL) if won else "#f0f5fa"
            ax.add_patch(Rectangle((x-.485, y-.43), .97, .86, facecolor=bg))
            label(x, y, f"{row[step][key]:.4f}", "white" if won else "#616977" if ignored else INK, 11, won)
        label(6.52, y, row["stage"], INK, 14, True)
    ax.axhline(2.95, color="#c2d2df", lw=1)
    label(-2, 5.55, "深色为采用的最高分。灰色仅供对照。分数取四位小数，0.0000 和 1.0000 均可能来自舍入。", size=11, align="left")
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", type=Path, default=ROOT / "outputs/maintenance/tls_he_20261212/detector/final")
    args = parser.parse_args()
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    font = next(f for f in ("Microsoft YaHei", "Noto Sans CJK SC", "PingFang SC") if f in fonts)
    plt.rcParams.update({"font.family": font, "text.color": INK, "axes.titlecolor": INK})
    report = json.loads(RECORD.read_bytes())
    OUT.mkdir(parents=True, exist_ok=True)
    provenance = {
        "record_sha256": sha(RECORD), "script_sha256": sha(Path(__file__)), "matplotlib": matplotlib.__version__,
        "study": report["study"], "code": report["author_repo"], "font": font,
        "images": {"tls-he-detection": "TCGA Research Network, TCGA-56-8628-01Z-00-DX1. Center crop, heatmap and contours. Reference annotation rasterized and overlaid.",
                   "tls-he-stages": "Local classifier outputs on three author examples and two crops of one structure. No JPEGs redistributed."},
        "slide": "https://portal.gdc.cancer.gov/files/f8127af7-a598-48bf-94f7-f7d395ba0b52",
        "hooknet": "Mart van Rijthoven, doi:10.5281/zenodo.10614942 and doi:10.5281/zenodo.10614928, https://creativecommons.org/licenses/by-nc/4.0/",
        "sha256": {},
    }
    for name, fig in [("detection", detection(args.window, report["detection"])), ("stages", stages(report))]:
        path = OUT / f"tls-he-{name}.png"
        fig.savefig(path, dpi=170)
        plt.close(fig)
        provenance["sha256"][path.name] = sha(path)
    (OUT / "tls-he.provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
