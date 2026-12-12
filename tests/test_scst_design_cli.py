"""Exercise design decisions at the cross-project planning entry point."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest


PLANNER = Path(__file__).resolve().parents[1] / "scripts/create_analysis_plan.py"


def test_aggregate_count_column_and_expression_layer(tmp_path):
    samples = tmp_path / "samples.csv"
    samples.write_text("sample,donor,condition,cell_type,target,total\n"
                       "a,A,pre,B,2,10\nb,A,post,B,3,9\nc,C,pre,B,5,8\nd,C,post,B,0,6\n")
    args = ["--metadata", str(samples), "--target-cell-type", "B", "--contrast", "pre", "post"]
    report, _ = plan(tmp_path, *args)
    assert report["design_status"] == "unknown" and "--count-col" in str(report["design_issues"])
    report, _ = plan(tmp_path, *args, "--count-col", "target")
    assert report["design_coverage"]["complete_pairs"] == 1
    samples.write_text(samples.read_text().replace("B,0,6", "B,3,6"))
    report, draft = plan(tmp_path, *args, "--count-col", "target", goal="只有 log1p 表达，做 pseudobulk")
    assert report["design_status"] == "blocked" and report["candidates"] == 0
    assert "原始计数" in draft and "设计确认后再开展" not in draft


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


def test_ambiguous_endpoint_can_report_missing_target_without_assuming_expression(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample_id,cell_type\nD1,ctrl,A,Mono\nD1,stim,B,B\n"
        "D2,ctrl,C,Mono\nD2,stim,D,B\n", encoding="utf-8")
    outcome, draft = plan(tmp_path, "--target-cell-type", "Mono", "--contrast", "ctrl", "stim",
                          task=None, goal="按患者配对，Mono 有什么差异")
    assert outcome["design_status"] == "unknown" and outcome["resolved"]["task"] is None
    assert outcome["design_coverage"]["donors_by_condition"] == {"ctrl": 2, "stim": 0}
    assert "stim 0 位" in draft and "比例" in draft and "pseudobulk" not in draft
    assert "检出目标细胞的样本数" in draft and "具备检出条件的样本数" in draft
    assert "目标细胞数" in draft and "同一样本" in draft and "有效细胞总数" in draft
    assert "原始基因计数" in draft and "不能补零" in draft


def test_annotation_counts_do_not_establish_expression_in_either_group(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "patient_id,condition,sample_id,cell_type,n_cells\n"
        "P1,before,A,cDC1,84\nP1,after,B,cDC2,180\n"
        "P2,before,C,cDC1,93\nP2,after,D,cDC2,148\n", encoding="utf-8")
    result, draft = plan(tmp_path, "--target-cell-type", "cDC1", "--contrast", "before", "after",
                         goal="比较治疗前后 cDC1 基因表达变化")
    assert result["design_status"] == "blocked"
    assert "完整配对供体数：0" in draft and "不能补零" in draft
    assert "原始基因计数" in draft and "检出目标细胞的样本数" in draft and "有效细胞总数" in draft
    assert "保存基因、变化方向" not in draft


@pytest.mark.parametrize(("value", "status"), [("0", "blocked"), ("", "unknown"), ("NA", "unknown")])
def test_zero_or_unknown_target_count_cannot_establish_pairs(tmp_path, value, status):
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample_id,cell_type,n_cells\n"
        f"D1,ctrl,A,Mono,3\nD1,stim,B,Mono,{value}\n"
        f"D2,ctrl,C,Mono,1\nD2,stim,D,Mono,{value}\n", encoding="utf-8")
    result, draft = plan(tmp_path, *MONO)
    assert result["design_status"] == status and result["design_coverage"]["complete_pairs"] == 0
    if status == "unknown":
        assert "n_cells" in " ".join(result["design_issues"]) and "目标细胞类型在对比条件中缺失" not in draft


def test_sample_detection_and_cell_fraction_have_distinct_denominators(tmp_path):
    result, detection = plan(tmp_path, *MONO, task=None, goal="比较 Mono 样本检出率")
    assert result["resolved"]["task"] == "sample-detection" and not result["candidates"]
    assert "检出目标细胞的样本数" in detection and "具备检出条件的样本数" in detection
    assert "未采样" in detection and "pseudobulk" not in detection
    _, fraction = plan(tmp_path, *MONO, task=None, goal="配对比较 Mono 的细胞占比")
    assert "目标细胞数" in fraction and "同一样本" in fraction and "有效细胞总数" in fraction
    assert "stim 减 ctrl" in fraction and "样本检出率" not in fraction


def test_sample_pairs_do_not_establish_cell_type_pairs(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "Specimen_ID,Patient-ID,TissueType\ns1,A,T\ns2,A,N\ns3,B,N\ns4,B,T\n", encoding="utf-8")
    result, draft = plan(tmp_path, "--sample-col", "Specimen_ID", "--donor-col", "Patient-ID",
                         "--condition-col", "TissueType", "--target-cell-type", "Fib", "--contrast", "N", "T",
                         task=None, goal="癌和癌旁按患者配对比较成纤维细胞表达")
    assert result["design_status"] == "unknown" and result["design_coverage"] is None
    assert "Patient-ID 可辨认 2 对供体" in draft and "未确认目标细胞覆盖" in draft


def test_missing_sample_id_does_not_hide_absent_group(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "cell_id,patient_id,group,cell_type\nC1,P1,ctrl,Mono\nC2,P2,stim,T\n", encoding="utf-8")
    result, draft = plan(tmp_path, *MONO)
    assert result["design_status"] == "blocked" and result["design_coverage"] is None
    assert "stim 0 行" in draft and "不能补零" in draft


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


MONO = ("--target-cell-type", "Mono", "--contrast", "ctrl", "stim")


def test_filter_rechecks_the_remaining_pairs_without_rewriting_the_table(tmp_path):
    table = tmp_path / "samples.csv"
    contents = "donor,condition,sample_id,cell_type,batch\n" + "".join(
        f"D{i},ctrl,C{i},Mono,{x}\nD{i},stim,S{i},Mono,{y}\n"
        for i, (x, y) in enumerate(("XY", "XY", "XY", "YX"), 1))
    table.write_text(contents)
    opts = (*MONO, "--adjust-batch", "--metadata", table.name)
    result, draft = plan(tmp_path, *opts, "--exclude-samples", "S4", goal="已有原始计数")
    assert result["raw_counts_status"] == "reported"
    prior = result["before_filter"]
    assert prior["design_coverage"]["complete_pairs"] == 4
    assert prior["design_assessment"]["rank_with_condition"] == 6
    assert result["design_coverage"]["complete_pairs"] == 3
    assert result["design_coverage"]["unpaired_samples"] == ["C4"]
    assert result["design_assessment"]["status"] == "confounded"
    assert result["design_assessment"]["residual_df"] == 2
    assert all(x in draft for x in ("筛前", "筛后", "S4", "C4", "不可估"))
    assert "保存基因、变化方向" not in draft
    lost, _ = plan(tmp_path, *opts, "--exclude-samples", "C1", "C2", "S3", "S4")
    assert lost["design_assessment"]["status"] == "no-pairs"
    assert lost["design_status"] == "blocked"
    assert lost["design_coverage"]["unpaired_samples"] == ["C3", "C4", "S1", "S2"]
    assert table.read_text() == contents


@pytest.mark.parametrize(("sample", "options"), [
    ("a", ["--task", "pseudobulk", "--exclude-donors", "A"]),
    ("NA", ["--task", "pseudobulk", "--exclude-samples", "NA"]),
    ("b", ["--task", "pseudobulk", "--donor-col", "sample_id", "--exclude-samples", "a"]),
    ("b", ["--exclude-samples", "a"]),
])
def test_exclusion_requires_unambiguous_ids_and_endpoint(tmp_path, sample, options):
    (tmp_path / "samples.csv").write_text(
        f"donor,condition,sample_id,cell_type\nA,ctrl,a,Mono\nB,stim,{sample},Mono\n")
    proc = subprocess.run([sys.executable, str(PLANNER), "--goal", "比较 Mono 变化", *MONO,
                           "--metadata", "samples.csv", *options], cwd=tmp_path, capture_output=True)
    assert proc.returncode == 2 and not (tmp_path / "docs").exists()


def test_counts_do_not_change_estimability_or_restore_residual_df(tmp_path):
    table = tmp_path / "samples.csv"
    table.write_text("donor,condition,sample_id,cell_type,batch\n"
                     "A,ctrl,a,Mono,X\nA,stim,b,Mono,Y\nB,ctrl,c,Mono,Y\nB,stim,d,Mono,X\n"
                     "C,ctrl,e,Mono,X\nC,stim,f,Mono,X\n")
    opts = (*MONO, "--adjust-batch", "--metadata", table.name)
    missing, draft = plan(tmp_path, *opts, goal="原始计数尚未交付")
    reported, _ = plan(tmp_path, *opts, goal="已有原始计数")
    assert missing["design_assessment"] == reported["design_assessment"]
    assert missing["design_assessment"]["estimable"] and missing["raw_counts_status"] == "missing"
    assert "条件可估" in draft and "当前设计不支持" not in draft
    saturated, _ = plan(tmp_path, *opts, "--exclude-donors", "C", goal="已有原始计数")
    model = saturated["design_assessment"]
    assert model["estimable"] and model["residual_df"] == 0 and model["status"] == "saturated"
    assert saturated["design_status"] == "blocked"
    bad = subprocess.run([sys.executable, str(PLANNER), "--goal", "pseudobulk", *opts,
                          "--check-design", "--exclude-donors", "typo"], cwd=tmp_path, capture_output=True)
    assert bad.returncode == 2 and b"typo" in bad.stderr


@pytest.mark.parametrize("task", ["sample-detection", "composition"])
def test_summary_coverage_counts_zero_only_with_valid_denominator(tmp_path, task):
    table = tmp_path / "samples.csv"
    table.write_text("donor,condition,sample,Mono,immune,batch\n"
                     "D1,ctrl,A,0,12,X\nD1,stim,B,2,10,Y\n"
                     "D2,ctrl,C,3,6,X\nD2,stim,D,1,8,Y\n"
                     "D3,ctrl,E,0,0,X\nD3,stim,F,0,9,Y\n")
    args = (*MONO, "--count-col", "Mono", "--denominator-col", "immune", "--adjust-batch")
    proc = subprocess.run([sys.executable, "-I", "-S", "-X", "utf8", str(PLANNER), "--check-design",
                           "--goal", "Mono", "--task", task, *args], cwd=tmp_path, check=True, capture_output=True)
    actual = json.loads(proc.stdout)
    assert not (tmp_path / "docs").exists()
    result, draft = plan(tmp_path, *args, task=task)
    cov = result["design_coverage"]
    assert cov == actual["design_coverage"] and cov["complete_pairs"] == 2
    assert cov["samples_by_condition"] == {"ctrl": 2, "stim": 3}
    assert cov["detected_by_condition"] == {"ctrl": 1, "stim": 2}
    assert [row["fraction"] for row in cov["sample_values"]] == [0, .2, .5, .125, 0]
    assert result["design_status"] == "blocked" and not cov["batch_model"]["estimable"]
    assert "条件与批次完全混杂" in draft and "完整配对供体数：2" in draft
    assert ("stim 2/3" if task == "sample-detection" else "0/12") in draft
    assert ("16.67 个百分点" in draft) == (task == "composition")
    table.write_text(table.read_text().replace("F,0,9", "F,NA,9"))
    state, _ = plan(tmp_path, *args, task=task)
    assert state["design_coverage"]["unresolved_rows"] == 1
    assert state["design_coverage"]["samples_by_condition"]["stim"] == 2


@pytest.mark.parametrize("row", ["D1,ctrl,A,Mono,2,10", "D1,ctrl,Z,Mono,1,10", "D3,ctrl,C,Mono,14,9"])
def test_sample_table_refuses_ambiguous_totals(tmp_path, row):
    (tmp_path / "samples.csv").write_text("donor,condition,sample,cell_type,n_cells,total\n"
                                         "D1,ctrl,A,Mono,2,10\nD1,stim,B,Mono,0,10\n" + row + "\n")
    state, _ = plan(tmp_path, *MONO, task="composition")
    assert state["design_status"] == "unknown" and state["design_coverage"] is None
    result, _ = plan(tmp_path, *MONO, "--denominator-col", "total", task="composition")
    assert result["design_status"] == "blocked" and result["design_coverage"] is None


def test_sparse_annotation_cannot_imply_zero_target(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample,cell_type,n_cells,total\n"
        "D1,ctrl,A,Mono,2,10\nD1,stim,B,T,3,10\nD2,ctrl,C,Mono,0,10\nD2,stim,D,Mono,1,10\n")
    result, _ = plan(tmp_path, *MONO, "--denominator-col", "total", task="sample-detection")
    assert result["design_status"] == "unknown"
    assert result["design_coverage"]["missing_target_samples"] == 1
    assert result["design_coverage"]["samples_by_condition"] == {"ctrl": 2, "stim": 1}
    result, _ = plan(tmp_path, *MONO, "--denominator-col", "n_cells", task="composition")
    assert result["design_coverage"] is None


def test_expression_duplicate_summary_and_missing_batch(tmp_path):
    table = tmp_path / "samples.csv"
    base = ("donor,condition,sample,cell_type,n_cells,batch\n"
            "D1,ctrl,A,Mono,2,X\nD1,stim,B,Mono,3,X\nD2,ctrl,C,Mono,2,Y\nD2,stim,D,Mono,1,Y\n")
    for rows in (base + "D1,ctrl,A,Mono,2,X\n", base.replace("1,Y", "1,NA")):
        table.write_text(rows)
        result, _ = plan(tmp_path, *MONO, "--adjust-batch")
        assert result["design_status"] == "unknown"
        assert result["design_coverage"]["complete_pairs"] == 2
        assert "batch_model" not in result["design_coverage"]


def test_all_positive_detection_is_descriptive(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample,cell_type,n_cells,total\n"
        "D1,ctrl,A,Mono,2,10\nD1,stim,B,Mono,3,10\nD2,ctrl,C,Mono,1,10\nD2,stim,D,Mono,1,10\n")
    result, draft = plan(tmp_path, *MONO, "--denominator-col", "total", task="sample-detection")
    assert result["design_coverage"]["detection_changes"] == 0
    assert result["design_issues"] and "暂停配对检验" in draft


def test_confirm_independent_units_before_pairing(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "subject,replicate,condition,sample_id,cell_type\n"
        "S1,1,ctrl,A,Mono\nS1,2,ctrl,B,Mono\nS1,1,stim,C,Mono\nS1,2,stim,D,Mono\n",
        encoding="utf-8",
    )
    uncertain, _ = plan(tmp_path, *MONO)
    assert uncertain["design_status"] == "unknown" and uncertain["design_coverage"] is None
    corrected, _ = plan(tmp_path, *MONO, "--donor-col", "subject")
    assert corrected["design_status"] == "blocked"
    assert corrected["design_coverage"]["complete_pairs"] == 1


def test_donor_missing_codes_are_project_specific(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample_id,cell_type\n"
        "D1,ctrl,A,Mono\nD1,stim,B,Mono\nNA,ctrl,C,Mono\nNA,stim,D,Mono\n", encoding="utf-8",
    )
    for opts in [(), ("--donor-missing", "NA")]:
        result, _ = plan(tmp_path, *MONO, *opts)
        assert result["design_status"] == "unknown"
        assert result["design_coverage"]["complete_pairs"] == 1
        assert result["design_coverage"]["unresolved_rows"] == 2
    confirmed, _ = plan(tmp_path, *MONO, "--donor-missing", "")
    assert confirmed["design_status"] == "paired"


@pytest.mark.parametrize(("last", "extra", "status", "rank"), [
    ("YZ", "", "blocked", 6),
    ("ZY", "", "paired", 7),
    ("YZ", "D5,ctrl,extra,Mono,Z\n", "partial-pairing", 6),
])
def test_batch_adjustment_uses_complete_pairs_only(tmp_path, last, extra, status, rank):
    rows = "".join(
        f"D{i},ctrl,C{i},Mono,{before}\nD{i},stim,S{i},Mono,{after}\n"
        for i, (before, after) in enumerate(("XY", "YZ", "XY", last), 1)
    )
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample_id,cell_type,batch\n" + rows + extra, encoding="utf-8")
    result, draft = plan(tmp_path, *MONO, "--adjust-batch")
    assert result["design_status"] == status
    coverage = result["design_coverage"]
    assert coverage["complete_pairs"] == 4
    model = coverage["batch_model"]
    assert (model["rank_without_condition"], model["rank_with_condition"]) == (6, rank)
    assert model["estimable"] == (rank > 6)
    assert model["residual_df"] == 8 - rank
    assert "4 位供体跨批次" in draft and "X 2 位、Y 4 位、Z 2 位" in draft
    assert f"D4 {last[0]}→{last[1]}" in draft and "D5" not in draft
    assert "供体固定效应可吸收" not in draft
    if last == "ZY":
        assert "去掉 D1 后" in draft and "去掉 D4 后" in draft
        for donor in ("D1", "D2", "D3", "D4"):
            row = next(line for line in draft.splitlines() if f"去掉 {donor} 后" in line)
            if donor in ("D1", "D3"):
                assert "5 到 6" in row and "条件可估" in row and "自由度为 0" in row
            else:
                assert "5 到 5" in row and "条件不可估" in row and "自由度为 1" in row


def test_batch_shared_by_donors_is_absorbed_by_donor_effects(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample_id,cell_type,batch\n"
        "D1,ctrl,C1,Mono,X\nD1,ctrl,C1,Mono,X\nD1,stim,S1,Mono,X\n"
        "D2,ctrl,C2,Mono,X\nD2,stim,S2,Mono,X\n"
        "D3,ctrl,C3,Mono,Y\nD3,stim,S3,Mono,Y\n", encoding="utf-8")
    result, draft = plan(tmp_path, *MONO, "--adjust-batch")
    assert result["design_status"] == "paired"
    assert "每位供体只对应一个批次" in draft and "X 2 位、Y 1 位" in draft
    assert "供体固定效应可吸收批次" in draft and "删去样本" in draft
    assert "条件可估性" in draft and "剩余自由度" in draft


@pytest.mark.parametrize(("last", "rank"), [("YZ", 6), ("ZY", 7)])
def test_read_only_batch_check_before_endpoint_is_known(tmp_path, last, rank):
    rows = "".join(f"D{i},ctrl,C{i},Mono,{a}\nD{i},stim,S{i},Mono,{b}\n"
                   for i, (a, b) in enumerate(("XY", "YZ", "XY", last), 1))
    (tmp_path / "samples.csv").write_text("donor,condition,sample_id,cell_type,batch\n" + rows)
    proc = subprocess.run(
        [sys.executable, "-I", "-S", "-X", "utf8", str(PLANNER), "--check-design", "--goal",
         "比较 Mono 的 stim 与 ctrl，患者配对，测序批次也要考虑", *MONO, "--adjust-batch"],
        cwd=tmp_path, check=True, capture_output=True, encoding="utf-8")
    report = json.loads(proc.stdout)
    assert not (tmp_path / "docs").exists() and not report["analysis_executed"]
    assert report["endpoint_unknown"] and report["design_status"] == "unknown"
    model = report["design_coverage"]["batch_model"]
    assert (model["rank_without_condition"], model["rank_with_condition"]) == (6, rank)
    assert model["estimable"] == (rank == 7) and model["residual_df"] == 8 - rank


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
