import json
from pathlib import Path
import shutil
import subprocess
import sys

from scripts.query_code_library import search_library


ROOT = Path(__file__).resolve().parents[1]


def test_xenium_cli_checks_the_script_before_describing_its_output(tmp_path):
    for path in ("examples/spatial/cases.json", "examples/spatial/xenium_qc.py",
                 "examples/spatial/validation-record.json", "materials/markdown/code_library/public_code_units.jsonl"):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, tmp_path / path)
    cmd = [sys.executable, "-I", "-S", "-X", "utf8", str(ROOT / "scripts/query_code_library.py"),
           "--root", str(tmp_path), "--query", "Python Xenium QC"]

    def query():
        return json.loads(subprocess.check_output([*cmd, "--json"]))["candidates"]

    row, = query()
    assert row["evidence_status"] == "historical-only"
    step = row["handoff"]
    assert set(step) == {"input", "output", "next"}
    for token in ("--cells", "cells.csv.gz", "cell_id", "transcript_counts", "control_probe_counts",
                  "control_codeword_counts", "total_counts", "x_centroid", "y_centroid", "cell_area"):
        assert token in step["input"]
    for token in ("--output", "JSON", "n_cells", "n_total_count_mismatches",
                  "negative_controls_fraction_of_exported_total", "null"):
        assert token in step["output"]
    assert ".json" not in step["output"] and "原图" in step["next"]
    shown = subprocess.check_output(cmd, encoding="utf-8")
    assert all(value and value in shown for value in step.values())

    script = tmp_path / "examples/spatial/xenium_qc.py"
    original = script.read_bytes()
    script.write_text("print('other analysis')", encoding="utf-8")
    edited, = query()
    assert edited["evidence_status"] == "changed"
    script.write_bytes(original)
    (tmp_path / "examples/spatial/validation-record.json").unlink()
    missing, = query()
    assert missing["evidence_status"] == "missing"
    for candidate in (edited, missing):
        assert "未核实" in candidate["handoff"]["output"]
        assert "negative_controls_fraction_of_exported_total" not in str(candidate["handoff"])
    script.unlink()
    assert not query()


def test_pbmc_and_kang_handoffs_distinguish_language_and_chapter():
    for language, obj, model in (("r", "pbmc3k.rds", "pseudobulk_dds.rds"),
                                 ("python", "pbmc3k.h5ad", "pseudobulk.h5ad")):
        step = search_library(f"scst-core-pbmc-{language}")["candidates"][0]["handoff"]
        assert all(name in step["input"] for name in ("matrix.mtx", "genes.tsv", "barcodes.tsv"))
        assert obj in step["output"] and "qc_all_cells.csv" in step["output"]
        assert ("doublet_flags.csv" in step["output"]) == (language == "r")
        for family in ("core", "ch10"):
            step = search_library(f"scst-{family}-pseudobulk-{language}")["candidates"][0]["handoff"]
            assert all(name in step["input"] for name in ("counts.mtx", "genes.csv", "cell_metadata.csv",
                                                          "replicate", "label", "cell_type", "common."))
            assert all(name in step["output"] for name in (model, "pseudobulk_counts.mtx", "design.csv",
                                                           "model_matrix.csv", "differential_expression.csv"))
            assert ("gene_diagnostics.csv" in step["output"]) == (family == "ch10")
            assert "stim" in step["next"] and "ctrl" in step["next"]


def test_hd_workflows_distinguish_image_labels_cell_ids_and_bin_assignments():
    for task, source, artifact in (
        ("nuclei", "RGB", ".npy"), ("segmentation", "cell_segmentations.geojson", "matched_matrix_cells"),
        ("bin-to-cell", "2 µm", "predicted_cell.npz"), ("tile-sensitivity", "缓冲", "radius_summary.tsv"),
        ("whole-stitch", "tiles.json", "assignments.parquet"),
    ):
        step = search_library(f"scst-spatial-visium-hd-{task}-python")["candidates"][0]["handoff"]
        assert source in step["input"] and artifact in step["output"] and step["next"]


def test_fragment_handoffs_do_not_inherit_fixed_outputs_from_query_words(tmp_path):
    index = tmp_path / "materials/markdown/code_library/code_units.jsonl"
    index.parent.mkdir(parents=True)
    rows = []
    for uid, lang, task, code in (
        ("tally", "r", "composition", "table(x$sample, x$celltype)"),
        ("detect", "python", "qc", "sc.pp.scrublet(adata)"),
        ("unknown", "python", "qc", "print(42)"),
    ):
        (tmp_path / uid).write_text(code, encoding="utf-8")
        rows.append(dict(unit_id=uid, language=lang, tasks=[task], local_code_path=uid, source_path=uid))
    index.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    counts, = search_library("同一供体 T 细胞占比", root=tmp_path)["candidates"]
    detector, = search_library("PBMC 双细胞检测 Python", root=tmp_path)["candidates"]
    assert "计数" in counts["handoff"]["output"] and "分母" in counts["handoff"]["next"]
    assert "scrublet" in detector["handoff"]["output"] and "批次" in detector["handoff"]["input"]
    ordinary = search_library("PBMC QC", root=tmp_path)["candidates"]
    assert all("pbmc3k.h5ad" not in str(c["handoff"]) for c in ordinary)
    assert "未核实" in next(c for c in ordinary if c["unit_id"] == "unknown")["handoff"]["output"]
