"""Catalog newly added SCIO source materials and code-bearing files.

The script is a maintenance gate, not an ingest tool. It scans source and
curated layers, compares them with a previous local baseline, and writes a
machine-readable diff plus a Markdown report that can drive later SCST skill,
wiki, pattern, and book updates.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "outputs" / "maintenance" / "material_inventory"
DEFAULT_BASELINE = OUTPUT_DIR / "material_inventory_baseline.json"
DEFAULT_INCLUDE_ROOTS = [
    "materials/raw",
    "materials/markdown",
    "media",
    "knowledge/sources",
    "patterns",
    "examples",
    "book",
]

SKIP_DIR_NAMES = {
    ".git",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".quarto",
    ".jupyter_cache",
    "__pycache__",
    "_book",
    ".venv",
    "venv",
    "outputs",
    "runtime_readiness",
    "resource_readiness",
}

CODE_SUFFIXES = {".r", ".py", ".sh", ".bash", ".R", ".Rmd", ".qmd", ".ipynb"}
MARKDOWN_SUFFIXES = {".md", ".markdown", ".qmd", ".Rmd"}
TEXT_SUFFIXES = {
    ".R",
    ".Rmd",
    ".bash",
    ".bib",
    ".csv",
    ".json",
    ".jsonl",
    ".md",
    ".markdown",
    ".py",
    ".qmd",
    ".sh",
    ".toml",
    ".tsv",
    ".txt",
    ".yaml",
    ".yml",
}

KIND_BY_SUFFIX = {
    ".pdf": "pdf",
    ".ppt": "slide",
    ".pptx": "slide",
    ".doc": "document",
    ".docx": "document",
    ".xls": "table",
    ".xlsx": "table",
    ".csv": "table",
    ".tsv": "table",
    ".h5": "data",
    ".h5ad": "data",
    ".h5seurat": "data",
    ".rds": "data",
    ".mtx": "matrix",
    ".loom": "data",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".svg": "image",
    ".tif": "image",
    ".tiff": "image",
    ".mp4": "video",
    ".mov": "video",
    ".avi": "video",
    ".zip": "archive",
    ".tar": "archive",
    ".gz": "archive",
    ".rar": "archive",
    ".7z": "archive",
    ".json": "manifest",
    ".jsonl": "manifest",
    ".ipynb": "notebook",
    ".md": "markdown",
    ".qmd": "book-chapter",
    ".Rmd": "rmarkdown",
    ".R": "code",
    ".r": "code",
    ".py": "code",
    ".sh": "code",
    ".bash": "code",
}

LANGUAGE_BY_SUFFIX = {
    ".R": "r",
    ".r": "r",
    ".Rmd": "rmarkdown",
    ".py": "python",
    ".ipynb": "notebook",
    ".sh": "shell",
    ".bash": "shell",
    ".qmd": "quarto",
    ".md": "markdown",
}

PLATFORM_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("Scanpy/AnnData", ("scanpy", "anndata", "h5ad", "squidpy", "sc.pp", "sc.tl")),
    ("Seurat", ("seurat", "findclusters", "findmarkers", "sctransform", "runumap")),
    (
        "SingleCellExperiment/SpatialExperiment",
        ("singlecellexperiment", "spatialexperiment", "summarizedexperiment", "scran", "scater"),
    ),
    ("Visium/Visium HD", ("visium", "space ranger", "spaceranger", "10x hd", "visium hd")),
    ("Xenium", ("xenium", "xenium ranger")),
    ("CosMx", ("cosmx", "nanostring")),
    ("CODEX/IMC", ("codex", "imc", "mcmicro")),
    ("RCTD/spacexr", ("rctd", "spacexr")),
    ("cell2location", ("cell2location",)),
    ("CellChat/communication", ("cellchat", "commot", "cellphonedb", "nichenet", "ligand", "receptor")),
]

MODEL_RULES: dict[str, tuple[str, ...]] = {
    "fastq-to-count": (
        "fastq",
        "bcl",
        "cell ranger",
        "cellranger",
        "space ranger",
        "spaceranger",
        "xenium ranger",
        "starsolo",
        "kallisto",
        "bustools",
        "kb-python",
        "alevin",
        "salmon",
        "nf-core",
        "nextflow",
        "snakemake",
    ),
    "post-count-qc-annotation-umap": (
        "qc",
        "quality",
        "filter",
        "mitochond",
        "doublet",
        "ambient",
        "normalize",
        "highly_variable",
        "variable features",
        "pca",
        "umap",
        "cluster",
        "annotation",
        "singler",
        "marker",
        "anndata",
        "seurat",
        "singlecellexperiment",
    ),
    "downstream-statistics": (
        "pseudobulk",
        "differential",
        "findmarkers",
        "deconvolution",
        "rctd",
        "cell2location",
        "cellchat",
        "commot",
        "nichenet",
        "trajectory",
        "pseudotime",
        "cnv",
        "infercnv",
        "copykat",
        "spatial domain",
        "hotspot",
        "survival",
        "prognosis",
    ),
}


@dataclass(frozen=True)
class InventoryEntry:
    path: str
    source_layer: str
    material_kind: str
    suffix: str
    size_bytes: int
    mtime_ns: int
    sha256: str | None
    language: str
    three_row_model: str
    platforms: list[str]
    recommended_actions: list[str]


def rel(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def should_skip_dir(path: Path) -> bool:
    return any(part in SKIP_DIR_NAMES for part in path.parts)


def iter_files(root: Path, include_roots: Iterable[str]) -> Iterable[Path]:
    for include in include_roots:
        base = root / include
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_dir():
                continue
            if should_skip_dir(path.relative_to(root)):
                continue
            yield path


def read_sample(path: Path, max_bytes: int = 65536) -> str:
    if path.suffix not in TEXT_SUFFIXES:
        return ""
    try:
        data = path.read_bytes()[:max_bytes]
    except OSError:
        return ""
    return data.decode("utf-8", errors="ignore")


def sha256_or_none(path: Path, max_hash_bytes: int) -> str | None:
    try:
        size = path.stat().st_size
    except OSError:
        return None
    if max_hash_bytes < 0 or size > max_hash_bytes:
        return None
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        return None
    return digest.hexdigest()


def source_layer_for(relative_path: str) -> str:
    if relative_path.startswith("materials/raw/"):
        return "raw-source"
    if relative_path.startswith("materials/markdown/"):
        return "derived-markdown"
    if relative_path.startswith("media/"):
        return "media-raw"
    if relative_path.startswith("knowledge/sources/"):
        return "source-summary"
    if relative_path.startswith("patterns/"):
        return "code-pattern"
    if relative_path.startswith("examples/"):
        return "example-case"
    if relative_path.startswith("book/"):
        return "book-public"
    return "other"


def material_kind_for(path: Path) -> str:
    name = path.name.lower()
    suffix = path.suffix
    if "manifest" in name or name.endswith("_index.md") or name == "index.md":
        return "manifest"
    return KIND_BY_SUFFIX.get(suffix, "other")


def language_for(path: Path, sample: str) -> str:
    language = LANGUAGE_BY_SUFFIX.get(path.suffix, "")
    if language:
        return language
    lowered = sample.lower()
    if "library(" in lowered or "<-" in sample:
        return "r"
    if re.search(r"(^|\n)\s*(import|from)\s+[A-Za-z_]", sample):
        return "python"
    if re.search(r"(^|\n)\s*(#!/bin/(bash|sh)|conda |mamba |wget |curl )", sample):
        return "shell"
    return ""


def platform_tags(text: str) -> list[str]:
    lowered = text.lower()
    return [label for label, terms in PLATFORM_RULES if any(term in lowered for term in terms)]


def three_row_model(text: str, kind: str) -> str:
    lowered = text.lower()
    scores = {
        model: sum(1 for term in terms if term in lowered)
        for model, terms in MODEL_RULES.items()
    }
    if max(scores.values(), default=0) == 0:
        if kind in {"pdf", "slide", "video", "document", "archive", "image"}:
            return "source-provenance"
        return "unclassified"
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[0][0]


def recommended_actions(layer: str, kind: str, model: str, language: str) -> list[str]:
    actions: list[str] = []
    if layer in {"raw-source", "media-raw"}:
        actions.append("update source manifest and knowledge/sources summary")
    if layer == "derived-markdown":
        actions.append("verify derived link/provenance and update materials/markdown/_index.md")
    if kind in {"code", "notebook", "rmarkdown"} or language in {"r", "python", "shell", "notebook"}:
        actions.append("run or refresh code library extraction")
        actions.append("classify as source snippet or pattern seed; do not mark validated")
    if layer == "book-public":
        actions.append("run book structure validation")
    if layer in {"code-pattern", "example-case"}:
        actions.append("check frontmatter source_files, relations, and validation status")
    if model == "fastq-to-count":
        actions.append("route through FASTQ-to-count lane")
    elif model == "post-count-qc-annotation-umap":
        actions.append("route through post-count QC/annotation/UMAP lane")
    elif model == "downstream-statistics":
        actions.append("route through downstream statistics lane")
    if not actions:
        actions.append("review manually before updating scst source-map")
    return sorted(dict.fromkeys(actions))


def entry_for(path: Path, root: Path, max_hash_bytes: int) -> InventoryEntry:
    relative_path = rel(path, root)
    stat = path.stat()
    sample = read_sample(path)
    kind = material_kind_for(path)
    layer = source_layer_for(relative_path)
    searchable_text = f"{relative_path}\n{sample[:20000]}"
    language = language_for(path, sample)
    model = three_row_model(searchable_text, kind)
    return InventoryEntry(
        path=relative_path,
        source_layer=layer,
        material_kind=kind,
        suffix=path.suffix.lower(),
        size_bytes=stat.st_size,
        mtime_ns=stat.st_mtime_ns,
        sha256=sha256_or_none(path, max_hash_bytes),
        language=language,
        three_row_model=model,
        platforms=platform_tags(searchable_text),
        recommended_actions=recommended_actions(layer, kind, model, language),
    )


def build_snapshot(root: Path, include_roots: list[str], max_hash_bytes: int) -> dict:
    entries = [
        asdict(entry_for(path, root, max_hash_bytes))
        for path in iter_files(root, include_roots)
    ]
    entries.sort(key=lambda row: row["path"])
    return {
        "version": 1,
        "generated_at": now_iso(),
        "root": str(root),
        "include_roots": include_roots,
        "entries": entries,
    }


def load_snapshot(path: Path) -> dict:
    if not path.exists():
        return {"version": 1, "generated_at": None, "entries": []}
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprint(entry: dict) -> str:
    if entry.get("sha256"):
        return f"sha256:{entry['sha256']}"
    return f"size-mtime:{entry.get('size_bytes')}:{entry.get('mtime_ns')}"


def diff_snapshots(current: dict, baseline: dict) -> dict:
    current_by_path = {entry["path"]: entry for entry in current.get("entries", [])}
    baseline_by_path = {entry["path"]: entry for entry in baseline.get("entries", [])}
    new_paths = sorted(set(current_by_path) - set(baseline_by_path))
    removed_paths = sorted(set(baseline_by_path) - set(current_by_path))
    changed_paths = sorted(
        path
        for path in set(current_by_path) & set(baseline_by_path)
        if fingerprint(current_by_path[path]) != fingerprint(baseline_by_path[path])
    )
    return {
        "new": [current_by_path[path] for path in new_paths],
        "changed": [
            {
                "path": path,
                "before": baseline_by_path[path],
                "after": current_by_path[path],
            }
            for path in changed_paths
        ],
        "removed": [baseline_by_path[path] for path in removed_paths],
    }


def count_by(entries: list[dict], key: str) -> dict[str, int]:
    return dict(sorted(Counter(str(entry.get(key, "")) for entry in entries).items()))


def summary_for(snapshot: dict, diff: dict, baseline_path: Path) -> dict:
    entries = snapshot.get("entries", [])
    new_entries = diff["new"]
    changed_after = [item["after"] for item in diff["changed"]]
    return {
        "generated_at": snapshot.get("generated_at"),
        "baseline": str(baseline_path),
        "baseline_exists": baseline_path.exists(),
        "total_files": len(entries),
        "new_files": len(diff["new"]),
        "changed_files": len(diff["changed"]),
        "removed_files": len(diff["removed"]),
        "current_by_layer": count_by(entries, "source_layer"),
        "current_by_kind": count_by(entries, "material_kind"),
        "new_by_layer": count_by(new_entries, "source_layer"),
        "new_by_kind": count_by(new_entries, "material_kind"),
        "new_by_three_row_model": count_by(new_entries + changed_after, "three_row_model"),
    }


def table_from_counts(counts: dict[str, int]) -> list[str]:
    if not counts:
        return ["_None._"]
    lines = ["| Item | Count |", "|:---|---:|"]
    for key, value in counts.items():
        lines.append(f"| `{key}` | {value} |")
    return lines


def entry_table(entries: list[dict], max_items: int) -> list[str]:
    if not entries:
        return ["_None._"]
    lines = [
        "| Path | Layer | Kind | Three-row model | Platform tags | Recommended actions |",
        "|:---|:---|:---|:---|:---|:---|",
    ]
    for entry in entries[:max_items]:
        platforms = ", ".join(f"`{tag}`" for tag in entry.get("platforms", [])) or "-"
        actions = "; ".join(entry.get("recommended_actions", []))
        lines.append(
            f"| `{entry['path']}` | `{entry['source_layer']}` | `{entry['material_kind']}` | "
            f"`{entry['three_row_model']}` | {platforms} | {actions} |"
        )
    if len(entries) > max_items:
        lines.append(f"| _Truncated_ | | | | | Showing {max_items} of {len(entries)} entries. |")
    return lines


def changed_table(changed: list[dict], max_items: int) -> list[str]:
    if not changed:
        return ["_None._"]
    rows = []
    for item in changed[:max_items]:
        after = item["after"]
        rows.append(
            {
                "path": item["path"],
                "source_layer": after["source_layer"],
                "material_kind": after["material_kind"],
                "three_row_model": after["three_row_model"],
                "platforms": after["platforms"],
                "recommended_actions": after["recommended_actions"],
            }
        )
    return entry_table(rows, max_items)


def render_report(summary: dict, diff: dict, max_items: int) -> str:
    lines = [
        "# SCST New Material Inventory Report",
        "",
        f"- Generated at: `{summary['generated_at']}`",
        f"- Baseline: `{summary['baseline']}`",
        f"- Baseline exists: `{summary['baseline_exists']}`",
        f"- Total scanned files: {summary['total_files']}",
        f"- New / changed / removed: {summary['new_files']} / {summary['changed_files']} / {summary['removed_files']}",
        "",
    ]
    if not summary["baseline_exists"]:
        lines.extend(
            [
                "> No baseline was found. Current files are treated as new. Run with `--write-baseline` after reviewing this report to initialize future diffs.",
                "",
            ]
        )
    lines.extend(["## Current Files By Layer", "", *table_from_counts(summary["current_by_layer"]), ""])
    lines.extend(["## Current Files By Kind", "", *table_from_counts(summary["current_by_kind"]), ""])
    lines.extend(["## New Files By Three-Row Model", "", *table_from_counts(summary["new_by_three_row_model"]), ""])
    lines.extend(["## New Files", "", *entry_table(diff["new"], max_items), ""])
    lines.extend(["## Changed Files", "", *changed_table(diff["changed"], max_items), ""])
    lines.extend(["## Removed Files", "", *entry_table(diff["removed"], max_items), ""])
    lines.extend(
        [
            "## Update Gate",
            "",
            "Use this report as the intake checklist before editing `scst/`:",
            "",
            "1. Update source manifests and `knowledge/sources/` for new raw or derived materials.",
            "2. Refresh code-library extraction for new R/Python/Shell/Notebook files.",
            "3. Promote only reviewed patterns or smoke-tested examples; leave source code as unvalidated otherwise.",
            "4. Update `scst/references/source-map.md` only after source counts and entry points are reconciled.",
            "5. Run SCIO, book, test, and skill validators before publishing.",
            "",
        ]
    )
    return "\n".join(lines)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root to scan.")
    parser.add_argument(
        "--include",
        action="append",
        dest="include_roots",
        help="Relative root to include. Repeat to override defaults.",
    )
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE, help="Baseline snapshot JSON.")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR, help="Directory for report outputs.")
    parser.add_argument(
        "--hash-bytes",
        type=int,
        default=1024 * 1024,
        help="Hash files up to this size in bytes; use -1 to disable hashing.",
    )
    parser.add_argument("--max-report-items", type=int, default=200, help="Maximum rows per report table.")
    parser.add_argument("--write-report", action="store_true", help="Write current snapshot, diff JSON, and Markdown report.")
    parser.add_argument("--write-baseline", action="store_true", help="Replace the baseline with the current snapshot.")
    parser.add_argument("--json", action="store_true", help="Print summary as JSON.")
    parser.add_argument("--fail-on-diff", action="store_true", help="Exit 1 when new, changed, or removed files are found.")
    return parser


def run(args: argparse.Namespace) -> tuple[dict, dict, dict]:
    root = args.root.resolve()
    include_roots = args.include_roots or DEFAULT_INCLUDE_ROOTS
    baseline_path = args.baseline if args.baseline.is_absolute() else root / args.baseline
    output_dir = args.output_dir if args.output_dir.is_absolute() else root / args.output_dir
    current = build_snapshot(root, include_roots, args.hash_bytes)
    baseline = load_snapshot(baseline_path)
    diff = diff_snapshots(current, baseline)
    summary = summary_for(current, diff, baseline_path)

    if args.write_report:
        write_json(output_dir / "material_inventory_current.json", current)
        write_json(output_dir / "material_inventory_diff.json", {"summary": summary, **diff})
        report = render_report(summary, diff, args.max_report_items)
        (output_dir / "new_materials_report.md").write_text(report, encoding="utf-8")
    if args.write_baseline:
        write_json(baseline_path, current)
    return summary, current, diff


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    summary, _current, _diff = run(args)
    if args.json or not args.write_report:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.fail_on_diff and (
        summary["new_files"] or summary["changed_files"] or summary["removed_files"]
    ):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
