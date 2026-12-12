"""Classify one already isolated TLS per H&E patch with Cho et al.'s two checkpoints.

Use the files in data/ at Coolgenome/Pan-Cancer_Spatial_Atlas_TLS, commit
8f376e89eb378e000fd410e691993392e81474c8. See doi:10.1126/science.adz2742.
"""

import argparse
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform


WEIGHTS = {
    "TLS_classification_HE_YOLO_step1.pt": "3aa3bafbc86e9e31f748727e9fdc523e823b1e0584d94c173265e0471c80ef0d",
    "TLS_classification_HE_YOLO_step2.pt": "7a4bb7bb371dd2feb6ac87a97625f673f7d0dbc31c223ae66523bc99a89a6085",
}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def winner(scores):
    values = list(scores.values())
    if not all(0 <= x <= 1 for x in values) or not math.isclose(sum(values), 1, abs_tol=1e-5):
        raise ValueError("Expected finite class scores that sum to one")
    return max(scores, key=scores.get) if values.count(max(values)) == 1 else None


def classify(image, predict, audit_all=False):
    first = predict(1, image)
    label = winner(first)
    eligible = label == "Mature"
    second = predict(2, image) if eligible or audit_all else None
    subtype = winner(second) if second is not None else None
    stage = "review"
    if label == "Immature":
        stage = "E-TLS"
    elif eligible:
        stage = {"Primary": "P-TLS", "Secondary": "S-TLS"}.get(subtype, "review")
    return {"image": image.name, "sha256": sha256(image), "step1": first, "step1_top": label,
            "step2": second, "step2_top": subtype, "step2_used": eligible and stage != "review", "stage": stage}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights-dir", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--audit-all", action="store_true", help="Also score non-mature patches for comparison only")
    parser.add_argument("images", nargs="+", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output JSON path")
    if len({p.name.casefold() for p in args.images}) != len(args.images):
        parser.error("Each candidate needs a distinct image name")
    for path in args.images:
        if not path.is_file() or path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            parser.error(f"Expected a cropped JPEG or PNG file: {path}")
    for name, digest in WEIGHTS.items():
        path = args.weights_dir / name
        if not path.is_file() or sha256(path) != digest:
            parser.error(f"Missing or different checkpoint: {path}")

    from ultralytics import YOLO

    step1, step2 = (YOLO(args.weights_dir / name) for name in WEIGHTS)
    if step1.names != {0: "Immature", 1: "Mature", 2: "Primary", 3: "Secondary"} or (
            step2.names != {0: "Primary", 1: "Secondary"}):
        raise ValueError("Class names do not match the checked checkpoints")

    def predict(step, image):
        model = step1 if step == 1 else step2
        result, = model.predict(str(image), imgsz=640, device="cpu", save=False, verbose=False)
        return {result.names[i]: value for i, value in enumerate(result.probs.data.tolist())}

    rows = [classify(path, predict, args.audit_all) for path in args.images]
    packages = ("ultralytics", "torch", "torchvision", "numpy", "opencv-python", "Pillow")
    report = {"weights_sha256": WEIGHTS, "python": platform.python_version(),
              "packages": {name: version(name) for name in packages},
              "imgsz": 640, "device": "cpu", "audit_all": args.audit_all, "predictions": rows}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
