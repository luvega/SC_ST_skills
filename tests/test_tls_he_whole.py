"""Synthetic cases for branches the one annotated slide cannot exercise."""
import json
from pathlib import Path
import sys

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
pytest.importorskip("openslide")
STUDIES = Path(__file__).resolve().parents[1] / "examples/studies"
sys.path.insert(0, str(STUDIES))
try:
    from tls_he_whole import WEIGHTS, digest, fuse, match, regions, staged_rows, totals
finally:
    sys.path.pop(0)


def test_overlap_preserves_two_structures_and_rejects_missing_or_duplicated_tiles(tmp_path):
    tissue = np.ones((1024, 1792), np.uint8)
    windows = []
    for i, x in enumerate((0, 768), 1):
        scores = np.zeros((1024, 1024, 3), np.float32)
        scores[:, :, 0] = 1
        scores[100:300, 800-x:1000-x] = [0, 1, 0]
        scores[500:650, max(0, 730-x):min(1024, 1060-x)] = [0, 1, 0]
        scores[100, 800-x] = [.1, .9, 0] if i == 1 else [.3, .7, 0]
        path = tmp_path / f"window_{i:03d}.npy"
        np.save(path, scores)
        windows.append(dict(x=x, y=0, sha256=digest(path)))
    count, heat, tls, raw = fuse(tmp_path, {"windows": windows}, tissue)
    final = list(regions(tls, heat, tissue))
    assert len(raw) == 4
    assert sorted((x, y, high) for x, y, _, high in final) == [(730, 500, 49500), (800, 100, 39999)]
    assert count.min() == 1 and (count == 2).sum() == 256*1024
    assert heat[100, 800] < 210
    for bad in (windows[:1], windows + windows):
        with pytest.raises(ValueError):
            fuse(tmp_path, {"windows": bad}, tissue)


def test_one_reference_cannot_match_twice_and_mask_does_not_hide_misses():
    labels = np.array([[1, 1, 2, 2, 3, 0, 0, 0]], np.uint16)
    ref = np.array([[1, 1, 1, 1, 0, 0, 0, 0]], np.uint8)
    outside = np.array([[0, 0, 0, 0, 0, 1, 1, 1]], np.uint8)
    rows = [dict(id="A", pixels=2), dict(id="B", pixels=2), dict(id="C", pixels=1)]
    audit = match(rows, labels, 1-outside, [("merged", ref), ("miss", outside)])
    assert (audit["tp"], audit["fp"], audit["fn"]) == (1, 2, 1)
    assert audit["matches"] == {"A": "merged"} and audit["unmatched_predictions"] == ["B", "C"]
    assert audit["unmatched_references"] == ["miss"] and audit["references"][1]["outside_mask"] == 3


def test_negative_slide_and_review_denominators(tmp_path):
    assert staged_rows([], tmp_path, None) == []
    assert totals([], 1)["mature_fraction"] is None
    assert totals([dict(predicted_stage="review")], 1)["mature_fraction"] is None
    slide = totals([dict(predicted_stage=k) for k in ("P-TLS", "E-TLS", "review")], 2)
    assert slide["mature_fraction"] == .5 and slide["per_mm2"] == 1.5


def test_report_requires_one_gated_classification_of_each_exact_crop(tmp_path):
    data = json.loads((STUDIES / "tls-he-whole-validation.json").read_bytes())
    row, = data["classification"]["predictions"]
    path = tmp_path / row["image"]
    path.write_bytes(b"test crop")
    row["sha256"] = digest(path)
    candidates = [dict(id="TLS_001", crop=path.name, sha256=row["sha256"], level0_xywh=[12, 30, 20, 10])]
    stages = tmp_path / "stages.json"

    def run(predictions):
        stages.write_text(json.dumps(dict(predictions=predictions, weights_sha256=WEIGHTS, audit_all=False)))
        return staged_rows(candidates, tmp_path, stages)

    entry, = run([row])
    assert entry["predicted_stage"] == "P-TLS" and entry["review_status"] == "unreviewed"
    for bad in ([], [row, row], [dict(row, step2=None)], [dict(row, stage="S-TLS")]):
        with pytest.raises(ValueError):
            run(bad)
    path.write_bytes(b"changed")
    with pytest.raises(ValueError):
        run([row])
