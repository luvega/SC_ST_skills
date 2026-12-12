"""Exercise the skill directory link from an unrelated research project."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
ENTRY = Path("scripts/scst.py")


@pytest.fixture
def launcher(tmp_path):
    link = tmp_path / "技能目录" / "scst"
    link.parent.mkdir()
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(ROOT / "scst"), str(link))
    else:
        link.symlink_to(ROOT / "scst", target_is_directory=True)
    try:
        yield link / ENTRY
    finally:
        if sys.platform == "win32":
            link.rmdir()
        else:
            link.unlink()


def run(launcher, project, *args, check=True):
    return subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(launcher), *args],
        cwd=project, encoding="utf-8", capture_output=True, check=check,
    )


def test_linked_skill_uses_central_index_and_project_working_directory(launcher, tmp_path):
    project = tmp_path / "研究 项目"
    project.mkdir()
    query = run(launcher, project, "query", "--query", "scst-core-pseudobulk-r", "--json")
    row, = json.loads(query.stdout)["candidates"]
    assert row["unit_id"] == "scst-core-pseudobulk-r"
    assert Path(row["local_code_path"]).is_relative_to(ROOT)
    assert not list(project.iterdir())

    report = run(launcher, project, "plan", "--goal", "供体配对 pseudobulk", "--language", "R")
    result = json.loads(report.stdout)
    assert result["analysis_executed"] is False
    draft = Path(result["plan"])
    assert draft.parent == project.resolve() / "docs/analysis_plans"
    assert "供体配对 pseudobulk" in draft.read_text(encoding="utf-8")


def test_missing_index_keeps_recovery_message_and_creates_nothing(launcher, tmp_path):
    project = tmp_path / "unrelated"
    project.mkdir()
    error = run(launcher, project, "query", "--root", ".", "--query", "QC", check=False)
    assert error.returncode == 2
    assert "public_code_units.jsonl" in error.stderr and "恢复" in error.stderr
    assert not list(project.iterdir())


def test_checking_coverage_does_not_choose_an_endpoint(launcher, tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,sample_id,condition,cell_type\nA,a,pre,CD8\nA,b,post,CD8\n"
        "B,c,pre,CD8\nB,d,post,CD8\n")
    args = ("--goal", "先看 CD8 在两组的供体覆盖", "--metadata", "samples.csv",
            "--target-cell-type", "CD8", "--contrast", "pre", "post")
    result = run(launcher, tmp_path, "plan", "--check-design", *args)
    report = json.loads(result.stdout)
    assert report["design_coverage"]["complete_pairs"] == 2
    assert report["endpoint_unknown"] and report["design_status"] == "unknown"
    assert not (tmp_path / "docs").exists()
    draft = json.loads(run(launcher, tmp_path, "plan", *args).stdout)
    assert draft["endpoint_unknown"] and draft["candidates"] == 0
    assert "pseudobulk" not in Path(draft["plan"]).read_text(encoding="utf-8")


def test_check_separates_all_visits_from_matched_donors(launcher, tmp_path):
    table = tmp_path / "随访 明细.csv"
    table.write_text("patient,sample_id,condition,DC,immune\n"
                     "A,a,pre,0,12\nB,b,pre,1,8\nC,c,pre,1,9\n"
                     "B,d,post,0,10\nA,e,post,2,7\nC,f,post,0,0\nD,g,post,0,5\n")
    args = ("plan", "--task", "sample-detection", "--goal", "比较样本检出率", "--metadata", table.name,
            "--target-cell-type", "DC", "--contrast", "pre", "post", "--count-col", "DC", "--denominator-col", "immune")
    before = table.read_bytes()
    result = json.loads(run(launcher, tmp_path, *args, "--check-design").stdout)
    assert not result["analysis_executed"] and not (tmp_path / "docs").exists()
    assert table.read_bytes() == before and result["design_status"] == "partial-pairing"
    cov = result["design_coverage"]
    assert cov["samples_by_condition"] == {"pre": 3, "post": 3}
    assert cov["detected_by_condition"] == {"pre": 2, "post": 1}
    assert cov["complete_pairs"] == cov["detection_changes"] == 2
    assert cov["paired_detected_by_condition"] == {"pre": 1, "post": 1}
    draft = json.loads(run(launcher, tmp_path, *args).stdout)
    text = Path(draft["plan"]).read_text(encoding="utf-8")
    assert draft["design_coverage"] == cov
    assert "pre 2/3" in text and "pre 1/2" in text and "post 1/2" in text


def test_xenium_plan_explains_the_same_handoff_as_query(launcher, tmp_path):
    goal = "Xenium QC"
    query = run(launcher, tmp_path, "query", "--query", goal, "--language", "Python", "--json")
    row = json.loads(query.stdout)["candidates"][0]
    plan = run(launcher, tmp_path, "plan", "--goal", goal, "--language", "Python")
    draft = Path(json.loads(plan.stdout)["plan"]).read_text(encoding="utf-8")
    assert row["unit_id"] in draft and "control_codeword_counts" in draft
    assert "JSON" in draft and "negative_controls_fraction_of_exported_total" in draft
    assert "nucleus_count" in draft and "可选" in draft and "原始细胞表" in draft
    for key in ("input", "output", "next"):
        assert row["handoff"][key] and row["handoff"][key] in draft


def test_fixed_paired_script_does_not_prescribe_pairing_to_independent_donors(launcher, tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,sample_id,condition,cell_type\nA,a,ref,T\nB,b,ref,T\nC,c,case,T\nD,d,case,T\n")
    res = run(launcher, tmp_path, "plan", "--goal", "pseudobulk", "--language", "Python",
              "--metadata", "samples.csv", "--target-cell-type", "T", "--contrast", "ref", "case")
    report = json.loads(res.stdout)
    text = Path(report["plan"]).read_text(encoding="utf-8")
    assert report["design_status"] == "unpaired" and "pseudobulk_counts.mtx" in text
    assert "不能照搬配对模型" in text and "stim 相对 ctrl" not in text


def test_detached_launcher_reports_missing_script(tmp_path):
    detached = tmp_path / "scst" / ENTRY
    detached.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / "scst" / ENTRY, detached)
    error = run(detached, tmp_path, "plan", "--goal", "质控", check=False)
    assert error.returncode == 2
    assert "create_analysis_plan.py" in error.stderr and "重新联接" in error.stderr
    assert not (tmp_path / "docs").exists()
