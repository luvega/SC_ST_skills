"""Scan the fixed TCGA LUSC slide. Requires tls_he_detect.py alongside this file.

Run in the detection environment. No annotations are needed for this step.
"""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import openslide
from PIL import Image

from tls_he_detect import SLIDE, SOURCES, digest


SIZE = 1024
STRIDE = 768


def positions(length):
    return [*range(0, length - SIZE, STRIDE), length - SIZE]


def read_rgb(slide, xy, level, size):
    field = slide.read_region(xy, level, size)
    rgb = Image.new("RGB", size, "white")
    rgb.paste(field, mask=field.getchannel("A"))
    return rgb


def tissue_mask(slide):
    thumb = read_rgb(slide, (0, 0), 2, slide.level_dimensions[2])
    sat = cv2.cvtColor(np.asarray(thumb), cv2.COLOR_RGB2HSV)[:, :, 1]
    otsu, _ = cv2.threshold(sat, 0, 255, cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx((sat > otsu / 2).astype(np.uint8), cv2.MORPH_CLOSE, kernel)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    keep = stats[:, cv2.CC_STAT_AREA] >= 1000
    keep[0] = False
    size = tuple(n // 2 for n in slide.dimensions)
    tissue = cv2.resize(keep[labels].astype(np.uint8), size, interpolation=cv2.INTER_NEAREST)
    if not tissue.any():
        raise ValueError("Empty tissue mask")
    return thumb, tissue, otsu / 2, int(keep.sum())


def load_hooknet(folder):
    from tensorflow.keras.layers import LeakyReLU

    with TemporaryDirectory() as temp:
        src = Path(temp) / "hooknet"
        src.mkdir()
        (src / "__init__.py").touch()
        (src / "utils.py").write_bytes((folder / "utils.py").read_bytes())
        code = (folder / "tensorflowmodel.py").read_text(encoding="utf8")
        code = code.replace("from tensorflow.python.framework.ops import Tensor", "from tensorflow import Tensor")
        (src / "tensorflowmodel.py").write_text(code, encoding="utf8")
        sys.path.insert(0, temp)
        try:
            from hooknet.tensorflowmodel import HookNet
        finally:
            sys.path.pop(0)
        return HookNet(input_shape=[[1244, 1244, 3]] * 2, hook_indices=[2, 4], n_classes=3,
                       batch_norm=True, n_filters=32, activation=LeakyReLU(alpha=0.1),
                       model_weights=str(folder / "weights.h5"))


def scan(folder, out):
    inputs = {name: sha for name, (_, sha) in SOURCES.items() if name != "data.zip"}
    for name, sha in inputs.items():
        if digest(folder / name) != sha:
            raise ValueError(f"Unexpected input: {name}")
    out.mkdir(parents=True)
    with openslide.OpenSlide(folder / f"{SLIDE}.svs") as slide:
        mpp = [float(slide.properties[f"openslide.mpp-{axis}"]) for axis in "xy"]
        if slide.dimensions != (32614, 15632) or mpp != [0.252, 0.252]:
            raise ValueError("Check slide geometry")
        thumb, tissue, threshold, components = tissue_mask(slide)
        thumb.save(out / "thumbnail.png")
        Image.fromarray(tissue * 255).save(out / "tissue.png")
        height, width = tissue.shape
        grid = [(x, y) for y in positions(height) for x in positions(width)]
        tiles = [(x, y) for x, y in grid if tissue[y:y+SIZE, x:x+SIZE].any()]
        print(f"Mask threshold {threshold}, {components} components, {len(tiles)}/{len(grid)} windows", flush=True)
        model = load_hooknet(folder)
        rows = []
        for i, (x, y) in enumerate(tiles, 1):
            center = np.array([2*x + SIZE, 2*y + SIZE])
            views = []
            for level in (0, 1):
                start = tuple(center - round(1244 * slide.level_downsamples[level]))
                field = read_rgb(slide, start, level, (2488, 2488))
                views.append(np.asarray(field.resize((1244, 1244), Image.Resampling.LANCZOS))[None])
            scores = model.predict_on_batch(views, argmax=False)
            if scores.shape != (1, 1030, 1030, 3) or not np.allclose(scores.sum(-1), 1, atol=1e-5):
                raise ValueError(f"Unexpected prediction at {x},{y}")
            path = out / f"window_{i:03d}.npy"
            np.save(path, scores[0, 3:-3, 3:-3], allow_pickle=False)
            rows.append({"x": x, "y": y, "file": path.name, "sha256": digest(path)})
            print(f"{i}/{len(tiles)} {path.name} ({x},{y})", flush=True)
        info = {"slide": SLIDE, "level0_wh": slide.dimensions, "level0_mpp": mpp[0],
                "downsamples": slide.level_downsamples, "grid_mpp": mpp[0]*2, "mask_saturation_gt": threshold,
                "components": components, "tissue_px": int(tissue.sum()), "mask_sha256": digest(out / "tissue.png"),
                "grid_windows": len(grid), "stride": STRIDE, "size": SIZE, "windows": rows,
                "inputs": inputs, "script_sha256": digest(Path(__file__)), "openslide": openslide.__library_version__,
                "versions": {p: version(p) for p in ("tensorflow", "numpy", "pillow", "openslide-python", "opencv-python-headless")}}
        (out / "scan.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--outdir", required=True, type=Path)
    args = parser.parse_args()
    scan(args.inputs, args.outdir)
