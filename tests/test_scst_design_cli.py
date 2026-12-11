"""Exercise design decisions at the cross-project planning entry point."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest


PLANNER = Path(__file__).resolve().parents[1] / "scripts/create_analysis_plan.py"


def plan(project, *args, task="pseudobulk", goal="compare conditions"):
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-X", "utf8", str(PLANNER),
         "--goal", goal, "--limit", "1", *(["--task", task] if task else []), *args],
        cwd=project, encoding="utf-8", capture_output=True, check=True,
    )
    outcome = json.loads(result.stdout)
    assert outcome["analysis_executed"] is False
    return outcome, Path(outcome["plan"]).read_text(encoding="utf-8")


@pytest.mark.parametrize(("rows", "status", "pair_line", "diagnostic"), [
    ("D1,ctrl,A,Mono\nD1,stim,B,Mono\nD2,ctrl,C,Mono\nD2,stim,D,Mono\n",
     "paired", "完整配对供体数：2", "核实同一供体的配对关系"),
    ("D1,ctrl,A,Mono\nD2,ctrl,B,Mono\nD3,stim,C,Mono\nD4,stim,D,Mono\n",
     "unpaired", "完整配对供体数：0", "按独立供体"),
    ("D1,ctrl,A,Mono\nD1,stim,B,Mono\nD2,ctrl,C,Mono\nD3,stim,D,Mono\n",
     "partial-pairing", "完整配对供体数：1", "不完整配对"),
    ("D1,ctrl,A,Mono\nD1,stim,B,T\nD2,ctrl,C,Mono\nD2,stim,D,T\n",
     "blocked", "完整配对供体数：0", "目标细胞类型在对比条件中缺失"),
    ("D1,ctrl,A,Mono\nD1,ctrl ,B,Mono\n",
     "blocked", "完整配对供体数：0", "目标细胞类型在对比条件中缺失"),
    ("", "blocked", "完整配对供体数：0", "样本表没有数据行"),
])
def test_design_check_uses_target_and_contrast(tmp_path, rows, status, pair_line, diagnostic):
    table = tmp_path / "samples.csv"
    table.write_text("donor,condition,sample_id,cell_type\n" + rows, encoding="utf-8")
    outcome, draft = plan(tmp_path, "--metadata", table.name,
                          "--target-cell-type", "Mono", "--contrast", "ctrl", "stim")
    assert outcome["design_status"] == status
    assert outcome["design_coverage"]["target_cell_type"] == "Mono"
    assert pair_line in draft and diagnostic in draft
    assert "主候选为" not in draft


@pytest.mark.parametrize(("rows", "diagnostic"), [
    ("D1,ctrl,A,Mono,X\nD1,stim,A,Mono,X\nD2,ctrl,B,Mono,X\nD2,stim,C,Mono,X\n",
     "样本 ID 对应多个供体、条件或批次"),
    ("D1,ctrl,A,Mono,X\nD1,stim,B,Mono,Y\nD2,ctrl,C,Mono,X\nD2,stim,D,Mono,Y\n",
     "条件与批次完全混杂"),
])
def test_inconsistent_sample_or_confounded_batch_blocks_plan(tmp_path, rows, diagnostic):
    table = tmp_path / "samples.csv"
    table.write_text("donor,condition,sample_id,cell_type,batch\n" + rows, encoding="utf-8")
    outcome, draft = plan(tmp_path, "--metadata", table.name,
                          "--target-cell-type", "Mono", "--contrast", "ctrl", "stim")
    assert outcome["design_status"] == "blocked"
    assert diagnostic in draft and "主候选为" not in draft


def test_comparison_requires_one_coherent_table(tmp_path):
    (tmp_path / "samples.csv").write_text("sample_id,donor\nA,D1\n", encoding="utf-8")
    (tmp_path / "design.csv").write_text("condition,cell_type\nctrl,Mono\n", encoding="utf-8")
    outcome, draft = plan(tmp_path)
    assert outcome["design_status"] == "unknown"
    assert "指定一张" in draft and "主候选为" not in draft
    with_no_table = tmp_path / "empty"
    with_no_table.mkdir()
    _, empty_draft = plan(with_no_table)
    assert "缺少供体" in empty_draft and "缺少条件" in empty_draft


def test_explicit_contrast_and_target_choose_comparison_when_goal_is_generic(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample_id,cell_type\nD1,ctrl,A,Mono\nD1,stim,B,Mono\n"
        "D2,ctrl,C,Mono\nD2,stim,D,Mono\n", encoding="utf-8",
    )
    outcome, draft = plan(tmp_path, "--metadata", "samples.csv", "--target-cell-type", "Mono",
                          "--contrast", "ctrl", "stim", task=None)
    assert outcome["design_status"] == "paired"
    assert outcome["design_coverage"]["complete_pairs"] == 2
    assert "pseudobulk" in draft


def test_override_does_not_abort_on_an_unrelated_discovered_table(tmp_path):
    (tmp_path / "design.csv").write_text("batch\none\n", encoding="utf-8")
    (tmp_path / "samples.csv").write_text(
        "animal_id,condition,sample_id,cell_type\n"
        "D1,ctrl,A,Mono\nD1,stim,B,Mono\nD2,ctrl,C,Mono\nD2,stim,D,Mono\n",
        encoding="utf-8",
    )
    outcome, draft = plan(tmp_path, "--donor-col", "animal_id",
                          "--target-cell-type", "Mono", "--contrast", "ctrl", "stim")
    assert outcome["design_status"] == "paired"
    assert "完整配对供体数：2" in draft and "design.csv" in draft


def test_a_truncated_table_does_not_establish_missing_condition(tmp_path):
    table = tmp_path / "samples.csv"
    table.write_text(
        "donor,condition,sample_id,cell_type\n"
        + "D1,ctrl,A,Mono\n" * 50000
        + "D1,stim,B,Mono\n",
        encoding="utf-8",
    )
    outcome, draft = plan(tmp_path, "--metadata", table.name,
                          "--target-cell-type", "Mono", "--contrast", "ctrl", "stim")
    assert outcome["design_status"] == "unknown"
    assert outcome["design_coverage"]["truncated"] is True
    assert "缺组状态待复核" in draft


def test_explicit_task_and_input_kind_drive_prerequisites(tmp_path):
    spatial = tmp_path / "data" / "outs" / "spatial"
    spatial.mkdir(parents=True)
    outcome, draft = plan(tmp_path, "--platform", "Visium", "--input", "data/outs",
                          task="spatial-qc", goal="QC")
    assert outcome["design_status"] == "not-applicable"
    assert "目录" in draft and "尚不存在" not in draft and "图像比例" in draft
    _, annotation = plan(tmp_path, task="annotation", goal="各细胞群的差异 marker")
    assert "缺少供体" not in annotation and "pseudobulk 分组" not in annotation
    _, velocity = plan(tmp_path, task="trajectory", goal="RNA velocity")
    assert "spliced" in velocity and "unspliced" in velocity
