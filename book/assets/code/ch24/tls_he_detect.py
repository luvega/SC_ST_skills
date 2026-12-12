"""Run the HookNet-TLS network on one preselected, annotated TCGA H&E window.

Python 3.11, tensorflow==2.15.1, numpy==1.26.4, openslide-python==1.4.7,
openslide-bin==4.0.1.2, opencv-python-headless==4.10.0.84, pillow==13.0.0.
python tls_he_detect.py --inputs detector --download --outdir primary
Remove --download for offline replay. Inputs include two pinned upstream Python
modules. They are checked before import. Outputs include a masked 40x crop.
"""
import argparse
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from xml.etree import ElementTree
from zipfile import ZipFile

import cv2
import numpy as np
import openslide
from PIL import Image


SLIDE = "TCGA-56-8628-01Z-00-DX1"
MODEL = "https://raw.githubusercontent.com/DIAGNijmegen/pathology-hooknet/3f2a28a4e91c7d4e70502ee11a50fb10c798ef65/hooknet"
SOURCES = {
    f"{SLIDE}.svs": ("https://api.gdc.cancer.gov/data/f8127af7-a598-48bf-94f7-f7d395ba0b52",
                     "2ea522c30e2eabbd868023e601a01b8025db0b7a5732ee2b2faa832c459295e7"),
    "weights.h5": ("https://zenodo.org/records/10614942/files/weights.h5",
                   "1c1344bb8bd74e948bf1996f38467bed93db371f88c5190fc5466da4457fd042"),
    "data.zip": ("https://zenodo.org/records/10614928/files/data.zip",
                 "73724fcdf7d4ae554213fd33b864dc37da98988ad937de1c3d0cbc45bb1c6da1"),
    "tensorflowmodel.py": (f"{MODEL}/models/tensorflowmodel.py",
                           "e9977e2fc33a19a7b8a5a8fc7e115477f89317a2d676276929d11bbb9a9d38e7"),
    "utils.py": (f"{MODEL}/utils.py",
                 "593c5ce1b1467ca5081cb2c8c04152371aeac3a05139479ef9961cc80eb6da37"),
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def check_inputs(folder, download):
    folder.mkdir(parents=True, exist_ok=True)
    for name, (url, expected) in SOURCES.items():
        path = folder / name
        if download and not path.exists():
            with TemporaryDirectory(dir=folder) as temp:
                part = Path(temp) / name
                with urlopen(url, timeout=120) as response, part.open("wb") as stream:
                    copyfileobj(response, stream)
                if digest(part) != expected:
                    raise ValueError(f"Unexpected download for {name}")
                part.rename(path)
        if digest(path) != expected:
            raise ValueError(f"Unexpected SHA-256 for {path}")


def predict(folder, views):
    from tensorflow.keras.layers import LeakyReLU

    # TF 2.15 moved Tensor out of ops. Change only that type import in a scratch copy.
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
        model = HookNet(input_shape=[[1244, 1244, 3]] * 2, hook_indices=[2, 4], n_classes=3,
                        batch_norm=True, n_filters=32, activation=LeakyReLU(alpha=0.1),
                        model_weights=str(folder / "weights.h5"))
        scores = model.predict_on_batch(views, argmax=False)
    if scores.shape != (1, 1030, 1030, 3) or not np.allclose(scores.sum(-1), 1, atol=1e-5):
        raise ValueError("Unexpected HookNet output")
    return scores[0, 3:-3, 3:-3]


def masked_crop(mask, native, origin, destination):
    """Map a binary 0.504 µm mask back to the native 0.252 µm bounding rectangle."""
    x, y, w, h = cv2.boundingRect(mask)
    enlarged = cv2.resize(mask, (2048, 2048), interpolation=cv2.INTER_NEAREST)
    crop = cv2.bitwise_and(native, native, mask=enlarged)[2*y:2*(y+h), 2*x:2*(x+w)]
    Image.fromarray(crop).save(destination)
    return {"crop": destination.name,
            "touches_edge": x == 0 or y == 0 or x+w == 1024 or y+h == 1024,
            "level0_xywh": [int(origin[0])+2*x, int(origin[1])+2*y, 2*w, 2*h]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--outdir", required=True, type=Path)
    args = parser.parse_args()
    if args.outdir.exists():
        parser.error("Use a new output directory")
    check_inputs(args.inputs, args.download)
    # Fixed level-0 annotation bounding-box center. The network sees only RGB.
    center = np.array([10830, 12638])
    origin = center - 1024
    with openslide.OpenSlide(args.inputs / f"{SLIDE}.svs") as slide:
        mpp = float(slide.properties["openslide.mpp-x"])
        spacings = []
        views = []
        for level in (0, 1):
            scale = slide.level_downsamples[level]
            start = tuple(center - round(1244 * scale))
            field = slide.read_region(start, level, (2488, 2488))
            rgb = Image.new("RGB", field.size, "white")
            rgb.paste(field, mask=field.getchannel("A"))
            views.append(np.asarray(rgb.resize((1244, 1244), Image.Resampling.LANCZOS))[None])
            spacings.append(mpp * scale * 2)
        native = np.asarray(slide.read_region(tuple(origin), 0, (2048, 2048)).convert("RGB"))

    scores = predict(args.inputs, views)
    heat = (scores[:, :, 1] * 255).astype(np.uint8)
    tls = (scores.argmax(-1) == 1).astype(np.uint8)
    contours, _ = cv2.findContours(tls, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    predicted = np.zeros_like(tls)
    candidates = []
    args.outdir.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=args.outdir.parent) as temp:
        out = Path(temp) / "result"
        out.mkdir()
        for contour in contours:
            mask = cv2.fillPoly(np.zeros_like(tls), [contour], 255)
            high = np.count_nonzero((mask > 0) & (heat >= 210))
            if high < 147 ** 2:
                continue
            predicted |= mask
            name = f"candidate_{len(candidates)+1:03d}.png"
            candidate = masked_crop(mask, native, origin, out / name)
            candidates.append({**candidate, "high_confidence_pixels": high})

        with ZipFile(args.inputs / "data.zip") as archive:
            xml = ElementTree.fromstring(archive.read(f"data/annotations_svs_spacings/{SLIDE}.xml"))
        annotation, = xml.findall("./Annotations/Annotation[@PartOfGroup='tls']")
        xy = [[float(pt.get("X")), float(pt.get("Y"))] for pt in annotation.findall("Coordinates/Coordinate")]
        polygon = np.rint((np.array(xy) - origin) / 2).astype(np.int32)
        reference = cv2.fillPoly(np.zeros_like(tls), [polygon], 255)
        reference_crop = masked_crop(reference, native, origin, out / "reference_crop.png")
        for name, image in (("target", views[0][0]), ("context", views[1][0]),
                            ("probability", heat), ("reference", reference), ("predicted", predicted)):
            Image.fromarray(image).save(out / f"{name}.png")
        both = np.count_nonzero(predicted & reference)
        union = np.count_nonzero(predicted | reference)
        summary = {
            "scope": "One annotation-guided crop, not a blind WSI evaluation. No maturity ground truth.",
            "slide": SLIDE, "center_xy": center.tolist(), "core_level0_xywh": [*origin.tolist(), 2048, 2048],
            "level0_mpp": mpp, "model_input_mpp": spacings, "input_shape": [1244, 1244, 3],
            "geometry": "Input RGB, white alpha padding. Center 1024x1024 of 1030x1030. No WSI tissue mask.",
            "rule": "External contours of TLS argmax, filled. Retain >=147^2 pixels with floor(255*p_TLS)>=210.",
            "candidates": candidates, "reference_crop": reference_crop, "raw_tls_pixels": int(tls.sum()),
            "predicted_pixels": np.count_nonzero(predicted), "reference_pixels": np.count_nonzero(reference),
            "intersection_pixels": both, "union_pixels": union, "iou": both/union,
            "inputs": {k: {"url": url, "sha256": sha} for k, (url, sha) in SOURCES.items()},
            "versions": {pkg: version(pkg) for pkg in ("tensorflow", "numpy", "openslide-python", "pillow")},
            "opencv": cv2.__version__, "openslide": openslide.__library_version__,
            "script_sha256": digest(Path(__file__)), "outputs": {p.name: digest(p) for p in sorted(out.glob("*.png"))},
        }
        (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
        out.rename(args.outdir)
    print(json.dumps(candidates))


if __name__ == "__main__":
    main()
