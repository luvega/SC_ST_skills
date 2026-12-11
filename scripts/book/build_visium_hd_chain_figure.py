"""Draw the audited Visium HD crop, bin assignments and UMI totals."""

import argparse
from collections import Counter
from hashlib import sha256
import importlib.metadata
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib import patheffects
from matplotlib.patches import Rectangle
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://www.10xgenomics.com/support/software/space-ranger/4.0/resources/visium-hd-example-data"
FORMATS = "https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/segmented-outputs"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
DATA = ROOT / "outputs/maintenance/scst_spatial_python_20261211/visium_hd"
WORK = ROOT / "outputs/maintenance/visium_hd_chain"
OUTLINE_COLORS = ("#18e6d8", "#ffce64", "#b6e7ff")
BIN_COLORS = ("#ffffff", "#19ae9d", "#e07c34", "#523b90")
BIN_LABELS = ("均未分配", "仅 StarDist 核扩张", "仅 Space Ranger 细胞", "两种方法均分配")


def read_polygons(path, box):
    x0, y0, x1, y1 = box
    rings = []
    for feature in json.loads(path.read_text(encoding="utf-8"))["features"]:
        geometry = feature["geometry"]
        parts = geometry["coordinates"]
        polygons = parts if geometry["type"] == "MultiPolygon" else [parts]
        for polygon in polygons:
            for ring in polygon:
                pixels = np.asarray(ring)
                if (pixels[:, 0].max() >= x0 and pixels[:, 0].min() <= x1
                        and pixels[:, 1].max() >= y0 and pixels[:, 1].min() <= y1):
                    rings.append(pixels)
    return rings


def draw_image(ax, rgb, box, view=None):
    x0, y0, x1, y1 = box
    ax.imshow(rgb, extent=(x0, x1, y1, y0), interpolation="none")
    left, top, right, bottom = view or box
    ax.set(xlim=(left, right), ylim=(bottom, top), aspect="equal",
           xlabel="fullres x（列像素）", ylabel="fullres y（行像素）")


def legend_line(color, label, width=2):
    return Line2D([], [], color=color, lw=width, label=label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bins", type=Path, default=WORK / "run/bins.tsv")
    parser.add_argument("--summary", type=Path, default=WORK / "run/summary.json")
    parser.add_argument("--output", type=Path, default=ROOT / "book/assets/figures/ch17/visium-hd-chain.png")
    args = parser.parse_args()
    args.bins, args.summary, args.output = args.bins.resolve(), args.summary.resolve(), args.output.resolve()
    mask_path = WORK / "labels.npy"
    image_path = WORK / "he-native.png"
    record_path = DATA / "nuclei-validation.json"
    source = json.loads(record_path.read_text(encoding="utf-8"))
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    cells_path = WORK / "outs/segmented_outputs/cell_segmentations.geojson"
    nuclei_path = WORK / "outs/segmented_outputs/nucleus_segmentations.geojson"
    scale_path = WORK / "outs/binned_outputs/square_002um/spatial/scalefactors_json.json"
    scale = json.loads(scale_path.read_text(encoding="utf-8"))
    if scale["tissue_hires_scalef"] != 1.0:
        raise ValueError("This fixed figure needs the v4.0.1 crop with hires scale 1.0.")
    crop = source["crop_box_xyxy"]
    box = tuple(coord - 0.5 for coord in crop)
    x0, y0, x1, y1 = box
    mask = np.load(mask_path, allow_pickle=False)
    digest = lambda path: sha256(path.read_bytes()).hexdigest()
    if (digest(mask_path) != source["measurements"][1]["mask_sha256"]
            or digest(image_path) != source["measurements"][0]["image_sha256"]):
        raise ValueError("H&E crop or mask digest differs from the recorded input.")
    with Image.open(image_path) as image:
        rgb = np.asarray(image.convert("RGB"))
    if rgb.shape[:2] != (y1 - y0, x1 - x0):
        raise ValueError("H&E crop dimensions differ from its recorded box.")
    cell_rings, nucleus_rings = read_polygons(cells_path, box), read_polygons(nuclei_path, box)
    bins = pd.read_csv(args.bins, sep="\t")
    tissue = bins.loc[bins["in_tissue"] == 1].copy()
    tissue["stardist"] = tissue["predicted_cell"] > 0
    tissue["vendor"] = tissue["sr_in_cell"].eq(True)
    tissue["assignment"] = tissue["stardist"].astype(int) + 2 * tissue["vendor"].astype(int)
    if len(tissue) != summary["crop_in_tissue_bins"]:
        raise ValueError("In-tissue bin count differs from the run summary.")

    fonts = {font.name for font in font_manager.fontManager.ttflist}
    font = next(name for name in ("Microsoft YaHei", "SimHei", "Noto Sans CJK SC") if name in fonts)
    plt.rcParams.update({"font.family": font, "font.size": 10, "axes.unicode_minus": False})
    fig, axes = plt.subplots(2, 2, figsize=(10.8, 10.3), constrained_layout=True)
    left, right, zoom, values = axes.ravel()

    draw_image(left, rgb, box)
    # Use one rasterized edge per adjacent label change, drawn at the native crop extent.
    edges = np.zeros(mask.shape, dtype=bool)
    edges[1:, :] |= mask[1:, :] != mask[:-1, :]
    edges[:, 1:] |= mask[:, 1:] != mask[:, :-1]
    edge_rgb = np.zeros((*edges.shape, 4), dtype=np.uint8)
    edge_rgb[edges] = [24, 230, 216, 230]
    left.imshow(edge_rgb, extent=(x0, x1, y1, y0), interpolation="none")
    left.set_title("A. StarDist 核掩膜还原到原图")
    left.legend(handles=[legend_line(OUTLINE_COLORS[0], "预测核边缘")], loc="upper right")
    bar_end = x1 - 22
    length = 50 / scale["microns_per_pixel"]
    marker = [patheffects.withStroke(linewidth=4, foreground="#2c2330")]
    left.plot([bar_end - length, bar_end], [y1 - 11] * 2, color="white", lw=2, path_effects=marker)
    left.text(bar_end - length / 2, y1 - 20, "50 µm", color="white", ha="center",
              path_effects=[patheffects.withStroke(linewidth=2.2, foreground="#2c2330")])

    draw_image(right, rgb, box)
    right.add_collection(LineCollection(cell_rings, colors=OUTLINE_COLORS[1], linewidths=0.68))
    right.add_collection(LineCollection(nucleus_rings, colors=OUTLINE_COLORS[2], linewidths=0.48))
    right.set_title("B. Space Ranger 核与细胞轮廓")
    right.legend(handles=[legend_line(OUTLINE_COLORS[2], "核"), legend_line(OUTLINE_COLORS[1], "细胞")],
                 loc="upper right")

    zoom_box = (1050, 4750, 1100, 4800)
    for ax in (left, right):
        ax.add_patch(Rectangle(zoom_box[:2], 50, 50, fill=False, ec="#14202a", lw=1.4, ls="--"))
    draw_image(zoom, rgb, box, zoom_box)
    shown = tissue.loc[tissue["x_fullres"].between(zoom_box[0], zoom_box[2])
                       & tissue["y_fullres"].between(zoom_box[1], zoom_box[3])]
    if shown.empty:
        raise ValueError("The fixed coordinate inset contains no in-tissue bins.")
    for group, label, color in zip(range(4), BIN_LABELS, BIN_COLORS):
        rows = shown.loc[shown["assignment"] == group]
        zoom.scatter(rows["x_fullres"], rows["y_fullres"], s=13, edgecolors="#25212b",
                     linewidths=0.3, c=color, label=label)
    zoom.set_title("C. 组织内 2 µm bins 的分配状态")
    zoom.legend(ncols=2, loc="upper center", bbox_to_anchor=(0.50, -0.18), fontsize=8, frameon=False)

    total = int(tissue["raw_umi"].sum())
    routes = ("StarDist 核内", "Space Ranger 核内", "StarDist 核扩张", "Space Ranger 细胞")
    conditions = (
        tissue["predicted_nucleus"] > 0, tissue["sr_in_nucleus"].eq(True),
        tissue["stardist"], tissue["vendor"],
    )
    assigned = [int(tissue.loc[condition, "raw_umi"].sum()) for condition in conditions]
    expected = [summary["crop_matrices"][key]["umi"]
                for key in ("predicted_nucleus", "predicted_cell", "space_ranger_crop")]
    if total != summary["crop_in_tissue_umi"] or assigned[0:1] + assigned[2:] != expected:
        raise ValueError("Bin-based UMI totals differ from the run matrices.")
    values.barh(routes, assigned, color=["#41a8a0", "#e69861", "#178475", "#a8582a"], height=0.52)
    values.invert_yaxis()
    values.set(xlim=(0, total * 1.08), xlabel="分配给核或细胞的原始 UMI",
               title="D. 同一图块内组织 bins 的计数")
    values.axvline(total, color="#5e646d", ls=":", lw=1.1, label=f"共同输入 {total:,} UMI")
    values.legend(loc="lower right", frameon=False)
    for row, number in enumerate(assigned):
        values.text(number + total * 0.012, row, f"{number:,}（{number / total:.1%}）", va="center")
    fig.supxlabel("H&E 数据：10x Genomics, Visium HD 3′ Tiny Mouse Brain, CC BY 4.0；裁切后叠加标注。",
                  fontsize=8, color="#444444")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=190)
    plt.close(fig)

    inputs = [image_path, mask_path, record_path, cells_path, nuclei_path, scale_path, args.bins, args.summary]
    provenance = {
        "asset": args.output.relative_to(ROOT).as_posix(), "sha256": digest(args.output),
        "figure_source_label": "local-run output",
        "generator": Path(__file__).resolve().relative_to(ROOT).as_posix(),
        "code_sha256": digest(Path(__file__)),
        "command": ["outputs/core_validation/python/.venv/Scripts/python.exe",
                    "scripts/book/build_visium_hd_chain_figure.py", *sys.argv[1:]],
        "environment": {"python": sys.version.split()[0],
                        **{name: importlib.metadata.version(name)
                           for name in ("matplotlib", "numpy", "pandas", "Pillow")}},
        "inputs": [{"path": path.relative_to(ROOT).as_posix(), "sha256": digest(path)} for path in inputs],
        "source_urls": [SOURCE, FORMATS, LICENSE],
        "source_archive_sha256": source["archive_sha256"],
        "microscopy_credit": "10x Genomics, Visium HD 3′ Tiny Mouse Brain, Space Ranger 4.0.1, CC BY 4.0; H&E cropped and annotated.",
        "third_party_microscopy_pixels": True,
        "crop_box_xyxy": crop, "fullres_crop_extent_xyxy": box, "inset_box_xyxy": zoom_box,
        "crop_tissue_bins": len(tissue),
        "inset_bin_states": {BIN_LABELS[group]: n for group, n in sorted(Counter(shown["assignment"]).items())},
        "crop_input_umis": total, "assigned_umis": dict(zip(routes, assigned)),
        "meaning": "Same measured crop, bin-center statuses for two assignment approaches, and assigned raw UMI on a common in-tissue denominator. Neither method's labels serve as truth.",
        "human_teaching_review": "pending",
    }
    args.output.with_suffix(".provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n",
                                                           encoding="utf-8")
    print(json.dumps({"asset": provenance["asset"], "sha256": provenance["sha256"],
                      "input_umis": total, "assigned_umis": assigned}, ensure_ascii=False))


if __name__ == "__main__":
    main()
