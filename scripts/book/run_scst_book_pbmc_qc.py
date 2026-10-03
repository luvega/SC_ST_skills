"""Run the chapter 4 PBMC3K QC smoke test and write promotion artifacts.

The module keeps Scanpy imports inside the CLI path so lightweight tests can
exercise manifest writers without requiring the scientific stack.
"""

from __future__ import annotations

import argparse
import csv
import importlib.metadata
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIR = ROOT / "book" / "chapters" / "04-scrna-core-workflow"
REGISTRY = ROOT / "examples" / "scst_book_light_example_registry.md"
ARTIFACT_FILENAMES = {
    "qc_summary": "qc_summary.tsv",
    "parameter_manifest": "parameter_manifest.json",
    "object_audit": "object_audit.tsv",
    "validation_manifest": "validation_manifest.json",
    "smoke_log": "smoke_test.log",
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a minimal Scanpy PBMC3K QC smoke test for SCST chapter 4."
    )
    parser.add_argument("--case-id", default="scst-book-pbmc-qc")
    parser.add_argument(
        "--data-source",
        default="scanpy.datasets.pbmc3k",
        choices=["scanpy.datasets.pbmc3k"],
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "outputs" / "book" / "ch04" / "scst-book-pbmc-qc"),
    )
    parser.add_argument("--min-genes", type=int, default=200)
    parser.add_argument("--min-cells", type=int, default=3)
    parser.add_argument("--target-sum", type=float, default=10000)
    parser.add_argument("--n-top-genes", type=int, default=2000)
    parser.add_argument("--hvg-flavor", default="seurat")
    return parser.parse_args(argv)


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def relative_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def command_text(argv: list[str]) -> str:
    if argv:
        return "python " + " ".join(argv)
    return "python scripts/book/run_scst_book_pbmc_qc.py"


def package_versions(package_names: list[str]) -> dict[str, str]:
    versions: dict[str, str] = {}
    for name in package_names:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = "not-installed"
    return versions


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_tsv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, delimiter="\t")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def build_parameter_manifest(
    *,
    args: argparse.Namespace,
    output_dir: Path,
    runner_command: str,
    started_at: str,
    finished_at: str | None,
    versions: dict[str, str],
) -> dict[str, Any]:
    return {
        "case_id": args.case_id,
        "data_source": args.data_source,
        "runner": relative_path(Path(__file__)),
        "runner_command": runner_command,
        "started_at": started_at,
        "finished_at": finished_at,
        "cwd": relative_path(Path.cwd()),
        "output_dir": relative_path(output_dir),
        "package_versions": versions,
        "parameters": {
            "min_genes": args.min_genes,
            "min_cells": args.min_cells,
            "target_sum": args.target_sum,
            "n_top_genes": args.n_top_genes,
            "hvg_flavor": args.hvg_flavor,
        },
        "related_paths": {
            "chapter_body": relative_path(CHAPTER_DIR / "正文.md"),
            "chapter_index": relative_path(CHAPTER_DIR / "index.qmd"),
            "example_registry": relative_path(REGISTRY),
        },
    }


def build_qc_summary_rows(
    *,
    args: argparse.Namespace,
    input_cells: int,
    retained_cells: int,
    genes_retained: int,
    hvg_count: int,
    validation_status: str,
) -> list[dict[str, Any]]:
    return [
        {
            "case_id": args.case_id,
            "data_source": args.data_source,
            "input_cells": input_cells,
            "retained_cells": retained_cells,
            "filtered_cells_min_genes": input_cells - retained_cells,
            "genes_retained": genes_retained,
            "min_genes_threshold": args.min_genes,
            "min_cells_threshold": args.min_cells,
            "normalization_method": "sc.pp.normalize_total + sc.pp.log1p",
            "hvg_method": f"sc.pp.highly_variable_genes(flavor={args.hvg_flavor})",
            "hvg_count": hvg_count,
            "validation_status": validation_status,
        }
    ]


def build_object_audit_rows(
    *,
    args: argparse.Namespace,
    input_cells: int,
    retained_cells: int,
    input_genes: int,
    genes_retained: int,
    hvg_count: int,
    obs_columns: list[str],
    var_columns: list[str],
    validation_status: str,
) -> list[dict[str, Any]]:
    sample_fields = [
        field
        for field in ("sample", "sample_id", "batch", "donor", "chemistry")
        if field in obs_columns
    ]
    sample_status = "present" if sample_fields else "missing"
    sample_notes = (
        ",".join(sample_fields)
        if sample_fields
        else "Scanpy PBMC3K helper is treated as a single public example; sample metadata is not present."
    )
    min_gene_field = f"passes_min_genes_{args.min_genes}"
    qc_columns = [
        field
        for field in ("total_counts", "n_genes_by_counts", "pct_counts_mt")
        if field in obs_columns
    ]
    decision_columns = [field for field in (min_gene_field,) if field in obs_columns]
    return [
        {
            "field": "input_object",
            "value": f"AnnData input_cells={input_cells}; input_genes={input_genes}",
            "status": "present",
            "notes": "Loaded through scanpy.datasets.pbmc3k().",
        },
        {
            "field": "raw_counts_location",
            "value": 'adata.layers["counts"]',
            "status": "present",
            "notes": "Raw count matrix copied before filtering, normalization, and log transform.",
        },
        {
            "field": "qc_metric_columns",
            "value": ",".join(qc_columns),
            "status": "present" if len(qc_columns) == 3 else "partial",
            "notes": "Generated with sc.pp.calculate_qc_metrics().",
        },
        {
            "field": "decision_columns",
            "value": ",".join(decision_columns),
            "status": "present" if decision_columns else "missing",
            "notes": f"Records cells retained by min_genes >= {args.min_genes}.",
        },
        {
            "field": "normalized_layer",
            "value": "adata.X",
            "status": "present",
            "notes": f"Normalized to target_sum={args.target_sum:g} and log1p transformed.",
        },
        {
            "field": "hvg_field",
            "value": 'adata.var["highly_variable"]',
            "status": "present" if "highly_variable" in var_columns else "missing",
            "notes": f"HVG count={hvg_count}; requested n_top_genes={args.n_top_genes}.",
        },
        {
            "field": "sample_metadata_status",
            "value": sample_notes,
            "status": sample_status,
            "notes": "Missing sample metadata limits sample-specific QC interpretation.",
        },
        {
            "field": "retained_object_size",
            "value": f"retained_cells={retained_cells}; genes_retained={genes_retained}",
            "status": "present",
            "notes": "Object size after min-gene and min-cell filters.",
        },
        {
            "field": "validation_status",
            "value": validation_status,
            "status": validation_status,
            "notes": "Smoke status applies only to this runner artifact set.",
        },
    ]


def expected_output_paths(output_dir: Path) -> dict[str, str]:
    return {
        key: relative_path(output_dir / filename)
        for key, filename in ARTIFACT_FILENAMES.items()
    }


def output_checks(output_dir: Path) -> dict[str, dict[str, Any]]:
    checks: dict[str, dict[str, Any]] = {}
    for key, filename in ARTIFACT_FILENAMES.items():
        path = output_dir / filename
        checks[key] = {
            "path": relative_path(path),
            "exists": path.exists(),
            "non_empty": path.exists() and path.stat().st_size > 0,
        }
    return checks


def build_validation_manifest(
    *,
    args: argparse.Namespace,
    output_dir: Path,
    runner_command: str,
    started_at: str,
    finished_at: str,
    exit_code: int,
    validation_status: str,
    blockers: list[str],
) -> dict[str, Any]:
    return {
        "case_id": args.case_id,
        "validation_status": validation_status,
        "runner_command": runner_command,
        "started_at": started_at,
        "finished_at": finished_at,
        "exit_code": exit_code,
        "outputs": expected_output_paths(output_dir),
        "checks": output_checks(output_dir),
        "blockers": blockers,
        "smoke_log": relative_path(output_dir / ARTIFACT_FILENAMES["smoke_log"]),
    }


def write_smoke_log(
    *,
    path: Path,
    runner_command: str,
    started_at: str,
    finished_at: str,
    exit_code: int,
    versions: dict[str, str],
    messages: list[str],
    checks: dict[str, dict[str, Any]],
    blockers: list[str],
) -> None:
    lines = [
        "SCST chapter 4 PBMC QC smoke test",
        f"command: {runner_command}",
        f"started_at: {started_at}",
        f"finished_at: {finished_at}",
        f"exit_code: {exit_code}",
        "",
        "package_versions:",
    ]
    lines.extend(f"- {name}: {version}" for name, version in versions.items())
    lines.extend(["", "stdout_summary:"])
    lines.extend(f"- {message}" for message in messages)
    lines.extend(["", "stderr_summary:"])
    lines.extend(f"- {blocker}" for blocker in blockers)
    if not blockers:
        lines.append("- none")
    lines.extend(["", "output_checks:"])
    for key, check in checks.items():
        lines.append(
            f"- {key}: path={check['path']}; exists={check['exists']}; "
            f"non_empty={check['non_empty']}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_scanpy_qc(args: argparse.Namespace, output_dir: Path) -> dict[str, Any]:
    import scanpy as sc

    adata = sc.datasets.pbmc3k()
    input_cells = int(adata.n_obs)
    input_genes = int(adata.n_vars)
    adata.var["mt"] = adata.var_names.astype(str).str.startswith("MT-")
    sc.pp.calculate_qc_metrics(
        adata,
        qc_vars=["mt"],
        percent_top=None,
        log1p=False,
        inplace=True,
    )
    adata.layers["counts"] = adata.X.copy()

    min_gene_field = f"passes_min_genes_{args.min_genes}"
    adata.obs[min_gene_field] = adata.obs["n_genes_by_counts"] >= args.min_genes
    adata = adata[adata.obs[min_gene_field]].copy()
    retained_cells = int(adata.n_obs)

    sc.pp.filter_genes(adata, min_cells=args.min_cells)
    genes_retained = int(adata.n_vars)
    sc.pp.normalize_total(adata, target_sum=args.target_sum)
    sc.pp.log1p(adata)
    sc.pp.highly_variable_genes(
        adata,
        n_top_genes=args.n_top_genes,
        flavor=args.hvg_flavor,
    )
    hvg_count = int(adata.var["highly_variable"].sum())

    qc_rows = build_qc_summary_rows(
        args=args,
        input_cells=input_cells,
        retained_cells=retained_cells,
        genes_retained=genes_retained,
        hvg_count=hvg_count,
        validation_status="smoke-tested",
    )
    object_rows = build_object_audit_rows(
        args=args,
        input_cells=input_cells,
        retained_cells=retained_cells,
        input_genes=input_genes,
        genes_retained=genes_retained,
        hvg_count=hvg_count,
        obs_columns=list(adata.obs.columns),
        var_columns=list(adata.var.columns),
        validation_status="smoke-tested",
    )
    write_tsv(
        output_dir / ARTIFACT_FILENAMES["qc_summary"],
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
    write_tsv(
        output_dir / ARTIFACT_FILENAMES["object_audit"],
        object_rows,
        ["field", "value", "status", "notes"],
    )
    return {
        "input_cells": input_cells,
        "retained_cells": retained_cells,
        "input_genes": input_genes,
        "genes_retained": genes_retained,
        "hvg_count": hvg_count,
        "qc_metric_columns": ["total_counts", "n_genes_by_counts", "pct_counts_mt"],
    }


def run(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    started_at = utc_timestamp()
    runner_argv = sys.argv if argv is None else [relative_path(Path(__file__)), *argv]
    runner_command = command_text(runner_argv)
    versions = package_versions(["python", "scanpy", "anndata", "pandas", "numpy", "scipy"])
    versions["python"] = sys.version.split()[0]
    messages: list[str] = []
    blockers: list[str] = []
    exit_code = 0
    validation_status = "smoke-tested"

    try:
        messages.append(f"case_id={args.case_id}")
        messages.append(f"data_source={args.data_source}")
        messages.append(f"output_dir={relative_path(output_dir)}")
        stats = run_scanpy_qc(args, output_dir)
        messages.append(
            "loaded_and_processed="
            f"input_cells={stats['input_cells']}; "
            f"retained_cells={stats['retained_cells']}; "
            f"genes_retained={stats['genes_retained']}; "
            f"hvg_count={stats['hvg_count']}"
        )
    except Exception as exc:  # pragma: no cover - exercised through smoke command
        exit_code = 1
        validation_status = "smoke-planned"
        blockers.append(f"{type(exc).__name__}: {exc}")
        blockers.append(traceback.format_exc())

    finished_at = utc_timestamp()
    parameter_manifest = build_parameter_manifest(
        args=args,
        output_dir=output_dir,
        runner_command=runner_command,
        started_at=started_at,
        finished_at=finished_at,
        versions=versions,
    )
    write_json(output_dir / ARTIFACT_FILENAMES["parameter_manifest"], parameter_manifest)

    validation_manifest = build_validation_manifest(
        args=args,
        output_dir=output_dir,
        runner_command=runner_command,
        started_at=started_at,
        finished_at=finished_at,
        exit_code=exit_code,
        validation_status=validation_status,
        blockers=blockers,
    )
    write_json(output_dir / ARTIFACT_FILENAMES["validation_manifest"], validation_manifest)
    checks = output_checks(output_dir)
    write_smoke_log(
        path=output_dir / ARTIFACT_FILENAMES["smoke_log"],
        runner_command=runner_command,
        started_at=started_at,
        finished_at=finished_at,
        exit_code=exit_code,
        versions=versions,
        messages=messages,
        checks=checks,
        blockers=blockers,
    )
    validation_manifest = build_validation_manifest(
        args=args,
        output_dir=output_dir,
        runner_command=runner_command,
        started_at=started_at,
        finished_at=finished_at,
        exit_code=exit_code,
        validation_status=validation_status,
        blockers=blockers,
    )
    write_json(output_dir / ARTIFACT_FILENAMES["validation_manifest"], validation_manifest)
    checks = output_checks(output_dir)
    write_smoke_log(
        path=output_dir / ARTIFACT_FILENAMES["smoke_log"],
        runner_command=runner_command,
        started_at=started_at,
        finished_at=finished_at,
        exit_code=exit_code,
        versions=versions,
        messages=messages,
        checks=checks,
        blockers=blockers,
    )

    print(f"validation_status={validation_status}")
    print(f"output_dir={relative_path(output_dir)}")
    for key, check in checks.items():
        print(f"{key}: exists={check['exists']} non_empty={check['non_empty']}")
    if blockers:
        print("blockers recorded in validation_manifest.json and smoke_test.log", file=sys.stderr)
    return exit_code


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
