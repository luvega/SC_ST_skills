"""Figure advice must respect the design and stay within a planning request."""
import json
from pathlib import Path
import subprocess
import sys

import pytest


ENTRY = Path(__file__).resolve().parents[1] / "scst/scripts/scst.py"


def test_unavailable_spatial_layers_change_the_brief(tmp_path):
    draft = plan(tmp_path, "Visium HD 8 µm bin 空间 QC，没有坐标和图像", "--figures", "templates")
    advice = draft.split("## 图表建议")[1]
    assert "不能测距" in advice and "空间散点" not in advice
    project = tmp_path / "other"
    project.mkdir()
    draft = plan(project, "Visium HD 8 µm bin QC，有坐标，缺少底图", "--figures")
    assert "不叠加" in draft and "等比例" in draft


def plan(project, goal, *args):
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(ENTRY), "plan", "--goal", goal, *args],
        cwd=project, capture_output=True, encoding="utf-8", check=True,
    )
    outcome = json.loads(result.stdout)
    path = Path(outcome["plan"])
    assert not outcome["analysis_executed"]
    assert path.parent == project / "docs/analysis_plans"
    assert {p for p in project.rglob("*") if p.is_file()} <= {path, project / "samples.csv"}
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize(("goal", "expected"), [
    ("单细胞比较 Mono 的 stim 与 ctrl", "先确认比较指标"),
    ("比较 Mono 的样本检出率", "具备检出条件"),
    ("只用 R 比较单细胞占比，不找模板", "分母"),
    ("Visium HD 8 µm bin 空间 QC，未做细胞分割", "bin"),
    ("H&E TLS 整片检测和分期", "轮廓"),
])
def test_advice_uses_the_analysis_unit(tmp_path, goal, expected):
    draft = plan(tmp_path, goal, "--figures")
    section = draft.split("## 图表建议")[1].split("## ")[0]
    assert expected in section and "未绘图" in section
    assert "figure-library" not in draft


def test_templates_are_only_a_brief(tmp_path):
    draft = plan(tmp_path, "同一供体配对比较 T 细胞占比", "--language", "R", "--figures", "templates")
    assert "同一供体" in draft and "分母" in draft
    assert "figure-library" in draft and "未检索" in draft and "R" in draft
    assert "配对" in draft.split("待查 figure-library")[1].splitlines()[0]


def test_unpaired_composition_brief_does_not_connect_independent_people(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample_id,cell_type,n_cells,total\n"
        "A,x,1,T,0,5\nB,x,2,T,2,5\nC,y,3,T,1,7\nD,y,4,T,1,8\n")
    draft = plan(tmp_path, "T 细胞占比", "--target-cell-type", "T", "--contrast", "x", "y",
                 "--denominator-col", "total", "--figures", "templates")
    section = draft.split("## 图表建议")[1].split("## ")[0]
    assert "独立供体" in section and "配对可连线" not in section and "百分点差" not in section
    assert "未调用" in section and "未检索" in section


def test_hd_without_image_and_without_segmentation(tmp_path):
    text = plan(tmp_path, "Visium HD 8 µm bin，没有分割，也没图像，边缘低计数怎么展示", "--figures")
    section = text.split("## 图表建议")[1].split("## ")[0]
    assert "bin" in section and "有配准图" in section and "组织掩膜" in section


def test_confounded_design_only_gets_descriptive_plot(tmp_path):
    (tmp_path / "samples.csv").write_text(
        "donor,condition,sample_id,cell_type,batch\n"
        "D1,ctrl,A,Mono,X\nD1,stim,B,Mono,Y\nD2,ctrl,C,Mono,X\nD2,stim,D,Mono,Y\n")
    draft = plan(tmp_path, "Mono 差异表达怎么展示", "--figures", "--metadata", "samples.csv",
                 "--target-cell-type", "Mono", "--contrast", "ctrl", "stim")
    assert "条件与批次完全混杂" in draft and "覆盖图" in draft
    assert "火山图" not in draft


def test_image_analysis_alone_does_not_request_charts(tmp_path):
    draft = plan(tmp_path, "H&E TLS 整片检测和分期")
    assert "## 图表建议" not in draft and "figure-library" not in draft


@pytest.mark.parametrize("filters", [("--language", "R"), ("--platform", "Visium HD")])
def test_unavailable_detection_never_assumes_predicted_contours(tmp_path, filters):
    draft = plan(tmp_path, "H&E TLS 整片检测和分期", "--figures", *filters)
    section = draft.split("## 图表建议")[1].split("## ")[0]
    assert "暂缓" in section and "预测分期着色" not in section
