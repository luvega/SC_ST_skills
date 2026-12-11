"""Predict nuclear instances on a small RGB H&E crop from a Visium HD image.

Use the original microscope image at a known pixel size to prepare the crop.
The integer mask uses crop pixels (row, column), with 0 for background.
Source: https://github.com/stardist/stardist
"""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("image", type=Path, help="Small RGB H&E crop, without grid or fiducials.")
    parser.add_argument("--model-dir", required=True, type=Path, help="Extracted 2D_versatile_he model.")
    parser.add_argument("--output", required=True, type=Path, help="Path to the NumPy .npy label mask.")
    args = parser.parse_args()
    model_files = [args.model_dir / name for name in ("config.json", "thresholds.json", "weights_best.h5")]
    if args.output.suffix.lower() != ".npy" or (args.output.exists() and any(
        path.exists() and args.output.samefile(path) for path in [args.image, *model_files]
    )):
        parser.error("Choose a separate .npy output mask.")
    if not all(path.is_file() for path in model_files):
        parser.error("Extract the official RGB H&E model zip into --model-dir.")

    from csbdeep.utils import normalize
    import numpy as np
    from PIL import Image
    from stardist.models import StarDist2D

    try:
        with Image.open(args.image) as image:
            if image.mode != "RGB":
                parser.error("Use an RGB H&E image crop.")
            pixels = np.asarray(image)
        model = StarDist2D(None, name=args.model_dir.name, basedir=str(args.model_dir.parent))
        labels, _ = model.predict_instances(normalize(pixels, 1, 99.8, axis=(0, 1)), verbose=False)
        with args.output.open("wb") as handle:
            np.save(handle, labels, allow_pickle=False)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({"shape_rows_columns": list(labels.shape), "nuclear_instances": int(np.count_nonzero(np.unique(labels)))}))


if __name__ == "__main__":
    main()
