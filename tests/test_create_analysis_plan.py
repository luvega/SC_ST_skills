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


def test_plan_respects_missing_inputs_and_hard_constraints(tmp_path):
    context = module.discover_context(tmp_path, [], None)
    for goal, language, platform, required, excluded in [
        ("H&E TLS 整片检测", "R", None, "暂不安排图像推断", "tls_he_scan.py"),
        ("H&E TLS 整片检测", "Python", "Visium HD", "是否另有 H&E", "tls_he_whole.py"),
        ("配对比较 T 细胞比例", "R", None, "百分点", "基因计数"),
        ("没有 spliced 和 unspliced，想做 velocity", "Python", None, "无法据此估计", "先拟合"),
        ("只有 FASTQ，后续想质控", None, None, "条形码", "尚未指定表达对象"),
    ]:
        draft = module.render_plan(goal, context, [], None, language, platform)
        assert required in draft and excluded not in draft


def test_composition_direction_uses_explicit_reference(tmp_path):
    context = module.discover_context(tmp_path, [], None)
    draft = module.render_plan("占比变化", context, [], "composition", "R", None,
                               design={"target": "Mono", "contrast": ("post", "pre")})
    assert "pre 减 post" in draft and "Mono" in draft and "分母" in draft


def test_table_summary_does_not_require_redetection_when_slides_exist(tmp_path):
    context = module.discover_context(tmp_path, [], None)
    draft = module.render_plan("HE 全切片还在，已标好 TLS 分期。只想按患者汇总成熟占比",
                               context, [], None, None, None)
    assert "tls-table" in draft and "患者有明确分期的结构总数" in draft
    assert "无需重新检测" in draft and "tls_he_scan" not in draft
