from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "scripts" / "book" / "run_scst_book_pbmc_qc.py"


def load_runner():
    spec = importlib.util.spec_from_file_location("run_scst_book_pbmc_qc", RUNNER_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_args(output_dir: Path) -> argparse.Namespace:
    return argparse.Namespace(
        case_id="scst-book-pbmc-qc",
        data_source="scanpy.datasets.pbmc3k",
        output_dir=str(output_dir),
        min_genes=200,
        min_cells=3,
        target_sum=10000,
        n_top_genes=2000,
        hvg_flavor="seurat",
    )


def test_parameter_manifest_writer_records_runner_contract(tmp_path):
    runner = load_runner()
    args = make_args(tmp_path / "out")
    output_dir = Path(args.output_dir)

    manifest = runner.build_parameter_manifest(
        args=args,
        output_dir=output_dir,
        runner_command="python scripts/book/run_scst_book_pbmc_qc.py",
        started_at="2026-07-07T00:00:00+00:00",
        finished_at="2026-07-07T00:01:00+00:00",
        versions={"python": "3.11.0", "scanpy": "not-installed"},
    )
    path = output_dir / "parameter_manifest.json"
    runner.write_json(path, manifest)

    loaded = json.loads(path.read_text(encoding="utf-8"))
    assert loaded["case_id"] == "scst-book-pbmc-qc"
    assert loaded["data_source"] == "scanpy.datasets.pbmc3k"
    assert loaded["parameters"]["min_genes"] == 200
    assert loaded["parameters"]["n_top_genes"] == 2000
    assert "chapter_index" in loaded["related_paths"]


def test_command_text_keeps_runner_path():
    runner = load_runner()

    command = runner.command_text(
        [
            "scripts/book/run_scst_book_pbmc_qc.py",
            "--case-id",
            "scst-book-pbmc-qc",
        ]
    )

    assert command.startswith("python scripts/book/run_scst_book_pbmc_qc.py")


def test_qc_summary_and_object_audit_tsv_schemas(tmp_path):
    runner = load_runner()
    args = make_args(tmp_path / "out")
    output_dir = Path(args.output_dir)

    qc_rows = runner.build_qc_summary_rows(
        args=args,
        input_cells=2700,
        retained_cells=2638,
        genes_retained=13714,
        hvg_count=2000,
        validation_status="smoke-tested",
    )
    qc_path = output_dir / "qc_summary.tsv"
    runner.write_tsv(
        qc_path,
        qc_rows,
        [
            "case_id",
            "data_source",
            "input_cells",
            "retained_cells",
            "filtered_cells_min_genes",
            "genes_retained",
            "min_genes_threshold",
            "min_cells_threshold",
            "normalization_method",
            "hvg_method",
            "hvg_count",
            "validation_status",
        ],
    )

    with qc_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    assert rows[0]["filtered_cells_min_genes"] == "62"
    assert rows[0]["validation_status"] == "smoke-tested"

    object_rows = runner.build_object_audit_rows(
        args=args,
        input_cells=2700,
        retained_cells=2638,
        input_genes=32738,
        genes_retained=13714,
        hvg_count=2000,
        obs_columns=[
            "total_counts",
            "n_genes_by_counts",
            "pct_counts_mt",
            "passes_min_genes_200",
        ],
        var_columns=["highly_variable"],
        validation_status="smoke-tested",
    )
    sample_row = next(row for row in object_rows if row["field"] == "sample_metadata_status")
    assert sample_row["status"] == "missing"
    assert any(row["field"] == "validation_status" for row in object_rows)


def test_validation_manifest_checks_all_required_artifacts(tmp_path):
    runner = load_runner()
    args = make_args(tmp_path / "out")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True)
    for filename in runner.ARTIFACT_FILENAMES.values():
        (output_dir / filename).write_text("artifact\n", encoding="utf-8")

    manifest = runner.build_validation_manifest(
        args=args,
        output_dir=output_dir,
        runner_command="python scripts/book/run_scst_book_pbmc_qc.py",
        started_at="2026-07-07T00:00:00+00:00",
        finished_at="2026-07-07T00:01:00+00:00",
        exit_code=0,
        validation_status="smoke-tested",
        blockers=[],
    )

    assert set(manifest["outputs"]) == set(runner.ARTIFACT_FILENAMES)
    assert manifest["validation_status"] == "smoke-tested"
    assert all(check["exists"] for check in manifest["checks"].values())
    assert all(check["non_empty"] for check in manifest["checks"].values())
