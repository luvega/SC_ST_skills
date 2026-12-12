import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def public(tmp_path):
    public = tmp_path / "public"
    index = ROOT / "materials/markdown/code_library/public_code_units.jsonl"
    studies = list((ROOT / "scst/references").glob("study-*"))
    scripts = [ROOT / "scripts" / name for name in ("query_code_library.py", "create_analysis_plan.py")]
    for path in [index, *studies, *scripts, ROOT / "examples/spatial/cases.json", *ROOT.glob("scripts/scst_*.py"),
                 *ROOT.glob("examples/studies/*.py"), *ROOT.glob("examples/studies/*.R"),
                 *ROOT.glob("examples/studies/*.json"), ROOT / "examples/studies/tls-he-whole.md"]:
        target = public / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    return public


def test_study_methods_in_public_query_and_plan(tmp_path, public):
    project = tmp_path / "project"
    project.mkdir()

    def run(script, *args):
        proc = subprocess.run([sys.executable, "-I", "-S", "-X", "utf8", str(public / "scripts" / script), *args],
                              cwd=project, check=True, capture_output=True, encoding="utf-8")
        return json.loads(proc.stdout)

    query = "query_code_library.py"
    for term, paper_id, access in (
        ("CAF 空间邻域 10.1016/j.ccell.2025.03.004", "liu2025-caf-spatial", "on-request"),
        ("https://www.nature.com/articles/s41586-026-11270-4", "januszyk2026-sctme", "public-version-of-record"),
        ("TLS 成熟分期", "cho2026-tls-atlas", "public-pinned-commit"),
    ):
        output = run(query, "--query", term, "--json")
        assert output["index_scope"] == "public-metadata"
        method, = output["study_methods"]
        assert method["id"] == paper_id and method["author_code_access"] == access
        assert method["validation_status"] == "source-reviewed-not-run"
        assert Path(method["path"]).is_file()
        assert all(candidate["unit_id"] != paper_id for candidate in output["candidates"])
    caf, nature = run(query, "--query", "CAF 空间邻域和 scTME", "--json")["study_methods"]
    assert Path(caf["adaptations"][0]["path"]).is_file()
    assert caf["adaptations"][0]["evidence_status"] == "registered-only"
    assert nature["code_url"].endswith("23027610")
    caf_r, = run(query, "--query", "CAF 空间邻域", "--language", "R", "--json")["study_methods"]
    assert not caf_r["adaptations"]
    assert not run(query, "--query", "Visium HD 整片拼接", "--json")["study_methods"]
    assert not run(query, "--query", "scTME", "--task", "pseudobulk", "--json")["study_methods"]
    plan = run("create_analysis_plan.py", "--project", str(project), "--goal", "scTME 标签迁移", "--language", "R")
    assert plan["analysis_executed"] is False
    text = Path(plan["plan"]).read_text(encoding="utf-8")
    assert "研究方法与移用步骤" in text and "低置信" in text and "23027610" in text
    tls, = run(query, "--query", "10.1126/science.adz2742", "--language", "Python", "--json")["study_methods"]
    assert {Path(code["path"]).name for code in tls["adaptations"]} == {
        "tls_he_detect.py", "tls_he_classify.py", "tls_he_whole.py"}
    assert {m["url"].split("/")[-1] for m in tls["author_modules"]} == {"yolo_step1.py", "yolo_step2.py"}
    assert all(m["validation_status"] == "smoke-tested-fixed-input" for m in tls["author_modules"])
    goal = "H&E TLS 检测和成熟分期"
    for term in (goal, "HookNet-TLS", "三级淋巴结构 H&E 两步分类"):
        reply = run(query, "--query", term, "--language", "python", "--verify-files", "--json")
        assert reply["resolved"]["task"] == "tls-he"
        assert reply["study_methods"][0]["id"] == "cho2026-tls-atlas"
        assert {c["unit_id"] for c in reply["candidates"]} == {
            "scst-spatial-tls-he-detect-python", "scst-spatial-tls-he-classify-python"}
        for code in reply["candidates"]:
            assert code["candidate_form"] == "standalone-script" and code["platform"] == ["H&E"]
            assert code["evidence_status"] == "historical-only"
            assert code["historical_validation_status"] == "smoke-tested-fixed-input"
            assert code["validation_scope"] and code["validation_limitations"]
    assert not run(query, "--query", goal, "--platform", "Visium HD", "--json")["candidates"]
    no_r = run(query, "--query", goal, "--language", "R", "--json")
    assert not no_r["candidates"] and not no_r["study_methods"][0]["adaptations"]
    for term in ("已有 TLS 分期表按切片汇总", "已有整片 H&E TLS 分期表按切片汇总"):
        table = run(query, "--query", term, "--json")
        assert not table["candidates"] and table["resolved"]["task"] == "tls-table"
        table_script, = table["study_methods"][0]["adaptations"]
        assert Path(table_script["path"]).name == "tls_maturation_by_section.R"
    whole = "H&E TLS 整片检测和成熟分期"
    for args in (("--query", whole), ("--query", "TCGA 肺鳞癌 TLS 组织掩膜 重叠滑窗 跨块去重"),
                 ("--query", "TLS WSI"), ("--query", "已有整片 H&E TLS 图像，检测后输出分期表"),
                 ("--task", "tls-he-whole")):
        reply = run(query, *args, "--verify-files", "--json")
        assert reply["resolved"]["task"] == "tls-he-whole" and reply["resolved"]["platforms"] == ["H&E"]
        code, = reply["candidates"]
        assert code["unit_id"] == "scst-spatial-tls-he-whole-python"
        assert code["evidence_status"] == "historical-only"
        assert code["historical_validation_status"] == "smoke-tested-fixed-input"
        assert code["validation_scope"] and code["validation_limitations"]
        study, = reply["study_methods"]
        assert study["id"] == "cho2026-tls-atlas"
        adapter, = study["adaptations"]
        assert Path(adapter["path"]).name == "tls_he_whole.py"
        assert Path(adapter["validation_record_path"]).name == "tls-he-whole-validation.json"
    assert not run(query, "--query", whole, "--platform", "Visium HD", "--json")["candidates"]
    no_r = run(query, "--query", whole, "--language", "R", "--json")
    assert not no_r["candidates"] and not no_r["study_methods"][0]["adaptations"]
    whole_plan = run("create_analysis_plan.py", "--project", str(project), "--goal", whole, "--language", "Python")
    text = Path(whole_plan["plan"]).read_text(encoding="utf-8")
    assert whole_plan["analysis_executed"] is False and "spot/bin/cell" not in text
    for expected in ("tls_he_whole.py", "tls-he-whole-validation.json", "tls-he-whole.md",
                     "检测、合并和核对用 Python 3.11", "逐结构分期用 Python 3.12", "组织掩膜", "重叠滑窗", "跨块去重",
                     "参考 XML", "step2_used", "未匹配", "独立病理", "historical-only"):
        assert expected in text
    image_plan = run("create_analysis_plan.py", "--project", str(project), "--goal", goal,
                     "--language", "Python", "--verify-files")
    text = Path(image_plan["plan"]).read_text(encoding="utf-8")
    assert image_plan["analysis_executed"] is False and "spot/bin/cell" not in text
    for expected in ("HookNet-TLS", "Immature", "Mature", "review", "historical-only",
                     "tls-he-validation.json", "10.1126/science.adz2742", "标注引导", "step2_used", "单窗口 IoU"):
        assert expected in text
    tls_plan = run("create_analysis_plan.py", "--project", str(project), "--goal", "TLS 成熟分期", "--language", "R")
    tls, = tls_plan["study_methods"]
    adapter, = tls["adaptations"]
    record = json.loads(Path(adapter["validation_record_path"]).read_text(encoding="utf-8"))
    assert record["validation_status"] == adapter["validation_status"] == "smoke-tested-fixed-input"
    assert sum(case["tls_rows"] for case in record["cases"]) == 145
    assert all(m["language"] == "r" for m in tls["author_modules"])
    text = Path(tls_plan["plan"]).read_text(encoding="utf-8")
    assert "Fig5.R#L189-L193" in text and "fixed-input-counts-checked" in text and "AGPL-3.0" in text
    assert adapter["validation_record"] in text and tls_plan["analysis_executed"] is False
    assert "github.com/luvega/SC_ST_skills/blob/" in text and public.as_posix() not in text
    assert str(project) not in text and "historical-only" in text
    assert "已有分期标签时提供逐 TLS 表" in text
    assert "尚未指定表达对象/矩阵" not in text and "原始 counts 所在 assay/layer" not in text
    helper = public / "examples/studies/tls_he_classify.py"
    helper.write_text("# changed\n", encoding="utf-8")
    changed, = run(query, "--query", whole, "--json")["candidates"]
    assert changed["historical_validation_status"] == "historical-evidence-unverified"
    assert changed["evidence_status"] == "changed" and helper.name in changed["evidence_reason"]
    helper.unlink()
    missing, = run(query, "--query", whole, "--json")["candidates"]
    assert missing["evidence_status"] == "missing" and helper.name in missing["evidence_reason"]


def test_named_study_prioritizes_its_own_methods_over_generic_code():
    from scripts.query_code_library import search_library, shortlist

    result = search_library("CAF 空间邻域")
    assert result["study_methods"][0]["adaptations"][0]["reference"].endswith("caf_neighbor_vectors.py")
    assert all(r.get("study_id") == "liu2025-caf-spatial" for r in shortlist(result))
    assert shortlist(result, 5) == result["candidates"]


def test_missing_core_history_cannot_confirm_a_public_script(public):
    from scripts.query_code_library import search_library

    path = Path("examples/core/pbmc3k.py")
    (public / path).parent.mkdir()
    shutil.copyfile(ROOT / path, public / path)
    row, = search_library("scst-core-pbmc-python", root=public)["candidates"]
    assert row["evidence_status"] == "missing"
    assert row["historical_validation_status"] == "historical-evidence-unverified"


def test_table_adapter_requires_matching_history_in_public_checkout(public):
    from scripts.query_code_library import search_library

    script = public / "examples/studies/tls_maturation_by_section.R"
    record = script.with_name("tls-maturation-validation.json")
    original = script.read_text(encoding="utf-8")

    def lookup():
        reply = search_library("已有 TLS 分期表按切片汇总", language="R", root=public, verify_files=True)
        item, = reply["study_methods"][0]["adaptations"]
        return item

    script.write_text(original, encoding="utf-8", newline="\r\n")
    match = lookup()
    assert match["evidence_status"] == "historical-only" and match["validation_scope"]
    assert match["historical_validation_status"] == "smoke-tested-fixed-input"
    script.write_text(original.replace('"Location"', '"LocationX"'), encoding="utf-8")
    changed = lookup()
    assert changed["evidence_status"] == "changed" and script.name in changed["evidence_reason"]
    assert changed["validation_status"] == "validation-evidence-stale"
    assert changed["recorded_sha256"] == json.loads(record.read_bytes())["adapter_sha256_utf8_lf"]
    assert changed["current_sha256"] != changed["recorded_sha256"]
    assert "当前副本" in changed["evidence_reason"] and "字段" in changed["evidence_reason"]
    script.write_text(original, encoding="utf-8")
    bad = json.loads(record.read_bytes())
    bad["cases"][0]["section_sum"] = 0
    record.write_text(json.dumps(bad), encoding="utf-8")
    assert lookup()["evidence_status"] == "invalid"
    record.unlink()
    missing = lookup()
    assert missing["evidence_status"] == "missing" and missing["validation_record_path"] is None
    assert missing["validation_status"] == "validation-evidence-stale"


def test_caf_vectors_cli_respects_section_self_and_denominator(tmp_path):
    pytest.importorskip("scipy")
    script = ROOT / "examples/studies/caf_neighbor_vectors.py"
    fixture = tmp_path / "cells.csv"
    fixture.write_text("section_id,cell_id,cell_type,x_um,y_um,is_caf\n"
                       "A,a,CAF,0,0,1\nA,b,T,80,0,0\nA,c,T,81,0,0\n"
                       "B,a,CAF,0,0,1\nB,b,M,1000,0,0\n", encoding="utf-8")
    output = tmp_path / "vectors.csv"
    cmd = [sys.executable, str(script), "--cells", str(fixture), "--output", str(output)]
    subprocess.run(cmd, check=True)
    with output.open(encoding="utf-8", newline="") as stream:
        rows = {(row["caf_id"], row["section_id"], row["neighbor_type"]): row for row in csv.DictReader(stream)}
    assert rows["a", "A", "CAF"]["neighbor_n"] == "0"
    assert rows["a", "A", "T"]["neighbor_n"] == "1"
    assert float(rows["a", "A", "T"]["section_normalized"]) == 1.5
    assert rows["a", "A", "M"]["section_normalized"] == ""
    assert rows["a", "B", "M"]["neighbor_fraction"] == ""
    fixture.write_text(fixture.read_text(encoding="utf-8") + "A,a,CAF,0,0,1\n", encoding="utf-8")
    invalid = tmp_path / "invalid.csv"
    result = subprocess.run([*cmd[:-1], str(invalid)], capture_output=True)
    assert result.returncode != 0 and not invalid.exists()
