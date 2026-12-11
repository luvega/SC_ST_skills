"""Draw the fixed Visium HD tile, bin-assignment and UMI sensitivity figure."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import PercentFormatter
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "outputs/maintenance/visium_hd_tiles"
SOURCE = ROOT / "outputs/maintenance/scst_spatial_python_20261211/visium_hd/tissue_hires_image.png"
SCALE = (ROOT / "outputs/maintenance/visium_hd_chain/outs/binned_outputs/square_002um/spatial"
         / "scalefactors_json.json")
OUTPUT = ROOT / "book/assets/figures/ch17/visium-hd-tiles.png"
DATA_URL = "https://www.10xgenomics.com/support/software/space-ranger/4.0/resources/visium-hd-example-data"
MAPPING_URL = "https://www.10xgenomics.com/support/software/space-ranger/4.0/analysis/outputs/segmented-outputs"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
COLORS = ("#087c79", "#aa471c", "#554098")
RADII = (0, 2, 4, 8)


def load_tsv(path, fields):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    lookup = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in lookup:
            raise ValueError(f"{path}: repeated summary key {key}")
        lookup[key] = row
    return lookup


def draw_overview(ax, image_path, tiles, scale):
    with Image.open(image_path) as source:
        image_bounds = source.size
        left = max(min(t["context_xyxy"][0] for t in tiles) - 40, 0)
        top = max(min(t["context_xyxy"][1] for t in tiles) - 35, 0)
        right = min(max(t["context_xyxy"][2] for t in tiles) + 35, image_bounds[0])
        bottom = min(max(t["context_xyxy"][3] for t in tiles) + 65, image_bounds[1])
        with source.crop((left, top, right, bottom)) as overview:
            ax.imshow(overview.convert("RGB"), extent=(left - 0.5, right - 0.5, bottom - 0.5, top - 0.5))
    for tile, color in zip(tiles, COLORS, strict=True):
        for field, linestyle in (("core_xyxy", "-"), ("context_xyxy", "--")):
            x0, y0, x1, y1 = tile[field]
            for stroke, width in (("white", 3.6), (color, 1.9)):
                ax.add_patch(Rectangle((x0 - 0.5, y0 - 0.5), x1 - x0, y1 - y0,
                                       ec=stroke, fill=False, lw=width, ls=linestyle))
        x0, y0, _, _ = tile["core_xyxy"]
        ax.text(x0 + 8, y0 + 16, tile["id"], color="white", weight="bold",
                va="top", bbox={"fc": color, "ec": "white", "boxstyle": "round,pad=0.2"})
    px = 200 / float(scale["microns_per_pixel"])
    ax.plot([right - 24 - px, right - 24], [bottom - 19] * 2, lw=2.2, color="#241d25")
    ax.text(right - 24 - px / 2, bottom - 23, "200 µm", va="bottom", ha="center",
            bbox={"fc": "white", "ec": "none", "alpha": 0.9, "pad": 1})
    ax.set(title="A  同一切片的图块位置", xlabel="fullres x（像素）", ylabel="fullres y（像素）",
           xlim=(left, right), ylim=(bottom, top), aspect="equal")
    ax.legend(handles=[Line2D([], [], color="#423745", lw=2, label="核心图块"),
                       Line2D([], [], color="#423745", lw=1.25, ls="--", label="外围图像")],
              loc="upper left", fontsize=8, framealpha=0.9)


def draw_assigned(ax, summaries, tiles, kind):
    for tile, color in zip(tiles, COLORS, strict=True):
        tile_id = tile["id"]
        rows = [summaries[(tile_id, "context", str(radius), "all")] for radius in RADII]
        denom_key, value_key = ("n_bins", "assigned_bins") if kind == "bins" else ("input_umi", "assigned_umi")
        reference_key, nucleus_key = (("sr_in_cell_bins", "sr_in_nucleus_bins") if kind == "bins"
                                      else ("sr_in_cell_umi", "sr_in_nucleus_umi"))
        denom = int(rows[0][denom_key])
        reference = int(rows[0][reference_key])
        if denom <= 0 or any(int(row[denom_key]) != denom or int(row[reference_key]) != reference for row in rows):
            raise ValueError(f"{tile_id}: inconsistent denominator or Space Ranger baseline")
        values = [int(row[value_key]) / denom for row in rows]
        ax.plot(RADII, values, lw=2, marker="o", ms=5, color=color, label=f"{tile_id}  ·  {denom:,}")
        ax.hlines(reference / denom, RADII[0], RADII[-1], lw=1.05, ls="--", color=color, alpha=0.75)
        ax.plot(0, int(rows[0][nucleus_key]) / denom, color=color, marker="x", ms=7, mew=1.5)
    title, ylabel = (("B  2 µm bin 归属率", "已分配 / 组织内 bin") if kind == "bins"
                     else ("C  分配的原始 UMI 比例", "已分配 UMI / 组织内总 UMI"))
    ax.set(title=title, ylabel=ylabel, xlabel="核扩张距离（µm）", xticks=RADII, ylim=(0, None))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(title="图块 · 分母", frameon=False, fontsize=8, title_fontsize=8)
    ax.grid(axis="y", alpha=0.19)


def draw_edge(ax, transitions, tiles):
    positions, labels, denominators, relabeled = [], [], [], []
    values = {"core_to_context_trim": [], "context_trim_to_context": []}
    for index, tile in enumerate(tiles):
        for offset, region in enumerate(("edge", "interior")):
            positions.append(3 * index + offset)
            labels.append(f"{tile['id']}\n{'边缘' if region == 'edge' else '内部'}")
            rows = [transitions[(tile["id"], "8", comparison, region)] for comparison in values]
            denominator = int(rows[0]["n_bins"])
            if denominator <= 0 or int(rows[1]["n_bins"]) != denominator:
                raise ValueError("Inconsistent edge/interior denominator.")
            denominators.append(denominator)
            for row, output in zip(rows, values.values(), strict=True):
                output.append((int(row["gain_bins"]) + int(row["loss_bins"])) / denominator)
            relabeled.append(int(rows[1]["changed_identity_bins"]) / denominator)
    for offset, color, label, y, upper in zip(
            (-0.19, 0.19), ("#b4542a", "#188675"), ("推断加入外围图像", "扩张保留外围核"),
            values.values(), ([0] * len(positions), relabeled), strict=True):
        xs = [x + offset for x in positions]
        ax.bar(xs, y, color=color, width=0.36, label=label)
        if offset > 0:
            ax.bar(xs, upper, bottom=y, width=0.36, color="#b9ddcf", edgecolor="#197169",
                   linewidth=0.3, hatch="///", label="仍归属但换核")
        for x, count, reassign in zip(xs, y, upper, strict=True):
            value = count + reassign
            if value:
                label = f"{value:.1%}" if value >= 0.001 else f"{value:.2%}"
                ax.annotate(label, (x, value), xytext=(0, 3), textcoords="offset points",
                            ha="center", fontsize=7, color=color)
    ax.set(title="D  8 µm 时，核心图块 bin 的归属变化", ylabel="归属发生变化 / 本区 bin",
           xticks=positions, xticklabels=[f"{label}\nn={n:,}" for label, n in zip(labels, denominators, strict=True)])
    max_change = max(max(values["core_to_context_trim"]),
                     max(a + b for a, b in zip(values["context_trim_to_context"], relabeled, strict=True)))
    ax.set_ylim(0, max_change * 1.42 or 1)
    ax.tick_params(axis="x", labelsize=7.5)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc="upper right", frameon=False, fontsize=8)
    ax.grid(axis="y", alpha=0.19)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tiles", type=Path, default=WORK / "tile_spec.json")
    parser.add_argument("--run", type=Path, default=WORK / "run-final")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    tiles_path, run, output = (path.resolve() for path in (args.tiles, args.run, args.output))
    tile_spec = json.loads(tiles_path.read_text("utf-8"))
    tiles = tile_spec["tiles"]
    scale = json.loads(SCALE.read_text("utf-8"))
    if scale["tissue_hires_scalef"] != 1 or len(tiles) != 3 or digest(SOURCE) != tile_spec["image_sha256"]:
        raise ValueError("Figure expects the three fixed v4.0.1 tiles and their hires image at scale 1.")
    summaries_path = run / "radius_summary.tsv"
    transitions_path = run / "edge_transitions.tsv"
    checked_run_path = run / "summary.json"
    checked_run = json.loads(checked_run_path.read_text("utf-8"))
    if tuple(checked_run["radii_um"]) != RADII or checked_run["edge_band_um"] != 8:
        raise ValueError("Expected the fixed radius panel and 8 µm edge definition.")
    summaries = load_tsv(summaries_path, ("tile", "mode", "radius_um", "region"))
    transitions = load_tsv(transitions_path, ("tile", "radius_um", "comparison", "region"))
    for row in summaries.values():
        if int(row["assigned_umi"]) + int(row["unassigned_umi"]) != int(row["input_umi"]):
            raise ValueError("An input row fails UMI conservation.")
    fonts = {font.name for font in font_manager.fontManager.ttflist}
    font = next((name for name in ("Microsoft YaHei", "SimHei", "Noto Sans CJK SC") if name in fonts), None)
    if font is None:
        raise ValueError("Install a supported Chinese sans-serif font to render the figure.")
    plt.rcParams.update({"font.family": font, "font.size": 10, "axes.unicode_minus": False})
    fig, plots = plt.subplots(2, 2, figsize=(12, 9.1))
    fig.subplots_adjust(left=0.075, right=0.98, bottom=0.13, top=0.90, wspace=0.30, hspace=0.39)
    overview, bins, umi, edge = plots.ravel()
    draw_overview(overview, SOURCE, tiles, scale)
    draw_assigned(bins, summaries, tiles, "bins")
    draw_assigned(umi, summaries, tiles, "umi")
    draw_edge(edge, transitions, tiles)
    fig.legend(handles=(Line2D([], [], color="#404046", lw=2, marker="o", ms=4, label="B、C 实线：有外围的 StarDist"),
                        Line2D([], [], color="#404046", lw=1.25, ls="--", label="虚线：Space Ranger 细胞"),
                        Line2D([], [], color="#404046", ls="none", marker="x", label="×：Space Ranger 核")),
               loc="upper center", bbox_to_anchor=(0.5, 0.988), frameon=False, ncols=3, fontsize=9)
    fig.text(0.06, 0.055, "D 的边缘为距核心框不超过 8 µm 的组织内 bin。实色：有无归属切换。斜线：同一掩膜可核对的换核。", fontsize=8)
    fig.text(0.06, 0.030, "H&E：10x Genomics, Visium HD 3′ Tiny Mouse Brain, Space Ranger 4.0.1, CC BY 4.0。图像已裁剪并叠加标注。", fontsize=8)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180)
    plt.close(fig)
    files = (SOURCE, SCALE, tiles_path, summaries_path, transitions_path, checked_run_path)
    provenance = {
        "asset": output.relative_to(ROOT).as_posix(),
        "sha256": digest(output),
        "figure_source_label": "local-run output",
        "generator": Path(__file__).resolve().relative_to(ROOT).as_posix(),
        "code_sha256": digest(Path(__file__)),
        "command": ["python", Path(__file__).resolve().relative_to(ROOT).as_posix(), *sys.argv[1:]],
        "environment": {"python": sys.version.split()[0], "matplotlib": matplotlib.__version__, "font": font},
        "inputs": [{"path": path.relative_to(ROOT).as_posix(), "sha256": digest(path)} for path in files],
        "source_urls": [DATA_URL, MAPPING_URL, LICENSE_URL],
        "source_archive_sha256": tile_spec["archive_sha256"],
        "microscopy_credit": "10x Genomics, Visium HD 3′ Tiny Mouse Brain, Space Ranger 4.0.1, CC BY 4.0; cropped and annotated.",
        "third_party_microscopy_pixels": True,
        "tiles": [{key: tile[key] for key in ("id", "core_xyxy", "context_xyxy")} for tile in tiles],
        "radii_um": RADII,
        "edge_band_um": 8,
        "figure_scope": "Same in-tissue 2 µm bin universe per tile. Edge bars show binary membership changes; hatch adds label changes in same-mask comparison. Space Ranger is a reference.",
    }
    output.with_suffix(".provenance.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: provenance[k] for k in ("asset", "sha256")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
