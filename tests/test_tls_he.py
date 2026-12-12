import json
from pathlib import Path

import pytest

from examples.studies.tls_he_classify import classify, winner


SOURCE = Path(__file__).resolve().parents[1] / "examples/studies"


def test_published_scores_replay_with_early_gate():
    record = json.loads((SOURCE / "tls-he-validation.json").read_bytes())
    rows = record["classification"]["predictions"] + record["paired_crops"]
    for row, expected in zip(rows, ["S-TLS", "P-TLS", "E-TLS", "P-TLS", "P-TLS"], strict=True):
        calls = []

        def predict(step, image):
            calls.append(step)
            return row["step1"] if step == 1 else (row["step2"] or record["comparison_only"]["step2"])

        result = classify(Path(__file__), predict)
        assert result["stage"] == row["stage"] == expected
        assert calls == ([1] if expected == "E-TLS" else [1, 2])
        assert result["step2_used"] == (expected != "E-TLS")
        if expected == "E-TLS":
            assert result["step2"] is None
            audit = classify(Path(__file__), predict, audit_all=True)
            assert audit["step2_top"] == "Primary" and audit["stage"] == expected and not audit["step2_used"]


@pytest.mark.parametrize("first,second", [
    ({"Primary": 1.0}, None),
    ({"Secondary": 1.0}, None),
    ({"Immature": .5, "Mature": .5}, None),
    ({"Mature": 1.0}, {"Primary": .5, "Secondary": .5}),
])
def test_ambiguous_scores_need_review(first, second):
    def predict(step, image):
        if step == 2:
            assert second is not None
            return second
        return first

    row = classify(Path(__file__), predict)
    assert row["stage"] == "review" and not row["step2_used"]


def test_invalid_scores_rejected():
    for value in (float("nan"), .3, -1):
        with pytest.raises(ValueError):
            winner({"Immature": value, "Mature": .6})
