import json
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def test_public_spatial_queries_use_documented_platform_cases(tmp_path):
    index = Path("materials/markdown/code_library/public_code_units.jsonl")
    selected = list((ROOT / "examples/spatial").glob("*"))
    for source in [ROOT / index, *selected, *ROOT.glob("scripts/scst_*.py"),
                   ROOT / "scripts/query_code_library.py"]:
        if not source.is_file():
            continue
        target = tmp_path / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    def query(text, *filters):
        proc = subprocess.run(
            [sys.executable, "-I", "-S", "-X", "utf8", str(tmp_path / "scripts/query_code_library.py"),
             "--query", text, "--json", *filters],
            cwd=tmp_path.parent, encoding="utf-8", capture_output=True, check=True,
        )
        return json.loads(proc.stdout)

    for text, platform, task, case in (
        ("Xenium QC", "Xenium", "spatial-qc", "scst-spatial-xenium-qc-python"),
        ("CosMx 空间质控", "CosMx", "spatial-qc", "scst-spatial-cosmx-qc-python"),
        ("Visium HD segmentation", "Visium HD", "segmentation", "scst-spatial-visium-hd-segmentation-python"),
    ):
        result = query(text, "--language", "python")
        assert result["index_scope"] == "public-metadata"
        assert result["resolved"]["task"] == task and result["resolved"]["platforms"] == [platform]
        assert all(item["platform"] == [platform] for item in result["candidates"])
        by_id = {item["unit_id"]: item for item in result["candidates"]}
        candidate = by_id[case]
        assert candidate["candidate_form"] == "standalone-script"
        assert candidate["evidence_status"] == "historical-only"
        assert Path(candidate["validation_record_path"]) == tmp_path / candidate["historical_validation_record"]
        assert Path(candidate["validation_record_path"]).is_file()
        assert candidate["historical_validation_status"] == "smoke-tested-fixed-input"
        assert candidate["input_object"] and candidate["adaptation_points"]
        assert len([o for o in candidate["source_origins"] if o.get("source_url", "").startswith("https://")]) >= 2
        assert query(case)["candidates"][0]["unit_id"] == case
        assert not query(case, "--platform", "Visium")["candidates"]
        assert not query(case, "--language", "r")["candidates"]

    assert not query("Visium HD 8 µm bin QC", "--language", "python")["candidates"]
    result = query("Visium HD 分割结果核查", "--language", "python")
    assert result["resolved"]["task"] == "segmentation-qc"
    assert [item["unit_id"] for item in result["candidates"]] == ["scst-spatial-visium-hd-segmentation-python"]
    result = query("Visium HD H&E 核分割", "--language", "python")
    assert result["resolved"]["task"] == "nuclei-segmentation"
    assert [item["unit_id"] for item in result["candidates"]] == ["scst-spatial-visium-hd-nuclei-python"]
    result = query("Visium HD H&E 核分割到 2 µm bin 归属与细胞计数矩阵", "--language", "python")
    assert result["resolved"]["task"] == "bin-to-cell"
    assert [item["unit_id"] for item in result["candidates"]] == ["scst-spatial-visium-hd-bin-to-cell-python"]
    assert result["candidates"][0]["evidence_status"] == "historical-only"

    result = query("Visium HD 多图块核扩张距离", "--language", "python")
    assert result["resolved"]["task"] == "nucleus-expansion-sensitivity"
    case, = result["candidates"]
    assert case["unit_id"] == "scst-spatial-visium-hd-tile-sensitivity-python"
    assert case["evidence_status"] == "historical-only"

    result = query("Visium HD 整片拼接和跨块细胞去重", "--language", "python")
    assert result["resolved"]["task"] == "tile-stitching"
    case, = result["candidates"]
    assert case["unit_id"] == "scst-spatial-visium-hd-whole-stitch-python"
    assert case["evidence_status"] == "historical-only"
