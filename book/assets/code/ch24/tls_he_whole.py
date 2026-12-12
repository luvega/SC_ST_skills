"""Merge fixed TCGA LUSC window probabilities, then audit the staged candidates.

Run 'merge' before tls_he_classify.py and 'report' after. See tls-he-whole.md.
Both commands use the detector environment. Only report reads the XML.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

import cv2
import numpy as np
import openslide
from PIL import Image

from tls_he_classify import WEIGHTS, classify
from tls_he_detect import SLIDE, SOURCES, digest
from tls_he_scan import SIZE, STRIDE, positions, read_rgb


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8")


def raster(path):
    return cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_UNCHANGED)


def regions(tls, heat, tissue):
    contours, _ = cv2.findContours(tls, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        area = np.s_[y:y+h, x:x+w]
        mask = cv2.fillPoly(np.zeros((h, w), np.uint8), [contour], 1, offset=(-x, -y))
        mask &= tissue[area]
        high = np.count_nonzero(mask & (heat[area] >= 210))
        if high >= 147**2:
            yield x, y, mask, high


def fuse(scan, info, tissue):
    height, width = tissue.shape
    sums = np.zeros((height, width, 3), np.float32)
    count = np.zeros_like(tissue)
    raw = []
    expected = [(x, y) for y in positions(height) for x in positions(width)
                if tissue[y:y+SIZE, x:x+SIZE].any()]
    if [(t["x"], t["y"]) for t in info["windows"]] != expected:
        raise ValueError("Missing, duplicated or displaced windows")
    for i, (x, y) in enumerate(expected, 1):
        tile = scan / f"window_{i:03d}.npy"
        if digest(tile) != info["windows"][i-1]["sha256"]:
            raise ValueError(f"Changed tile {i}")
        scores = np.load(tile, allow_pickle=False)
        if scores.shape != (SIZE, SIZE, 3) or not np.isfinite(scores).all():
            raise ValueError(f"Invalid scores {i}")
        area = np.s_[y:y+SIZE, x:x+SIZE]
        sums[area] += scores
        count[area] += 1
        keep = (scores.argmax(-1) == 1).astype(np.uint8) & tissue[area]
        heat = (255 * scores[:, :, 1]).astype(np.uint8)
        for dx, dy, mask, high in regions(keep, heat, tissue[area]):
            raw.append((i, x+dx, y+dy, mask, high))
    if (tissue & (count == 0)).any():
        raise ValueError("Tissue left unscanned")
    sums /= np.maximum(count, 1)[:, :, None]
    tls = (sums.argmax(-1) == 1).astype(np.uint8) & tissue
    return count, (255 * sums[:, :, 1]).astype(np.uint8), tls, raw


def merge(inputs, scan, out):
    info = json.loads((scan / "scan.json").read_bytes())
    path = inputs / f"{SLIDE}.svs"
    if (info["slide"] != SLIDE or digest(path) != SOURCES[path.name][1] or info["grid_mpp"] != 0.504
            or info["inputs"] != {k: sha for k, (_, sha) in SOURCES.items() if k != "data.zip"}
            or digest(scan / "tissue.png") != info["mask_sha256"]
            or info["stride"] != STRIDE or info["size"] != SIZE):
        raise ValueError("Slide, mask or geometry mismatch")
    tissue = raster(scan / "tissue.png") // 255
    if tissue.shape != (7816, 16307) or not tissue.any() or int(tissue.sum()) != info["tissue_px"]:
        raise ValueError("Invalid scan mask")
    count, heat, tls, raw = fuse(scan, info, tissue)
    labels = np.zeros(tissue.shape, np.uint16)
    rows = []
    with openslide.OpenSlide(path) as slide:
        if tuple(2*n for n in tissue.shape[::-1]) != slide.dimensions:
            raise ValueError("Mask does not match level 0")
        for i, (x, y, mask, high) in enumerate(regions(tls, heat, tissue), 1):
            h, w = mask.shape
            area = np.s_[y:y+h, x:x+w]
            if (labels[area][mask > 0] != 0).any():
                raise ValueError("Duplicate pixels after merging")
            labels[area][mask > 0] = i
            crop = out / f"TLS_{i:03d}.png"
            native = read_rgb(slide, (2*x, 2*y), 0, (2*w, 2*h))
            roi = cv2.resize(mask, native.size, interpolation=cv2.INTER_NEAREST)
            Image.fromarray(np.asarray(native) * roi[:, :, None]).save(crop)
            rows.append({"id": crop.stem, "crop": crop.name, "sha256": digest(crop),
                         "level0_xywh": [2*x, 2*y, 2*w, 2*h], "pixels": int(mask.sum()),
                         "high_pixels": high, "overlap_pixels": int(np.count_nonzero(mask & (count[area] > 1)))})
    links = []
    for win, x, y, mask, high in raw:
        h, w = mask.shape
        ids, pixels = np.unique(labels[y:y+h, x:x+w][mask > 0], return_counts=True)
        shared = {rows[k-1]["id"]: int(n) for k, n in zip(ids, pixels) if k}
        links.append({"window": win, "grid_xywh": [x, y, w, h], "high_pixels": high, "shared_pixels": shared})
    for name, image in (("labels", labels), ("coverage", count), ("heat", heat)):
        Image.fromarray(image).save(out / f"{name}.png")
    hist = np.bincount(count[tissue > 0]).tolist()
    result = {"slide": SLIDE, "scan_sha256": digest(scan / "scan.json"), "mask_sha256": info["mask_sha256"],
              "grid_mpp": info["grid_mpp"], "tissue_pixels": sum(hist), "coverage_histogram": hist,
              "tissue_mm2": sum(hist) * (info["grid_mpp"]/1000)**2, "windows": len(info["windows"]),
              "labels_sha256": digest(out / "labels.png"), "local_detections": links, "candidates": rows}
    save(out / "detections.json", result)
    print(f"{len(links)} window detections; {len(rows)} whole-slide candidates")


def annotations(inputs, shape):
    path = inputs / "data.zip"
    if digest(path) != SOURCES[path.name][1]:
        raise ValueError("Unexpected annotation archive")
    with ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read(f"data/annotations_svs_spacings/{SLIDE}.xml"))
    for ann in root.findall("./Annotations/Annotation[@PartOfGroup='tls']"):
        coords = [(float(c.get("X")), float(c.get("Y"))) for c in ann.findall("Coordinates/Coordinate")]
        points = np.rint(np.asarray(coords)/2).astype(np.int32)
        yield ann.get("Name"), cv2.fillPoly(np.zeros(shape, np.uint8), [points], 1)


def match(detections, labels, tissue, references):
    pairs, refs = [], []
    for name, mask in references:
        n = int(mask.sum())
        refs.append({"name": name, "pixels": n, "outside_mask": int(n - (mask & tissue).sum())})
        shared = np.bincount(labels[mask > 0], minlength=len(detections)+1)
        for i, d in enumerate(detections, 1):
            both = int(shared[i])
            union = n + d["pixels"] - both
            pairs.append({"id": d["id"], "reference": name, "intersection": both,
                          "union": union, "iou": both / union, "reference_coverage": both / n})
    matched, used = {}, set()
    for pair in sorted(pairs, key=lambda p: -p["iou"]):
        if pair["iou"] >= 0.5 and pair["id"] not in matched and pair["reference"] not in used:
            matched[pair["id"]] = pair["reference"]
            used.add(pair["reference"])
    fp = [d["id"] for d in detections if d["id"] not in matched]
    fn = [r["name"] for r in refs if r["name"] not in used]
    return {"references": refs, "pairs": pairs, "matches": matched, "unmatched_predictions": fp,
            "unmatched_references": fn, "tp": len(matched), "fp": len(fp), "fn": len(fn)}


def staged_rows(candidates, folder, stages):
    if not candidates and not stages:
        return []
    if not stages:
        raise ValueError("Missing stage scores")
    data = json.loads(stages.read_bytes())
    results = {p["image"]: p for p in data["predictions"]}
    if (data["weights_sha256"] != WEIGHTS or data["audit_all"] or len(results) != len(data["predictions"])
            or set(results) != {c["crop"] for c in candidates}):
        raise ValueError("Check weights, gate and candidate IDs")
    rows = []
    for c in candidates:
        image = folder / c["crop"]
        p = results[image.name]
        if (c["sha256"] != p["sha256"] or set(p["step1"]) != {"Immature", "Mature", "Primary", "Secondary"}
                or (p["step2"] is not None and set(p["step2"]) != {"Primary", "Secondary"})
                or (p["step1_top"] == "Mature") != (p["step2"] is not None)
                or classify(image, lambda step, _: p[f"step{step}"]) != p):
            raise ValueError(f"Crop or stage gate mismatch for {image.name}")
        rows.append({"slide": SLIDE, "TLS_ID": c["id"], **dict(zip(("x", "y", "w", "h"), c["level0_xywh"])),
                     "step1": p["step1_top"], "mature_score": p["step1"]["Mature"],
                     "step2": p["step2_top"], "primary_score": (p["step2"] or {}).get("Primary"),
                     "secondary_score": (p["step2"] or {}).get("Secondary"), "predicted_stage": p["stage"],
                     "reviewed_stage": "", "review_status": "unreviewed"})
    return rows


def totals(rows, area):
    counts = Counter(r["predicted_stage"] for r in rows)
    decided = len(rows) - counts["review"]
    mature = counts["P-TLS"] + counts["S-TLS"]
    return {"slide": SLIDE, "tissue_mm2": area, "candidates": len(rows), "per_mm2": len(rows)/area,
            **{key: counts[key] for key in ("E-TLS", "P-TLS", "S-TLS", "review")},
            "decided": decided, "mature_fraction": mature / decided if decided else None}


def report(inputs, scan, merged, stages, out):
    d = json.loads((merged / "detections.json").read_bytes())
    if (d["slide"] != SLIDE or digest(scan / "scan.json") != d["scan_sha256"]
            or digest(scan / "tissue.png") != d["mask_sha256"]
            or digest(merged / "labels.png") != d["labels_sha256"]):
        raise ValueError("Mismatch between scan and merged masks")
    rows = staged_rows(d["candidates"], merged, stages)
    summary = totals(rows, d["tissue_mm2"])
    labels = raster(merged / "labels.png")
    tissue = raster(scan / "tissue.png") // 255
    if np.bincount(labels.ravel())[1:].tolist() != [c["pixels"] for c in d["candidates"]]:
        raise ValueError("Structure IDs and areas disagree")
    references = list(annotations(inputs, labels.shape))
    for i, (_, mask) in enumerate(references, 1):
        Image.fromarray(mask * 255).save(out / f"reference_{i:03d}.png")
    audit = match(d["candidates"], labels, tissue, references)
    for row in rows:
        row["matched_reference"] = audit["matches"].get(row["TLS_ID"])
        row["best_iou"] = max((p["iou"] for p in audit["pairs"] if p["id"] == row["TLS_ID"]), default=None)
    columns = ("slide", "TLS_ID", "x", "y", "w", "h", "step1", "mature_score", "step2", "primary_score",
               "secondary_score", "predicted_stage", "reviewed_stage", "review_status", "matched_reference", "best_iou")
    for name, fields, records in (("structures", columns, rows), ("slide", summary.keys(), [summary])):
        with (out / f"{name}.csv").open("w", encoding="utf8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(records)
    save(out / "audit.json", {"slide": summary, **audit})
    print(json.dumps({"slide": summary, "matched": audit["matches"], "fp": audit["fp"], "fn": audit["fn"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("merge", "report"))
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--scan", required=True, type=Path)
    parser.add_argument("--merged", type=Path)
    parser.add_argument("--stages", type=Path)
    parser.add_argument("--outdir", required=True, type=Path)
    args = parser.parse_args()
    if args.outdir.exists() or (args.action == "report") != bool(args.merged):
        parser.error("Use a new output directory. Supply --merged for report only")
    args.outdir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.outdir.parent) as temp:
        dest = Path(temp) / "result"
        dest.mkdir()
        if args.action == "merge":
            merge(args.inputs, args.scan, dest)
        else:
            report(args.inputs, args.scan, args.merged, args.stages, dest)
        dest.rename(args.outdir)
