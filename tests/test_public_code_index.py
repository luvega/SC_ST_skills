from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


exporter = load("public_index_export", "scripts/maintenance/export_public_code_index.py")
query = load("public_index_query", "scripts/query_code_library.py")


def test_export_preserves_ids_but_excludes_source_excerpts_and_unknown_fields():
    row = {"unit_id": "code-123", "source_title": "Official title", "tasks": ["qc"],
           "code_preview": "private source code", "context": "private source prose",
           "source_context": {"before": "private"}, "future_raw_text_field": "private",
           "source_origins": [{"source_version": "v1", "context": "private"}]}
    public = exporter.public_row(row)
    assert public["unit_id"] == "code-123" and public["tasks"] == ["qc"]
    assert "private" not in json.dumps(public)
    assert public["source_origins"] == [{"source_version": "v1"}]
    assert public["source_payload_distributed"] is False


def test_export_check_detects_changed_metadata_without_writing(tmp_path):
    source = tmp_path / exporter.SOURCE
    source.parent.mkdir(parents=True)
    source.write_text(json.dumps({"unit_id": "code-123"}) + "\n", encoding="utf-8")
    assert exporter.export_index(tmp_path)["records"] == 1
    assert exporter.export_index(tmp_path, check=True)["mode"] == "check"
    public = tmp_path / exporter.TARGET
    public.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="does not match"):
        exporter.export_index(tmp_path, check=True)
    assert public.read_text(encoding="utf-8") == "changed"


def test_complete_local_index_takes_priority_over_public_metadata(tmp_path):
    for relative in (query.PRIVATE_INDEX, query.PUBLIC_INDEX):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
    assert query.resolve_index(tmp_path) == (tmp_path / query.PRIVATE_INDEX, "complete-local")


def test_public_checkout_returns_available_code_and_does_not_claim_local_evidence(tmp_path):
    rows = [{"unit_id": "code-local-only", "canonical_unit_id": "code-local-only", "language": "r",
             "tasks": ["qc"], "source_path": "private/source.md", "local_code_path": "private/code.R"},
            {"unit_id": "scst-core-pbmc-r", "language": "r", "tasks": ["qc"],
             "source_path": "examples/core/pbmc3k.R", "local_code_path": "examples/core/pbmc3k.R",
             "case_id": "scst-core-pbmc-r", "validation_status": "smoke-tested-fixed-input",
             "status": "smoke-tested-fixed-input", "source_version": "recorded-hash"}]
    public = tmp_path / query.PUBLIC_INDEX
    public.parent.mkdir(parents=True)
    public.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    script = tmp_path / "examples/core/pbmc3k.R"
    script.parent.mkdir(parents=True)
    script.write_text("# selected SCST script", encoding="utf-8")
    result = query.query_library("qc", language="R", root=tmp_path)
    assert [row["unit_id"] for row in result] == ["scst-core-pbmc-r"]
    assert result[0]["index_scope"] == "public-metadata"
    assert result[0]["validation_status"] == "validation-evidence-stale"
    assert result[0]["code_available"] is True


def test_missing_both_indices_reports_failure_instead_of_an_empty_library(tmp_path):
    with pytest.raises(FileNotFoundError, match="index unavailable"):
        query.query_library("qc", root=tmp_path)
