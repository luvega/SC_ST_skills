import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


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
