"""Predict overlapping StarDist H&E tiles on a registered Visium HD hires frame."""

import argparse
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path
import platform


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def tiles(width, height, core, halo):
    for row, top in enumerate(range(0, height, core)):
        for col, left in enumerate(range(0, width, core)):
            right, bottom = min(left + core, width), min(top + core, height)
            tile_id = f"r{row:02d}c{col:02d}"
            yield {
                "id": tile_id,
                "core_xyxy": [left, top, right, bottom],
                "context_xyxy": [max(0, left - halo), max(0, top - halo),
                                 min(width, right + halo), min(height, bottom + halo)],
                "context_mask": f"masks/{tile_id}.npy",
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="Registered spatial/tissue_hires_image.png")
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--outdir", required=True, type=Path, help="New or empty output directory")
    parser.add_argument("--core", type=int, default=512, help="Core width and height in hires pixels")
    parser.add_argument("--halo", type=int, default=32, help="Context on each edge, in hires pixels")
    parser.add_argument("--upsample", type=int, default=2, help="Integer bicubic image scale")
    args = parser.parse_args()
    if args.upsample < 1 or args.halo < 1 or args.core <= 2 * args.halo:
        parser.error("Require positive integer scale and 0 < 2 * halo < core.")
    if args.outdir.exists() and (not args.outdir.is_dir() or any(args.outdir.iterdir())):
        parser.error("Use a new or empty output directory.")
    model_paths = [args.model_dir / name for name in ("config.json", "thresholds.json", "weights_best.h5")]
    if not all(path.is_file() for path in model_paths):
        parser.error("Extract the official RGB H&E model zip into --model-dir.")

    from csbdeep.utils import normalize_mi_ma
    import numpy as np
    from PIL import Image
    from stardist.models import StarDist2D

    with Image.open(args.image) as image:
        if image.mode != "RGB":
            parser.error("Use a registered RGB H&E image.")
        image.load()
        grid = list(tiles(*image.size, args.core, args.halo))
        spec = {
            "image_size_xy": list(image.size), "image_sha256": digest(args.image),
            "core_hires_px": args.core, "halo_hires_px": args.halo, "upsample": args.upsample,
            "resampling": "Pillow BICUBIC; integer grid over the shared hires frame",
            "normalization_percentiles": [1, 99.8],
            "normalization_span_floor_8bit": 1,
            "model": args.model_dir.name,
            "model_components_sha256": {path.name: digest(path) for path in model_paths},
            "thresholds": json.loads(model_paths[1].read_text(encoding="utf-8")),
            "environment": {"python": platform.python_version(),
                            **{name: version(name) for name in (
                                "stardist", "csbdeep", "tensorflow", "Pillow", "numpy", "keras")}},
            "tiles": grid,
        }
        model = StarDist2D(None, name=args.model_dir.name, basedir=str(args.model_dir.parent))
        (args.outdir / "masks").mkdir(parents=True)
        for index, tile in enumerate(grid, 1):
            x0, y0, x1, y1 = tile["context_xyxy"]
            size = ((x1 - x0) * args.upsample, (y1 - y0) * args.upsample)
            # Sample from the shared raster so adjacent windows have identical overlapping RGB pixels.
            pixels = np.asarray(image.resize(size, Image.Resampling.BICUBIC, box=(x0, y0, x1, y1)))
            low, high = np.percentile(pixels, (1, 99.8), axis=(0, 1))
            # One RGB level prevents nearly flat windows from amplifying rare background pixels.
            normalized = normalize_mi_ma(pixels, low, np.maximum(high, low + 1))
            labels, _ = model.predict_instances(normalized, verbose=False)
            if labels.shape != size[::-1]:
                raise ValueError(f"Unexpected shape for {tile['id']}: {labels.shape}")
            path = args.outdir / tile["context_mask"]
            np.save(path, labels, allow_pickle=False)
            tile.update(nuclei=int(np.count_nonzero(np.unique(labels))), mask_sha256=digest(path),
                        normalization_floor_channels=int(np.count_nonzero(high - low < 1)))
            print(f"{index}/{len(grid)} {tile['id']} {tile['nuclei']}", flush=True)
    (args.outdir / "tiles.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
