import json
from pathlib import Path
import subprocess
import sys

from scripts.query_code_library import search_library


ROOT = Path(__file__).resolve().parents[1]


def test_teaching_and_core_ids_resolve_without_promoting_history_to_current_run():
    chapters = json.loads((ROOT / "references/scst_chapters.json").read_text(encoding="utf-8"))
    cases = [case for chapter in chapters for case in chapter.get("teaching_case_ids", [])]
    assert len(cases) == len(set(cases)) == 6
    for case in cases:
        result = search_library(case, root=ROOT)["candidates"]
        assert [item["unit_id"] for item in result] == [case]
        item = result[0]
        assert Path(item["local_code_path"]).is_file()
        assert item["evidence_status"] == "historical-only"
        assert item["historical_validation_status"] == "smoke-tested-fixed-input"
        assert item["validation_status"] != "smoke-tested-fixed-input"
        if case == "scst-ch06-normalization-r":
            assert "convergence not established" in item["validation_method_reviews"]["R SCTransform"]
    assert not search_library("scst-ch17-visium-python", platform="Visium HD", root=ROOT)["candidates"]
    assert not search_library("scst-ch17-visium-python", language="r", root=ROOT)["candidates"]
    assert not search_library("scst-ch17-visium-missing", root=ROOT)["candidates"]
    assert search_library("scst-core-visium-python", root=ROOT)["candidates"][0]["unit_id"] == "scst-core-visium-python"
    hvg = search_library("PBMC 高变基因", language="R", root=ROOT)["candidates"]
    assert "scst-ch06-normalization-r" in {row["unit_id"] for row in hvg}


def test_public_gap_includes_documentation_but_no_substitute_code(tmp_path):
    index = tmp_path / "materials/markdown/code_library/public_code_units.jsonl"
    index.parent.mkdir(parents=True)
    index.write_text(json.dumps({
        "unit_id": "source-xenium", "tasks": ["spatial-qc"], "language": "python", "platform": ["Xenium"],
        "source_origins": [{"source_title": "OSTA", "source_url": "https://lmweber.org/OSTA/"}]
    }) + "\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-X", "utf8", str(ROOT / "scripts/query_code_library.py"),
         "--root", str(tmp_path), "--query", "Xenium QC", "--language", "python", "--json"],
        cwd=tmp_path, encoding="utf-8", capture_output=True, check=True,
    )
    payload = json.loads(result.stdout)
    assert payload["index_scope"] == "public-metadata" and payload["count"] == 0
    assert not payload["candidates"] and payload["gap_reason"] == "source-only"
    assert {hint["kind"] for hint in payload["source_hints"]} == {"documentation", "source-only"}
    assert all(hint["url"].startswith("https://") for hint in payload["source_hints"])
