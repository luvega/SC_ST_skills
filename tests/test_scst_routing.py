import json
from pathlib import Path
import subprocess
import sys

from scripts.scst_routing import resolve_request


ROOT = Path(__file__).resolve().parents[1]


def test_count_model_requires_access_to_raw_input():
    from scripts.query_code_library import search_library

    for note in ('只拿到 logcounts', 'adata.layers["counts"] 为空', 'raw counts are missing'):
        result = search_library("用 R 做配对 pseudobulk，" + note)
        assert result["gap_reason"] == "missing-input" and not result["candidates"]
    for note in ("X 只有 log1p，另有原始计数", "原始计数没有问题", "logcounts 层为空"):
        assert "raw-counts" not in resolve_request("配对 pseudobulk，" + note).missing


def test_raw_counts_require_a_statement_of_availability():
    for status, notes in {
        "missing": ("只交付了各样本的细胞数汇总", "原始计数矩阵尚未交付", "仅归一化层", "没有原始 UMI，计划提供原始计数",
                    "原始计数暂未交付", "逐基因 UMI 尚未交付"),
        "unknown": ("计划提供原始计数", "有原始计数文件路径", "有没有原始 UMI", "有原始计数吗", "raw/counts.mtx",
                    "不确定有原始计数", "未确认有原始计数", "不清楚有没有原始计数", "不确定原始计数可用"),
        "reported": ("另有原始计数矩阵已交付", "有原始 UMI", "X 只有 log1p，另有原始计数"),
        "conflict": ("已提供原始计数，但清单说原始计数矩阵未交付",),
    }.items():
        for note in notes:
            route = resolve_request("群内差异表达，" + note)
            assert ("raw-counts" in route.missing) == (status in {"missing", "conflict"}), note
            assert route.raw_counts_status == status, note
    assert not resolve_request("只交付细胞数汇总，比较细胞占比").missing


def test_qc_and_missing_inputs_follow_the_requested_unit():
    assert resolve_request("Visium HD 已有分割细胞，空间 QC").task == "segmentation-qc"
    assert resolve_request("Visium HD 想做核分割和质控").task == "nuclei-segmentation"
    assert resolve_request("Visium HD 8 µm bin 组织边缘低 UMI 怎么展示").task == "spatial-qc"
    assert "raw-counts" in resolve_request("pseudobulk 没有原始 UMI").missing
    assert set(resolve_request("空间 QC，图像和坐标都没有").missing) == {"image", "coordinates"}
    assert not resolve_request("空间 QC，坐标没有缺失").missing
    assert not resolve_request("原始计数无缺失，做 pseudobulk").missing
    assert "raw-counts" in resolve_request("不做 velocity，只有 log1p，做配对 pseudobulk").missing
    assert not resolve_request("有原始 UMI 和 log1p，做 pseudobulk").missing
    assert not resolve_request("不要用归一化表达，改用原始计数做差异表达").missing


def test_platform_and_task_affect_eligible_cli_results(tmp_path):
    index = tmp_path / "materials/markdown/code_library/code_units.jsonl"
    index.parent.mkdir(parents=True)
    (tmp_path / "example.py").write_text("print('routing fixture')\n", encoding="utf-8")
    rows = [
        ("pbmc", [], ["qc"]),
        ("regular", ["Visium"], ["qc", "spatial-qc", "load-data"]),
        ("safe-hd", ["Visium HD"], ["segmentation"]),
        ("hd-bin", ["Visium HD"], ["load-data"]),
        ("xenium-import", ["Xenium"], ["load-data", "qc"]),
        ("cosmx-qc", ["CosMx"], ["spatial-qc"]),
        ("protein-qc", ["CODEX"], ["spatial-qc"]),
        ("composition", [], ["composition"]),
        ("hvg", [], ["feature-selection"]),
        ("xenium-mention", ["CosMx", "Xenium"], ["spatial-qc"]),
    ]
    with index.open("w", encoding="utf-8") as stream:
        for uid, platforms, tasks in rows:
            row = dict(unit_id=uid, platform=platforms, tasks=tasks, language="python",
                       source_path="example.py", local_code_path="example.py",
                       source_title="Xenium CosMx Visium HD segmentation and QC")
            if uid == "xenium-mention":
                row["supported_platforms"] = ["CosMx"]
            if uid in {"safe-hd", "hd-bin"}:
                row["source_title"] = "Visium HD segmented cells" if uid == "safe-hd" else "Visium HD binned workflow"
            stream.write(json.dumps(row) + "\n")

    def ids(goal, *options, language="python"):
        result = subprocess.run([sys.executable, "-I", "-S", "-X", "utf8",
                                 str(ROOT / "scripts/query_code_library.py"), "--root", str(tmp_path),
                                 "--query", goal, "--language", language, "--json", *options],
                                cwd=tmp_path, capture_output=True, encoding="utf-8", check=True)
        return {item["unit_id"] for item in json.loads(result.stdout)["candidates"]}

    assert ids("Xenium QC") == set()
    assert ids("CosMx QC") == {"cosmx-qc", "xenium-mention"}
    assert ids("Visium HD segmentation") == {"safe-hd"}
    assert ids("Visium-HD segmentation", language="PY") == {"safe-hd"}
    assert ids("Visium HD bins") == {"hd-bin"}
    assert ids("Visium HD segmentation", "--platform", "Visium", "--task", "load-data") == {"regular"}
    assert ids("Visium QC", "--platform", "unsupported") == set()
    assert ids("PBMC single cell QC") == {"pbmc"}
    assert ids("用 Codex 做单细胞质控") == {"pbmc"}
    assert ids("CODEX 空间质控") == {"protein-qc"}
    assert ids("供体配对差异丰度") == {"composition"}
    assert ids("PBMC 高变基因") == {"hvg"}
    assert ids("我用的是 CosMx，不是 Xenium，找空间 QC 的代码") == {"cosmx-qc", "xenium-mention"}
    assert ids("Visium HD bins，未做细胞分割") == {"hd-bin"}


def test_pairing_does_not_define_the_endpoint():
    goal = "同一患者配对比较治疗前后 T 细胞"
    assert resolve_request(goal + "比例变化").task == "composition"
    assert resolve_request(goal + "差异表达").task == "pseudobulk"
    assert resolve_request(goal + "有没有差异").task is None
    assert resolve_request("患者配对，不做差异表达，想看细胞占比").task == "composition"
    assert resolve_request("非配对样本的差异表达").task == "differential"
    assert resolve_request("Visium HD 质控，检查图像比例").task == "spatial-qc"
    domain = resolve_request("没做 Xenium，只有 Visium 矩阵，怎么找空间表达域")
    assert domain.task == "spatial-domain" and domain.platforms == ("Visium",)
    assert resolve_request("已有 QC 后的单细胞数据，想按供体配对比较处理前后 T 细胞比例").task == "composition"


def test_condition_labels_do_not_define_the_endpoint():
    from scripts.query_code_library import search_library

    goal = "比较 Mono 的 stim 与 ctrl"
    result = search_library(goal)
    assert result["gap_reason"] == "endpoint-unknown" and not result["candidates"]
    assert resolve_request(goal + "有何差异").endpoint_unknown
    assert resolve_request("Mono 在刺激后和对照有什么差异").endpoint_unknown
    assert not resolve_request("单细胞怎么处理比较好").endpoint_unknown
    assert resolve_request("按患者配对比较 Mono，考虑批次效应").endpoint_unknown
    assert resolve_request("单细胞整合并处理批次效应").task == "integration"
    assert resolve_request("比较两个条件，已提供细胞内表达").task == "differential"
    assert resolve_request(goal + "细胞内表达").task == "differential"
    assert resolve_request(goal + "细胞占比").task == "composition"
    assert not resolve_request(goal, task="pseudobulk").endpoint_unknown


def test_sample_detection_does_not_offer_expression_or_abundance_scripts():
    from scripts.query_code_library import search_library

    for goal in ("比较 Mono 样本检出率", "配对比较 Mono 样本阳性率差异",
                 "有多少份样本检出 NK", "配对比较 B 细胞的检出样本比例"):
        result = search_library(goal)
        assert result["resolved"]["task"] == "sample-detection" and not result["candidates"]
    assert resolve_request("不看样本阳性率，只做差异表达").task == "differential"
    assert resolve_request("不比较样本检出率，做 pseudobulk").task == "pseudobulk"
    assert resolve_request("每个样本检出的基因数怎么质控").task == "qc"


def test_question_with_known_inputs_uses_the_intended_operation():
    from scripts.query_code_library import search_library

    hd = search_library("已有 Visium HD 的细胞计数矩阵和坐标，想做空间质控")
    assert hd["resolved"]["task"] == "spatial-qc" and hd["resolved"]["observation_unit"] == "cell"
    assert all("bin-to-cell" not in r["unit_id"] for r in hd["candidates"])
    tls = search_library("TLS 整片检测", platform="h&e")
    assert tls["candidates"][0]["unit_id"] == "scst-spatial-tls-he-whole-python"
    ch6 = search_library("用 $scst 找 scst-ch06-normalization-r 对应的脚本、来源和验证范围，只聊天。")
    assert [r["unit_id"] for r in ch6["candidates"]] == ["scst-ch06-normalization-r"]
    assert not search_library("只用 Python 找 scst-ch06-normalization-r")["candidates"]


def test_language_and_operation_constraints():
    request = resolve_request("合作方有 Python 代码，组内只能用 R")
    assert request.language == "r" and request.language_required
    request = resolve_request("用 Python 找去双细胞的代码，不用 R")
    assert request.language == "python" and not request.language_required
    assert request.excluded_languages == ("r",) and request.doublet
    assert resolve_request("PBMC，跑 Scrublet").doublet
    assert resolve_request("识别并排除双细胞").doublet
    assert not resolve_request("PBMC 质控，不做双细胞检测").doublet
    assert resolve_request("查 scst-ch06-normalization-r 和 pbmc3k.R").language is None
    assert resolve_request("分别用 R 和 Python 做 PBMC 质控").language is None


def test_explicit_doublet_selects_detection_within_qc():
    for goal in ("PBMC 去双细胞", "PBMC"):
        request = resolve_request(goal, task="doublet")
        assert request.task == "qc" and request.doublet
    excluded = resolve_request("PBMC 质控，不做双细胞检测", task="doublet")
    assert excluded.exclude_doublet and not excluded.doublet


def test_expression_query_tie_prefers_sample_level_comparison(tmp_path):
    from scripts.query_code_library import search_library

    index = tmp_path / "materials/markdown/code_library/code_units.jsonl"
    index.parent.mkdir(parents=True)
    (tmp_path / "test.R").write_text("print(x)\n", encoding="utf-8")
    rows = [dict(unit_id=uid, tasks=tasks, local_code_path="test.R", language="r", source_title="Mono")
            for uid, tasks in [("a", ["differential"]), ("b", ["differential", "pseudobulk"])]]
    index.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    first, second = search_library("Mono 差异表达", root=tmp_path)["candidates"]
    assert first["unit_id"] == "b" and "供体" in second["applicability"]


def test_input_stage_and_omitted_layers():
    edge = resolve_request("Visium HD 只有 8 µm bin，没有细胞分割。切片边缘低计数怎么展示？")
    assert edge.task == "spatial-qc" and edge.observation_unit == "bin"
    bins = resolve_request("Visium HD 8 µm bin 空间质控，细胞分割还没做")
    assert bins.task == "spatial-qc" and bins.observation_unit == "bin"
    assert resolve_request("只有 FASTQ，想得到单细胞计数矩阵，再做 QC").task == "fastq-to-count"
    assert resolve_request("从单细胞计数矩阵做注释").task == "annotation"
    assert resolve_request("已有 TLS 分期表，无整片，按切片汇总").task == "tls-table"
    assert resolve_request("没有分期表，TLS 整片检测").task == "tls-he-whole"
    assert resolve_request("没有 spliced 和 unspliced，想做 velocity").missing == ("spliced", "unspliced")
    assert resolve_request("做 velocity，spliced 已有，unspliced 层缺失").missing == ("unspliced",)
    assert resolve_request("能用现有 spliced/unspliced 做 velocity 吗").missing == ()
