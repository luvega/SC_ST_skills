from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("scst_query_test", ROOT / "scripts/query_code_library.py")
query = importlib.util.module_from_spec(spec)
spec.loader.exec_module(query)

def test_real_r_and_python_candidates_have_traceable_paths():
    index, scope = query.resolve_index(ROOT)
    before = hashlib.sha256(index.read_bytes()).hexdigest()
    for language in ("R", "python"):
        candidates = query.query_library("QC 质控", task="qc", language=language, root=ROOT)
        assert candidates
        for item in candidates:
            assert Path(item["local_code_path"]).is_absolute()
            assert Path(item["local_code_path"]).is_file()
            assert item["source_available"] == Path(item["source_path"]).exists()
            assert item["index_scope"] == scope
            assert item["language"] == language.lower()
            assert item["validation_status"]
    assert hashlib.sha256(index.read_bytes()).hexdigest() == before

def test_strict_unsupported_language_and_task_do_not_relax_filters():
    assert query.query_library("qc", language="unsupported-language", root=ROOT) == []
    assert query.query_library("qc", task="unsupported-task", root=ROOT) == []

def test_unrelated_project_gets_missing_design_plan_and_real_candidates(tmp_path):
    result = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts/create_analysis_plan.py"), "--project", str(tmp_path), "--goal", "供体配对 pseudobulk 差异分析", "--task", "pseudobulk", "--language", "R"], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", check=True)
    report = json.loads(result.stdout)
    assert report["analysis_executed"] is False
    assert report["candidates"] > 0
    output = Path(report["plan"])
    assert output.is_relative_to(tmp_path)
    text = output.read_text(encoding="utf-8")
    assert "缺少供体" in text and "缺少条件" in text
    assert "尚未执行" in text and "| scst-" in text

def test_no_match_plan_keeps_gap_and_does_not_generate_an_analysis_script(tmp_path):
    result = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts/create_analysis_plan.py"), "--project", str(tmp_path), "--goal", "unsupported-zebra-workflow-9381", "--task", "unsupported-task"], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", check=True)
    report = json.loads(result.stdout)
    assert report["candidates"] == 0
    assert "未找到满足条件" in Path(report["plan"]).read_text(encoding="utf-8")
    assert not list(tmp_path.rglob("*.py")) and not list(tmp_path.rglob("*.R"))
