from __future__ import annotations
import importlib.util
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("scst_plan", ROOT / "scripts/create_analysis_plan.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def test_paired_metadata_detects_real_donor_and_condition(tmp_path):
    path = tmp_path / "samples.tsv"
    path.write_text("replicate\tlabel\tcell_type\nD1\tctrl\tMono\nD1\tstim\tMono\nD2\tctrl\tMono\nD2\tstim\tMono\n", encoding="utf-8")
    context = module.discover_context(tmp_path, [], str(path))
    record = context["metadata_tables"][0]
    assert record["repeated_donor_conditions"]
    assert record["observed_unique"]["donor"] == 2
    text = module.render_plan("pseudobulk差异分析", context, [], "differential", "R", None)
    assert "审核配对关系" in text
    assert "未找到满足条件" in text

def test_missing_design_is_not_invented(tmp_path):
    context = module.discover_context(tmp_path, ["missing.h5ad"], None)
    missing = module.unresolved_items("疾病差异", "differential", context)
    assert any("供体" in item for item in missing)
    assert any("条件" in item for item in missing)
    assert context["inputs"][0]["contents_inspected"] is False

def test_explicit_nonexistent_column_is_rejected(tmp_path):
    path = tmp_path / "metadata.csv"
    path.write_text("sample,condition\nS1,ctrl\n", encoding="utf-8")
    with pytest.raises(ValueError, match="does not exist"):
        module.inspect_metadata(path, {"donor": "fake_donor"})

def test_plan_revision_preserves_previous_file_and_bounds_output(tmp_path):
    first = module.write_plan(tmp_path, "QC", "first")
    second = module.write_plan(tmp_path, "QC", "second")
    assert first.read_text(encoding="utf-8") == "first"
    assert second.read_text(encoding="utf-8") == "second"
    assert second != first
    with pytest.raises(ValueError):
        module.write_plan(tmp_path, "QC", "outside", str(tmp_path.parent / "outside.md"))


def test_version_conflicts_remain_unresolved_in_plan(tmp_path):
    context = module.discover_context(tmp_path, [], None)
    candidate = {"unit_id": "v1", "local_code_path": "examples/core/pbmc3k.R", "requires_source_version_review": True,
                 "source_origins": [{"source_path": "old/source.R", "source_version": "old"}, {"source_path": "new/source.R", "source_version": "new"}]}
    text = module.render_plan("QC", context, [candidate], "qc", "R", None)
    assert "尚未选择适用版本" in text
    assert "old/source.R" in text and "new/source.R" in text
