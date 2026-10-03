from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts" / "maintenance" / "catalog_new_materials.py"


def load_catalog_module():
    spec = importlib.util.spec_from_file_location("catalog_new_materials", SCRIPT_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_material_inventory_detects_new_code_file(tmp_path):
    catalog = load_catalog_module()
    write(tmp_path / "materials" / "raw" / "training" / "intro.pdf", "%PDF fake")
    baseline = catalog.build_snapshot(tmp_path, ["materials/raw"], max_hash_bytes=1024 * 1024)

    write(
        tmp_path / "materials" / "raw" / "training" / "scanpy_qc.py",
        "import scanpy as sc\nsc.pp.filter_cells(adata, min_genes=200)\nsc.tl.umap(adata)\n",
    )
    current = catalog.build_snapshot(tmp_path, ["materials/raw"], max_hash_bytes=1024 * 1024)
    diff = catalog.diff_snapshots(current, baseline)

    assert [entry["path"] for entry in diff["new"]] == ["materials/raw/training/scanpy_qc.py"]
    new_entry = diff["new"][0]
    assert new_entry["material_kind"] == "code"
    assert new_entry["language"] == "python"
    assert new_entry["three_row_model"] == "post-count-qc-annotation-umap"
    assert "Scanpy/AnnData" in new_entry["platforms"]
    assert "run or refresh code library extraction" in new_entry["recommended_actions"]


def test_material_inventory_classifies_downstream_spatial_code(tmp_path):
    catalog = load_catalog_module()
    write(
        tmp_path / "materials" / "markdown" / "spatial" / "rctd_case.R",
        "library(spacexr)\nresults <- run.RCTD(myRCTD, doublet_mode = 'doublet')\n",
    )

    snapshot = catalog.build_snapshot(tmp_path, ["materials/markdown"], max_hash_bytes=1024 * 1024)
    entry = snapshot["entries"][0]

    assert entry["source_layer"] == "derived-markdown"
    assert entry["material_kind"] == "code"
    assert entry["language"] == "r"
    assert entry["three_row_model"] == "downstream-statistics"
    assert "RCTD/spacexr" in entry["platforms"]


def test_material_inventory_writes_report_and_baseline(tmp_path):
    catalog = load_catalog_module()
    write(tmp_path / "book" / "chapters" / "01-intro" / "index.qmd", "---\ntitle: Test\n---\n")

    parser = catalog.build_parser()
    args = parser.parse_args(
        [
            "--root",
            str(tmp_path),
            "--include",
            "book",
            "--baseline",
            str(tmp_path / "outputs" / "baseline.json"),
            "--output-dir",
            str(tmp_path / "outputs"),
            "--write-report",
            "--write-baseline",
        ]
    )
    summary, _current, _diff = catalog.run(args)

    assert summary["new_files"] == 1
    assert (tmp_path / "outputs" / "baseline.json").exists()
    assert (tmp_path / "outputs" / "new_materials_report.md").exists()
    diff_payload = json.loads((tmp_path / "outputs" / "material_inventory_diff.json").read_text(encoding="utf-8"))
    assert diff_payload["summary"]["total_files"] == 1
