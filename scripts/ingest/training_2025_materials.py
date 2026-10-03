"""Ingest 2025 single-cell/spatial training materials with MinerU.

Raw training PDFs and source code stay in the source folder. Videos are moved
to ``media/videos`` and ignored by git. MinerU Markdown and SCIO indexes are
generated under ``materials/markdown/training_2025`` and the wiki layers.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
TRAINING_DIR = ROOT / "materials" / "2025年单细胞空间培训"
MARKDOWN_ROOT = ROOT / "materials" / "markdown" / "training_2025"
MINERU_ROOT = MARKDOWN_ROOT / "mineru"
VIDEO_ROOT = ROOT / "media" / "videos" / "2025年单细胞空间培训"
STAGING_ROOT = ROOT / "outputs" / "training_2025" / "mineru_staging"
REFERENCES_DIR = ROOT / "references"
PDF_MANIFEST = MARKDOWN_ROOT / "pdf_manifest.json"
RUNS_JSONL = MARKDOWN_ROOT / "mineru_runs.jsonl"
INVENTORY_MANIFEST = MARKDOWN_ROOT / "inventory_manifest.json"
EXTRACTED_INFO = MARKDOWN_ROOT / "extracted_info.json"
CODE_MANIFEST = MARKDOWN_ROOT / "code_manifest.jsonl"
VIDEO_MANIFEST = REFERENCES_DIR / "training_2025_video_manifest.csv"
RETRY_MANIFEST = MARKDOWN_ROOT / "mineru_retry_manifest.json"
RETRY_NOTE = REFERENCES_DIR / "training_2025_mineru_retry_plan.md"

CODE_EXTENSIONS = {".py", ".r", ".ipynb", ".sh", ".csv", ".pptx"}
INDEXED_EXTENSIONS = {".pdf", ".mp4", *CODE_EXTENSIONS}

METHOD_RULES = {
    "Scanpy": ("scanpy", "anndata", "pp.", "tl.", "pl."),
    "Seurat": ("seurat", "seuratobject"),
    "SingleCellExperiment": ("singlecellexperiment", "sce"),
    "SpatialExperiment": ("spatialexperiment", "spe"),
    "AnnData": ("anndata", "h5ad"),
    "RCTD": ("rctd",),
    "cell2location": ("cell2location",),
    "iStar": ("istar",),
    "Spotiphy": ("spotiphy",),
    "COMMOT": ("commot",),
    "SpaGene": ("spagene",),
    "BANKSY": ("banksy",),
    "Hotspot": ("hotspot",),
    "scVelo": ("scvelo", "velocity"),
    "CellChat": ("cellchat",),
    "NicheNet": ("nichenet",),
    "CNV": ("cnv", "copy number"),
    "NMF": ("nmf", "cnmf"),
    "Cellpose": ("cellpose",),
    "Xenium": ("xenium",),
    "CosMx": ("cosmx",),
    "CODEX": ("codex",),
    "Visium": ("visium",),
    "10X HD": ("10x hd", "visium hd", "hd"),
}

TASK_RULES = {
    "qc": ("qc", "quality control", "质控", "过滤"),
    "normalization": ("normalization", "normalize", "标准化", "归一化"),
    "feature-selection": ("feature selection", "hvg", "高变", "variable gene"),
    "dimensionality-reduction": ("umap", "tsne", "pca", "降维"),
    "clustering": ("cluster", "leiden", "louvain", "聚类"),
    "annotation": ("annotation", "annotat", "注释", "cell type", "细胞类型"),
    "deconvolution": ("deconvolution", "rctd", "cell2location", "解卷积"),
    "communication": ("communication", "cell-cell", "通讯", "ligand", "receptor"),
    "cnv": ("cnv", "copy number", "拷贝数"),
    "niche": ("niche", "neighborhood", "邻域", "微环境"),
    "trajectory": ("trajectory", "velocity", "pseudotime", "轨迹"),
    "differential": ("differential", "差异", "enrichment", "富集"),
    "visualization": ("plot", "figure", "visual", "可视化", "umap"),
    "spatial-domain": ("spatial domain", "空间域", "domain"),
}

DATA_TYPE_RULES = {
    "single-cell": ("single-cell", "single cell", "scrna", "snrna", "anndata", "singlecellexperiment", "单细胞", "单核"),
    "spatial-transcriptomics": ("spatial", "visium", "xenium", "cosmx", "stereo", "空间"),
    "spatial-proteomics": ("codex", "imc", "空间蛋白", "proteomics"),
    "multi-omics": ("multi-omic", "multiomics", "多组学", "atac", "wes"),
    "10x-hd": ("10x hd", "visium hd", "hd"),
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def win_long_path(path: Path) -> str:
    text = str(path.absolute())
    if os.name == "nt" and not text.startswith("\\\\?\\"):
        return "\\\\?\\" + text
    return text


def safe_stat(path: Path) -> os.stat_result:
    return os.stat(win_long_path(path))


def safe_is_file(path: Path) -> bool:
    try:
        return stat.S_ISREG(safe_stat(path).st_mode)
    except OSError:
        return False


def safe_size(path: Path) -> int:
    return safe_stat(path).st_size


def rel(path: Path, project_root: Path = ROOT) -> str:
    try:
        return path.absolute().relative_to(project_root.absolute()).as_posix()
    except ValueError:
        return path.absolute().as_posix()


def safe_slug(value: str, max_len: int = 90) -> str:
    value = re.sub(r"\.[A-Za-z0-9]+$", "", value)
    value = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff._-]+", "-", value.strip())
    value = re.sub(r"-+", "-", value).strip("-._")
    return (value or "item")[:max_len].strip("-._") or "item"


def ensure_dirs() -> None:
    for path in (MARKDOWN_ROOT, MINERU_ROOT, REFERENCES_DIR, VIDEO_ROOT):
        path.mkdir(parents=True, exist_ok=True)


def course_from_path(path: Path, training_root: Path) -> str:
    try:
        parts = path.relative_to(training_root).parts
    except ValueError:
        return "external"
    if len(parts) <= 1:
        return "root"
    return parts[0]


def group_from_path(path: Path, training_root: Path) -> str:
    course = course_from_path(path, training_root)
    if course == "参考文献":
        return "reference"
    if course == "root":
        return "overview"
    return "course"


def file_record(path: Path, training_root: Path, project_root: Path) -> dict:
    return {
        "path": rel(path, project_root),
        "source_relative_path": path.relative_to(training_root).as_posix(),
        "extension": path.suffix.lower(),
        "size_bytes": safe_size(path),
        "course": course_from_path(path, training_root),
        "group": group_from_path(path, training_root),
    }


def iter_files_by_extensions(training_root: Path, extensions: Iterable[str]) -> list[Path]:
    files: dict[str, Path] = {}
    for ext in extensions:
        for path in training_root.rglob(f"*{ext}"):
            if safe_is_file(path):
                files[str(path.absolute()).lower()] = path
    return sorted(files.values())


def scan_inventory(training_root: Path = TRAINING_DIR, project_root: Path = ROOT) -> dict:
    files = iter_files_by_extensions(training_root, INDEXED_EXTENSIONS)
    counts: dict[str, int] = {}
    records: list[dict] = []
    by_group: dict[str, dict[str, int]] = {}
    for path in sorted(files):
        ext = path.suffix.lower()
        counts[ext] = counts.get(ext, 0) + 1
        rec = file_record(path, training_root, project_root)
        records.append(rec)
        group = rec["group"]
        by_group.setdefault(group, {"files": 0, "pdfs": 0, "videos": 0, "code": 0})
        by_group[group]["files"] += 1
        if ext == ".pdf":
            by_group[group]["pdfs"] += 1
        elif ext == ".mp4":
            by_group[group]["videos"] += 1
        elif ext in CODE_EXTENSIONS:
            by_group[group]["code"] += 1
    pdfs = [record for record in records if record["extension"] == ".pdf"]
    videos = [record for record in records if record["extension"] == ".mp4"]
    code = [record for record in records if record["extension"] in CODE_EXTENSIONS]
    return {
        "generated_at": utc_now(),
        "training_root": rel(training_root, project_root),
        "counts": dict(sorted(counts.items())),
        "pdf_count": len(pdfs),
        "video_count": len(videos),
        "code_count": len(code),
        "pdf_size_bytes": sum(item["size_bytes"] for item in pdfs),
        "video_size_bytes": sum(item["size_bytes"] for item in videos),
        "code_size_bytes": sum(item["size_bytes"] for item in code),
        "large_pdf_count_gt_10mb": sum(1 for item in pdfs if item["size_bytes"] > 10 * 1024 * 1024),
        "by_group": by_group,
        "files": records,
    }


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_video_plan(training_root: Path = TRAINING_DIR, video_root: Path = VIDEO_ROOT, project_root: Path = ROOT) -> list[dict]:
    rows: list[dict] = []
    for video in sorted(training_root.rglob("*.mp4")):
        relative = video.relative_to(training_root)
        target = video_root / relative
        rows.append(
            {
                "original_path": rel(video, project_root),
                "new_path": rel(target, project_root),
                "size_bytes": safe_size(video),
                "course": course_from_path(video, training_root),
                "status": "planned",
            }
        )
    return rows


def write_video_manifest(rows: list[dict]) -> None:
    VIDEO_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["original_path", "new_path", "size_bytes", "course", "status"]
    with VIDEO_MANIFEST.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def separate_videos(dry_run: bool) -> list[dict]:
    rows = build_video_plan()
    updated: list[dict] = []
    for row in rows:
        source = ROOT / row["original_path"]
        target = ROOT / row["new_path"]
        current = dict(row)
        if dry_run:
            current["status"] = "dry-run"
        elif not source.exists():
            current["status"] = "source-missing"
        elif target.exists() and safe_size(target) == safe_size(source):
            source.unlink()
            current["status"] = "deduped-existing-destination"
        elif target.exists():
            current["status"] = "blocked-destination-exists"
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(target))
            current["status"] = "moved"
        updated.append(current)
    write_video_manifest(updated)
    return updated


def pdf_records(training_root: Path = TRAINING_DIR) -> list[dict]:
    records: list[dict] = []
    for index, pdf in enumerate(sorted(training_root.rglob("*.pdf")), start=1):
        source_rel = pdf.relative_to(training_root).as_posix()
        digest = hashlib.sha1(source_rel.encode("utf-8")).hexdigest()[:10]
        slug = f"{index:03d}_{safe_slug(pdf.stem)}_{digest}"
        output_dir = MINERU_ROOT / slug
        records.append(
            {
                "index": index,
                "source_path": rel(pdf),
                "source_relative_path": source_rel,
                "title_hint": pdf.stem,
                "course": course_from_path(pdf, training_root),
                "group": group_from_path(pdf, training_root),
                "size_bytes": safe_size(pdf),
                "output_dir": rel(output_dir),
                "status": "pending",
            }
        )
    return records


def find_mineru_script() -> Path:
    candidates = [
        Path.home() / ".codex" / "skills" / "mineru" / "skills" / "mineru" / "scripts" / "mineru.py",
        Path.home() / ".codex" / "skills" / "mineru" / "scripts" / "mineru.py",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("MinerU skill script not found under C:/Users/xsui/.codex/skills/mineru")


def detect_markdown_outputs(output_dir: Path) -> list[Path]:
    if not output_dir.exists():
        return []
    return sorted(path for path in output_dir.rglob("*.md") if path.is_file())


def scrub_text(text: str, token_value: str | None) -> str:
    text = text or ""
    if token_value:
        text = text.replace(token_value, "[REDACTED_MINERU_TOKEN]")
    return text[-2000:]


def classify_mineru_failure_text(text: str) -> str:
    lowered = (text or "").lower()
    if any(term in lowered for term in ("quota", "limit", "insufficient", "余额", "额度", "用量")):
        return "quota_or_limit"
    if "winerror 3" in lowered or "系统找不到指定的路径" in lowered or "cannot find the path specified" in lowered:
        return "windows_path_error"
    if "invalid request parameters" in lowered:
        return "invalid_request_parameters"
    if "unsupported file type" in lowered:
        return "unsupported_file_type"
    if "timeout" in lowered or "timed out" in lowered:
        return "timeout"
    if "no markdown" in lowered:
        return "no_markdown_output"
    return "other"


def make_mineru_run_record(
    *,
    pdf_path: Path,
    output_dir: Path,
    status: str,
    token_value: str | None,
    returncode: int | None = None,
    error: str = "",
    stdout: str = "",
    stderr: str = "",
) -> dict:
    return {
        "ts": utc_now(),
        "pdf_path": rel(pdf_path),
        "output_dir": rel(output_dir),
        "status": status,
        "token_present": bool(token_value),
        "returncode": returncode,
        "error": scrub_text(error, token_value),
        "stdout_tail": scrub_text(stdout, token_value),
        "stderr_tail": scrub_text(stderr, token_value),
    }


def append_run_record(record: dict) -> None:
    RUNS_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with RUNS_JSONL.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def staged_pdf_input(pdf_path: Path, record: dict) -> Path:
    if STAGING_ROOT in pdf_path.resolve().parents:
        return pdf_path
    digest = hashlib.sha1(record["source_relative_path"].encode("utf-8")).hexdigest()[:12]
    target = STAGING_ROOT / f"{record['index']:03d}_{digest}.pdf"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or safe_size(target) != safe_size(pdf_path):
        shutil.copy2(win_long_path(pdf_path), target)
    return target


def mineru_command(input_path: Path, output_dir: Path, args: argparse.Namespace) -> list[str]:
    cmd = [
        sys.executable,
        str(find_mineru_script()),
        str(input_path),
        "--output",
        str(output_dir),
        "--api",
        args.api,
        "--engine",
        args.engine,
        "--workers",
        str(args.inner_workers),
    ]
    if args.split:
        cmd.append("--split")
    if args.chunk:
        cmd.append("--chunk")
    if args.resume:
        cmd.append("--resume")
    if args.json:
        cmd.append("--json")
    return cmd


def convert_one_pdf(record: dict, args: argparse.Namespace) -> dict:
    pdf_path = ROOT / record["source_path"]
    output_dir = ROOT / record["output_dir"]
    token_value = os.environ.get("MINERU_TOKEN")
    result = dict(record)
    result["token_present"] = bool(token_value)
    result["api"] = args.api
    result["engine"] = args.engine

    existing = detect_markdown_outputs(output_dir)
    if existing and args.resume and not args.force:
        result["status"] = "converted"
        result["markdown_outputs"] = [rel(path) for path in existing]
        append_run_record(make_mineru_run_record(pdf_path=pdf_path, output_dir=output_dir, status="skipped-existing", token_value=token_value))
        return result

    if args.api == "standard" and args.engine != "local" and not token_value:
        result["status"] = "blocked"
        result["reason"] = "MINERU_TOKEN is not present in the process environment."
        append_run_record(make_mineru_run_record(pdf_path=pdf_path, output_dir=output_dir, status="blocked", token_value=token_value, error=result["reason"]))
        return result

    if args.dry_run:
        result["status"] = "dry-run"
        append_run_record(make_mineru_run_record(pdf_path=pdf_path, output_dir=output_dir, status="dry-run", token_value=token_value))
        return result

    output_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    input_path = staged_pdf_input(pdf_path, record)
    result["mineru_input_path"] = rel(input_path)
    cmd = mineru_command(input_path, output_dir, args)
    try:
        completed = subprocess.run(
            cmd,
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=args.timeout,
        )
    except subprocess.TimeoutExpired as exc:
        result["status"] = "failed"
        result["reason"] = f"timeout after {args.timeout} seconds"
        append_run_record(
            make_mineru_run_record(
                pdf_path=pdf_path,
                output_dir=output_dir,
                status="failed",
                token_value=token_value,
                error=str(exc),
            )
        )
        return result

    markdown_outputs = detect_markdown_outputs(output_dir)
    result["returncode"] = completed.returncode
    result["markdown_outputs"] = [rel(path) for path in markdown_outputs]
    if markdown_outputs:
        result["status"] = "converted"
        if completed.returncode != 0:
            result["warning"] = f"MinerU exit code {completed.returncode} after Markdown output was created."
    else:
        result["status"] = "failed"
        result["reason"] = "MinerU returned no Markdown output." if completed.returncode == 0 else f"MinerU exit code {completed.returncode}"
    append_run_record(
        make_mineru_run_record(
            pdf_path=pdf_path,
            output_dir=output_dir,
            status=result["status"],
            token_value=token_value,
            returncode=completed.returncode,
            error=result.get("reason", ""),
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
    )
    return result


def select_pdf_records(
    records: list[dict],
    only: list[str],
    limit: int | None,
    failed_only: bool = False,
    min_mb: float | None = None,
    max_mb: float | None = None,
) -> list[dict]:
    selected = records
    if failed_only:
        selected = [record for record in selected if record.get("status") == "failed"]
    if min_mb is not None:
        min_bytes = min_mb * 1024 * 1024
        selected = [record for record in selected if record.get("size_bytes", 0) >= min_bytes]
    if max_mb is not None:
        max_bytes = max_mb * 1024 * 1024
        selected = [record for record in selected if record.get("size_bytes", 0) <= max_bytes]
    if only:
        lowered = [item.lower() for item in only]
        selected = [
            record
            for record in selected
            if any(item in record["source_relative_path"].lower() or item in record["title_hint"].lower() for item in lowered)
        ]
    if limit is not None:
        selected = selected[:limit]
    return selected


def refresh_markdown_status(record: dict) -> dict:
    refreshed = dict(record)
    outputs = detect_markdown_outputs(ROOT / refreshed["output_dir"])
    if outputs:
        refreshed["markdown_outputs"] = [rel(path) for path in outputs]
        if refreshed.get("status") != "converted":
            refreshed["warning"] = refreshed.get("reason") or "MinerU returned a non-zero exit code after Markdown output was created."
            refreshed["status"] = "converted"
    return refreshed


def write_pdf_manifest(records: list[dict]) -> None:
    records = [refresh_markdown_status(record) for record in records]
    payload = {
        "generated_at": utc_now(),
        "pdf_count": len(records),
        "status_counts": status_counts(records),
        "mineru": {
            "api": "standard",
            "engine": "cloud",
            "token_value_logged": False,
            "token_policy": "API credential is read only from the current process environment; the value is never persisted.",
        },
        "items": records,
    }
    write_json(PDF_MANIFEST, payload)


def status_counts(records: Iterable[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        status = record.get("status", "unknown")
        counts[status] = counts.get(status, 0) + 1
    return dict(sorted(counts.items()))


def load_existing_pdf_manifest(records: list[dict]) -> list[dict]:
    if not PDF_MANIFEST.exists():
        return records
    old = read_json(PDF_MANIFEST).get("items", [])
    by_source = {item["source_path"]: item for item in old}
    merged: list[dict] = []
    for record in records:
        previous = by_source.get(record["source_path"])
        if previous:
            merged.append({**record, **{k: v for k, v in previous.items() if k not in {"index", "source_path", "output_dir"}}})
        else:
            merged.append(record)
    return merged


def convert_pdfs(args: argparse.Namespace) -> list[dict]:
    ensure_dirs()
    records = load_existing_pdf_manifest(pdf_records())
    selected = select_pdf_records(
        records,
        args.only,
        args.limit,
        failed_only=args.failed_only,
        min_mb=args.min_mb,
        max_mb=args.max_mb,
    )
    selected_sources = {item["source_path"] for item in selected}
    updated_by_source = {item["source_path"]: item for item in records}

    if args.reset_runs and RUNS_JSONL.exists():
        RUNS_JSONL.unlink()

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
        futures = [executor.submit(convert_one_pdf, record, args) for record in selected]
        for future in as_completed(futures):
            result = future.result()
            updated_by_source[result["source_path"]] = result
            combined = [updated_by_source[record["source_path"]] for record in records]
            write_pdf_manifest(combined)
            print(f"{result['status']}: {result['source_relative_path']}", flush=True)

    combined = [updated_by_source[record["source_path"]] for record in records]
    for record in combined:
        if record["source_path"] not in selected_sources and record.get("status") == "pending":
            existing = detect_markdown_outputs(ROOT / record["output_dir"])
            if existing:
                record["status"] = "converted"
                record["markdown_outputs"] = [rel(path) for path in existing]
    write_pdf_manifest(combined)
    return combined


def first_heading(markdown: str, fallback: str) -> str:
    for line in markdown.splitlines():
        match = re.match(r"^\s*#\s+(.+?)\s*$", line)
        if match:
            return match.group(1).strip()
    return fallback


def extract_keywords(text: str, rules: dict[str, tuple[str, ...]]) -> list[str]:
    lowered = text.lower()
    found = []
    for label, terms in rules.items():
        if any(term.lower() in lowered for term in terms):
            found.append(label)
    return found


def extract_markdown_info(markdown: str, source_id: str) -> dict:
    title = first_heading(markdown, Path(source_id).stem)
    headings = [match.group(1).strip() for match in re.finditer(r"(?m)^#{1,4}\s+(.+?)\s*$", markdown)]
    methods = extract_keywords(markdown, METHOD_RULES)
    tasks = extract_keywords(markdown, TASK_RULES)
    data_types = extract_keywords(markdown, DATA_TYPE_RULES)
    table_count = sum(
        1
        for line in markdown.splitlines()
        if line.strip().startswith("|") and re.search(r"\|\s*:?-{3,}:?\s*\|", line)
    )
    return {
        "source_id": source_id,
        "title": title,
        "heading_count": len(headings),
        "headings": headings[:80],
        "methods": methods,
        "tasks": tasks,
        "data_types": data_types,
        "figure_count": len(re.findall(r"!\[[^\]]*\]\([^)]+\)", markdown)),
        "table_count": table_count,
        "code_fence_count": markdown.count("```") // 2,
    }


def classify_code_file(path: Path, project_root: Path = ROOT) -> dict:
    suffix = path.suffix.lower()
    language = {
        ".py": "python",
        ".r": "r",
        ".ipynb": "notebook",
        ".sh": "shell",
        ".csv": "table",
        ".pptx": "slides",
    }.get(suffix, suffix.lstrip(".") or "unknown")
    name_text = path.name.lower()
    content = ""
    if suffix in {".py", ".r", ".sh", ".csv"}:
        try:
            content = path.read_text(encoding="utf-8", errors="replace")[:12000].lower()
        except UnicodeDecodeError:
            content = ""
    haystack = f"{name_text}\n{content}"
    purpose = "reference"
    for task, terms in TASK_RULES.items():
        if any(term.lower() in haystack for term in terms):
            purpose = task
            break
    framework = "general"
    if "scanpy" in haystack or "anndata" in haystack:
        framework = "scanpy"
    elif "seurat" in haystack:
        framework = "seurat"
    elif "rctd" in haystack:
        framework = "rctd"
    elif "cell2location" in haystack:
        framework = "cell2location"
    elif "commot" in haystack:
        framework = "commot"
    elif "banksy" in haystack:
        framework = "banksy"
    return {
        "path": rel(path, project_root),
        "source_relative_path": path.relative_to(TRAINING_DIR).as_posix() if path.is_relative_to(TRAINING_DIR) else rel(path, project_root),
        "language": language,
        "purpose": purpose,
        "framework": framework,
        "course": course_from_path(path, TRAINING_DIR) if path.is_relative_to(TRAINING_DIR) else "external",
        "size_bytes": safe_size(path),
        "status": "indexed-not-validated",
    }


def write_code_manifest() -> list[dict]:
    records = [classify_code_file(path) for path in iter_files_by_extensions(TRAINING_DIR, CODE_EXTENSIONS)]
    CODE_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with CODE_MANIFEST.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return records


def load_code_manifest() -> list[dict]:
    if not CODE_MANIFEST.exists():
        return []
    return [json.loads(line) for line in CODE_MANIFEST.read_text(encoding="utf-8").splitlines() if line.strip()]


def extract_info() -> dict:
    records = pdf_records()
    if PDF_MANIFEST.exists():
        records = read_json(PDF_MANIFEST).get("items", records)
    pdf_by_output = {item["output_dir"]: item for item in records}
    info_items = []
    for markdown in sorted(MINERU_ROOT.rglob("*.md")):
        source_id = rel(markdown)
        info = extract_markdown_info(markdown.read_text(encoding="utf-8", errors="replace"), source_id)
        matched_pdf = None
        for output_dir, pdf_record in pdf_by_output.items():
            try:
                markdown.relative_to(ROOT / output_dir)
                matched_pdf = pdf_record
                break
            except ValueError:
                continue
        if matched_pdf:
            info["pdf_source_path"] = matched_pdf["source_path"]
            info["course"] = matched_pdf["course"]
            info["group"] = matched_pdf["group"]
        info["markdown_path"] = source_id
        info_items.append(info)
    code_records = write_code_manifest()
    payload = {
        "generated_at": utc_now(),
        "markdown_count": len(info_items),
        "code_file_count": len(code_records),
        "method_counts": aggregate_counts(info_items, "methods"),
        "task_counts": aggregate_counts(info_items, "tasks"),
        "data_type_counts": aggregate_counts(info_items, "data_types"),
        "items": info_items,
    }
    write_json(EXTRACTED_INFO, payload)
    return payload


def aggregate_counts(items: Iterable[dict], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        for value in item.get(key, []):
            counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])))


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def last_run_by_pdf(run_rows: list[dict]) -> dict[str, dict]:
    latest: dict[str, dict] = {}
    for row in run_rows:
        pdf_path = row.get("pdf_path")
        if pdf_path:
            latest[pdf_path] = row
    return latest


def build_retry_plan(pdf_manifest: dict, run_rows: list[dict], token_value: str | None = None) -> dict:
    latest = last_run_by_pdf(run_rows)
    items = []
    for item in pdf_manifest.get("items", []):
        if item.get("status") != "failed":
            continue
        run = latest.get(item.get("source_path", ""), {})
        failure_text = " ".join(
            [
                str(item.get("reason", "")),
                str(run.get("error", "")),
                str(run.get("stdout_tail", "")),
                str(run.get("stderr_tail", "")),
            ]
        )
        failure_text = scrub_text(failure_text, token_value)
        items.append(
            {
                "source_path": item.get("source_path"),
                "source_relative_path": item.get("source_relative_path"),
                "size_bytes": item.get("size_bytes", 0),
                "size_mb": round((item.get("size_bytes", 0) or 0) / 1024 / 1024, 2),
                "course": item.get("course"),
                "group": item.get("group"),
                "status": "retry_pending",
                "previous_status": item.get("status"),
                "failure_class": classify_mineru_failure_text(failure_text),
                "last_reason": failure_text[-500:],
            }
        )
    class_counts: dict[str, int] = {}
    for item in items:
        class_counts[item["failure_class"]] = class_counts.get(item["failure_class"], 0) + 1
    return {
        "generated_at": utc_now(),
        "failed_count": len(items),
        "failure_class_counts": dict(sorted(class_counts.items())),
        "token_present_at_plan_time": bool(token_value),
        "token_value_logged": False,
        "retry_command": "Set the MinerU credential in the current shell, then run: python scripts/ingest/training_2025_materials.py convert-pdfs --failed-only --workers 2 --api standard --engine cloud --force",
        "quota_note": "If the Standard API daily quota is exhausted, keep this manifest and rerun the same failed-only command after the quota resets.",
        "items": items,
    }


def write_retry_note(plan: dict) -> None:
    lines = [
        "---",
        "title: MinerU retry plan for 2025 training failed PDFs",
        f"created: {today()}",
        "type: maintenance",
        "status: needs_review",
        "topics: [mineru, retry, training-2025, pdf-conversion]",
        "source_files:",
        "  - materials/markdown/training_2025/pdf_manifest.json",
        "  - materials/markdown/training_2025/mineru_retry_manifest.json",
        "related: []",
        "wiki_role: maintenance",
        f"source_count: {plan.get('failed_count', 0)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: needs_review",
        "    target: ../materials/markdown/training_2025/mineru_retry_manifest.json",
        "---",
        "",
        "# MinerU retry plan for 2025 training failed PDFs",
        "",
        f"- generated_at: `{plan.get('generated_at')}`",
        f"- retry_pending: {plan.get('failed_count', 0)}",
        f"- token_present_at_plan_time: `{plan.get('token_present_at_plan_time')}`",
        "- token_value_logged: `false`",
        "",
        "## Failure Classes",
        "",
        "| Class | Count |",
        "|:---|---:|",
    ]
    for klass, count in plan.get("failure_class_counts", {}).items():
        lines.append(f"| `{klass}` | {count} |")
    lines.extend(
        [
            "",
            "## Retry Command",
            "",
            "Run after the API quota/credential is available in the current shell:",
            "",
            "```powershell",
            "$env:PYTHONUTF8='1'",
            "# Set the MinerU credential in this shell before running; do not commit it.",
            "python scripts/ingest/training_2025_materials.py convert-pdfs --failed-only --workers 2 --api standard --engine cloud --force",
            "python scripts/ingest/training_2025_materials.py extract-info",
            "python scripts/ingest/training_2025_materials.py catalog",
            "python scripts/maintenance/validate_scio_wiki.py",
            "python -m pytest -q",
            "```",
            "",
            "If today's Standard API quota is exhausted, keep this record and rerun the same failed-only command after the quota resets.",
            "",
            "## Pending Files",
            "",
            "| Source | MB | Class |",
            "|:---|---:|:---|",
        ]
    )
    for item in plan.get("items", []):
        lines.append(f"| `{item['source_relative_path']}` | {item['size_mb']} | `{item['failure_class']}` |")
    RETRY_NOTE.parent.mkdir(parents=True, exist_ok=True)
    RETRY_NOTE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def markdown_link(from_dir: Path, target: Path, label: str) -> str:
    return f"[{label}]({os.path.relpath(target, from_dir).replace(os.sep, '/')})"


def write_training_index(inventory: dict, extracted: dict) -> None:
    pdf_status = current_pdf_status_counts()
    lines = [
        "---",
        "title: 2025 单细胞空间培训 MinerU 素材索引",
        f"created: {today()}",
        "type: source-summary",
        "status: generated",
        "topics: [single-cell, spatial-transcriptomics, training-2025, mineru]",
        "source_files: [materials/2025年单细胞空间培训]",
        "related: []",
        "wiki_role: source-summary",
        f"source_count: {inventory.get('pdf_count', 0)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: materials/2025年单细胞空间培训",
        "---",
        "",
        "# 2025 单细胞空间培训 MinerU 素材索引",
        "",
        "## 入口",
        "",
        f"- PDF manifest: {markdown_link(MARKDOWN_ROOT, PDF_MANIFEST, 'pdf_manifest.json')}",
        f"- MinerU runs: `{rel(RUNS_JSONL)}`",
        f"- Extracted info: {markdown_link(MARKDOWN_ROOT, EXTRACTED_INFO, 'extracted_info.json')}",
        f"- Code manifest: `{rel(CODE_MANIFEST)}`",
        f"- Video manifest: {markdown_link(MARKDOWN_ROOT, VIDEO_MANIFEST, 'training_2025_video_manifest.csv')}",
        "",
        "## 清点结果",
        "",
        f"- PDF: {inventory.get('pdf_count', 0)}",
        f"- 视频: {inventory.get('video_count', 0)}",
        f"- 代码/表格/课件文件: {inventory.get('code_count', 0)}",
        f"- MinerU Markdown: {extracted.get('markdown_count', 0)}",
        "- PDF 转换状态: "
        + ", ".join(f"`{status}` {count}" for status, count in pdf_status.items()),
        "",
        "## 方法关键词",
        "",
    ]
    for method, count in list(extracted.get("method_counts", {}).items())[:30]:
        lines.append(f"- `{method}`: {count}")
    lines.extend(["", "## 分析任务", ""])
    for task, count in list(extracted.get("task_counts", {}).items())[:30]:
        lines.append(f"- `{task}`: {count}")
    lines.append("")
    (MARKDOWN_ROOT / "_index.md").write_text("\n".join(lines), encoding="utf-8")


def write_source_summary(inventory: dict, extracted: dict) -> None:
    pdf_status = current_pdf_status_counts()
    target = ROOT / "knowledge" / "sources" / "Training_2025_Single_Cell_Spatial.md"
    lines = [
        "---",
        "title: 2025 单细胞空间培训",
        f"created: {today()}",
        "type: source-summary",
        "status: generated",
        "topics: [single-cell, spatial-transcriptomics, training-2025, mineru]",
        "source_files:",
        "  - materials/2025年单细胞空间培训",
        "  - materials/markdown/training_2025/pdf_manifest.json",
        "related:",
        "  - ../../materials/markdown/training_2025/_index.md",
        "wiki_role: source-summary",
        f"source_count: {inventory.get('pdf_count', 0)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../../materials/markdown/training_2025/_index.md",
        "---",
        "",
        "# 2025 单细胞空间培训",
        "",
        "## 定位",
        "",
        "这批资料是 SCIO 的中文单细胞与空间组学培训素材层，覆盖 Scanpy、Seurat/R、10X Visium/HD、Xenium/CosMx/CODEX、空间注释、通讯、CNV、niche、空间域和邻域差异等案例。",
        "",
        "## 入库状态",
        "",
        f"- PDF 数量：{inventory.get('pdf_count', 0)}",
        f"- 视频数量：{inventory.get('video_count', 0)}，已由视频 manifest 管理，不进入素材索引。",
        f"- 代码/表格/课件文件：{inventory.get('code_count', 0)}，仅索引分类，未执行验证。",
        f"- MinerU Markdown：{extracted.get('markdown_count', 0)}",
        "- PDF 转换状态："
        + "，".join(f"`{status}` {count}" for status, count in pdf_status.items()),
        "",
        "## 主要入口",
        "",
        "- [培训素材索引](../../materials/markdown/training_2025/_index.md)",
        "- [方法图谱](../methods/training_2025_method_map.md)",
        "- [视频 manifest](../../references/training_2025_video_manifest.csv)",
        "- [案例目录](../../examples/training_2025_case_catalog.md)",
        "- [代码模式](../../patterns/training_2025_code_patterns.md)",
        "",
        "## 使用边界",
        "",
        "- MinerU Markdown 是解析层，不等同于人工校订教材。",
        "- 原始培训代码只做索引和模式提炼，尚未作为可复现示例运行。",
        "- 进入后续项目调用前，需要基于公开数据或源内示例补充 runner、环境和 smoke test。",
        "",
    ]
    target.write_text("\n".join(lines), encoding="utf-8")


def write_method_map(extracted: dict) -> None:
    target = ROOT / "knowledge" / "methods" / "training_2025_method_map.md"
    lines = [
        "---",
        "title: 2025 培训方法图谱",
        f"created: {today()}",
        "type: method-note",
        "status: generated",
        "topics: [method-map, single-cell, spatial-transcriptomics]",
        "source_files: [materials/markdown/training_2025/extracted_info.json]",
        "related: []",
        "wiki_role: method",
        f"source_count: {extracted.get('markdown_count', 0)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../../materials/markdown/training_2025/extracted_info.json",
        "---",
        "",
        "# 2025 培训方法图谱",
        "",
        "## 方法频次",
        "",
        "| Method | Count |",
        "|:---|---:|",
    ]
    for method, count in extracted.get("method_counts", {}).items():
        lines.append(f"| `{method}` | {count} |")
    lines.extend(["", "## 任务频次", "", "| Task | Count |", "|:---|---:|"])
    for task, count in extracted.get("task_counts", {}).items():
        lines.append(f"| `{task}` | {count} |")
    lines.extend(["", "## 数据类型", "", "| Data type | Count |", "|:---|---:|"])
    for dtype, count in extracted.get("data_type_counts", {}).items():
        lines.append(f"| `{dtype}` | {count} |")
    lines.append("")
    target.write_text("\n".join(lines), encoding="utf-8")


def write_case_catalog(extracted: dict, code_records: list[dict]) -> None:
    target = ROOT / "examples" / "training_2025_case_catalog.md"
    task_items: dict[str, list[str]] = {}
    for item in extracted.get("items", []):
        for task in item.get("tasks", []):
            task_items.setdefault(task, [])
            if len(task_items[task]) < 5:
                task_items[task].append(item.get("title") or item.get("source_id", "untitled"))
    lines = [
        "---",
        "title: 2025 培训案例目录",
        f"created: {today()}",
        "type: example-case",
        "status: generated",
        "topics: [training-2025, examples, single-cell, spatial-transcriptomics]",
        "source_files: [materials/markdown/training_2025/extracted_info.json, materials/markdown/training_2025/code_manifest.jsonl]",
        "related: []",
        "wiki_role: example",
        f"source_count: {len(code_records)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../materials/markdown/training_2025/_index.md",
        "---",
        "",
        "# 2025 培训案例目录",
        "",
        "本页只列候选案例，不表示代码已经本地跑通。",
        "",
        "## 任务到候选章节",
        "",
    ]
    for task, titles in sorted(task_items.items()):
        lines.append(f"### {task}")
        lines.extend(f"- {title}" for title in titles)
        lines.append("")
    lines.extend(["## 代码入口分类", "", "| Framework | Purpose | Count |", "|:---|:---|---:|"])
    counts: dict[tuple[str, str], int] = {}
    for record in code_records:
        key = (record["framework"], record["purpose"])
        counts[key] = counts.get(key, 0) + 1
    for (framework, purpose), count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| `{framework}` | `{purpose}` | {count} |")
    lines.append("")
    target.write_text("\n".join(lines), encoding="utf-8")


def write_code_patterns(code_records: list[dict], extracted: dict) -> None:
    target = ROOT / "patterns" / "training_2025_code_patterns.md"
    lines = [
        "---",
        "title: 2025 培训代码模式种子",
        f"created: {today()}",
        "type: code-pattern",
        "status: generated",
        "topics: [code-patterns, training-2025, scanpy, r, spatial]",
        "source_files: [materials/markdown/training_2025/code_manifest.jsonl]",
        "related: []",
        "wiki_role: code",
        f"source_count: {len(code_records)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../materials/markdown/training_2025/code_manifest.jsonl",
        "---",
        "",
        "# 2025 培训代码模式种子",
        "",
        "## 语言与框架",
        "",
        "| Language | Framework | Purpose | Count |",
        "|:---|:---|:---|---:|",
    ]
    counts: dict[tuple[str, str, str], int] = {}
    for record in code_records:
        key = (record["language"], record["framework"], record["purpose"])
        counts[key] = counts.get(key, 0) + 1
    for (language, framework, purpose), count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| `{language}` | `{framework}` | `{purpose}` | {count} |")
    lines.extend(["", "## 模式提炼优先级", ""])
    for task, count in list(extracted.get("task_counts", {}).items())[:12]:
        lines.append(f"- `{task}`：优先从 MinerU 章节解释和同名代码文件中提炼最小可运行片段。出现次数 {count}。")
    lines.append("")
    target.write_text("\n".join(lines), encoding="utf-8")


def write_flashcards(extracted: dict) -> int:
    target = ROOT / "flashcards" / "training_2025_seed_cards.tsv"
    rows = [("id", "front", "back", "tags", "source")]
    idx = 1
    for method, count in list(extracted.get("method_counts", {}).items())[:40]:
        rows.append((f"training2025-method-{idx:03d}", f"{method} 在 2025 培训资料中通常关联什么？", f"出现 {count} 次；回到 method map 查对应任务、数据类型和候选章节。", "training-2025;method", "materials/markdown/training_2025/extracted_info.json"))
        idx += 1
    for task, count in list(extracted.get("task_counts", {}).items())[:40]:
        rows.append((f"training2025-task-{idx:03d}", f"{task} 模式进入可复用示例前需要什么验证？", f"出现 {count} 次；需要公开数据、环境记录、runner 和 smoke test，不能直接把培训代码视为已验证。", "training-2025;task", "materials/markdown/training_2025/extracted_info.json"))
        idx += 1
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerows(rows)
    return len(rows) - 1


def video_manifest_count() -> int:
    if not VIDEO_MANIFEST.exists():
        return 0
    with VIDEO_MANIFEST.open(encoding="utf-8-sig", newline="") as handle:
        return sum(1 for _ in csv.DictReader(handle))


def current_pdf_status_counts() -> dict[str, int]:
    if not PDF_MANIFEST.exists():
        return {}
    return read_json(PDF_MANIFEST).get("status_counts", {})


def replace_or_append_table_row(path: Path, link: str, type_name: str, desc: str, source: str, external: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    row = f"| {link} | {type_name} | {desc} | {source} | {external} |"
    if row in text:
        return
    lines = text.splitlines()
    filtered = [line for line in lines if link not in line]
    filtered.append(row)
    path.write_text("\n".join(filtered).rstrip() + "\n", encoding="utf-8")


def update_indexes() -> None:
    replace_or_append_table_row(
        ROOT / "materials" / "markdown" / "_index.md",
        "[training_2025/_index.md](training_2025/_index.md)",
        "source-index",
        "2025 单细胞空间培训 PDF MinerU Markdown、信息抽取与代码索引。",
        "`materials/2025年单细胞空间培训/`",
        "MinerU",
    )
    replace_or_append_table_row(
        ROOT / "knowledge" / "sources" / "_index.md",
        "[Training_2025_Single_Cell_Spatial.md](Training_2025_Single_Cell_Spatial.md)",
        "source-summary",
        "2025 中文单细胞空间培训资料来源、MinerU 转换状态和使用边界。",
        "`materials/2025年单细胞空间培训/`",
        "local training materials",
    )
    methods_index = ROOT / "knowledge" / "methods" / "_index.md"
    text = methods_index.read_text(encoding="utf-8") if methods_index.exists() else ""
    if "| - | - |" in text:
        text = re.sub(r"\| - \| - \| Method notes.*\n", "", text)
        methods_index.write_text(text, encoding="utf-8")
    replace_or_append_table_row(
        methods_index,
        "[training_2025_method_map.md](training_2025_method_map.md)",
        "method-note",
        "从 2025 培训 PDF Markdown 中抽取的方法、任务和数据类型图谱。",
        "`materials/markdown/training_2025/extracted_info.json`",
        "local training materials",
    )


def append_log(summary: dict) -> None:
    path = ROOT / "log.md"
    marker = "## [2026-06-21] ingest | 2025 单细胞空间培训 MinerU 素材入库"
    text = path.read_text(encoding="utf-8")
    if marker in text:
        text = text.split(marker, 1)[0].rstrip() + "\n"
    lines = [
        "",
        marker,
        "",
        f"- 清点：PDF {summary.get('pdf_count', 0)} 个，视频 {summary.get('video_count', 0)} 个，代码/表格/课件 {summary.get('code_count', 0)} 个。",
        f"- 视频：移动/隔离到 `media/videos/2025年单细胞空间培训/`，manifest 为 `references/training_2025_video_manifest.csv`。",
        f"- MinerU：Markdown 输出位于 `materials/markdown/training_2025/mineru/`；PDF 状态 {summary.get('pdf_status_counts', {})}，记录在 `pdf_manifest.json` 和 `mineru_runs.jsonl`。",
        f"- 信息抽取：MinerU Markdown {summary.get('markdown_count', 0)} 个，方法/任务图谱、案例目录、代码模式和闪卡已生成。",
        "- 边界：培训代码只索引分类，尚未作为本地可复现实例运行。",
        "",
    ]
    path.write_text(text.rstrip() + "\n" + "\n".join(lines), encoding="utf-8")


def append_retry_log(plan: dict) -> None:
    path = ROOT / "log.md"
    marker = "## [2026-06-21] maintenance | MinerU failed PDF retry queue"
    text = path.read_text(encoding="utf-8")
    if marker in text:
        text = text.split(marker, 1)[0].rstrip() + "\n"
    lines = [
        "",
        marker,
        "",
        f"- 待重试：{plan.get('failed_count', 0)} 个 PDF，记录在 `materials/markdown/training_2025/mineru_retry_manifest.json`。",
        f"- 失败分类：{plan.get('failure_class_counts', {})}。",
        "- 处理策略：当前轮次不删除失败项；额度或凭证可用后运行 failed-only Standard API 命令继续转换。",
        "- 安全边界：retry manifest 与日志不写入 token 明文。",
        "",
    ]
    path.write_text(text.rstrip() + "\n" + "\n".join(lines), encoding="utf-8")


def write_retry_plan() -> dict:
    if not PDF_MANIFEST.exists():
        raise FileNotFoundError(f"Missing {PDF_MANIFEST}")
    pdf_manifest = read_json(PDF_MANIFEST)
    run_rows = read_jsonl(RUNS_JSONL)
    token_value = os.environ.get("MINERU_TOKEN")
    plan = build_retry_plan(pdf_manifest, run_rows, token_value=token_value)
    write_json(RETRY_MANIFEST, plan)
    write_retry_note(plan)
    append_retry_log(plan)
    return plan


def write_catalogs() -> dict:
    ensure_dirs()
    inventory = scan_inventory()
    isolated_video_count = max(inventory.get("video_count", 0), video_manifest_count())
    inventory_for_catalog = {**inventory, "video_count": isolated_video_count}
    if not EXTRACTED_INFO.exists():
        extracted = extract_info()
    else:
        extracted = read_json(EXTRACTED_INFO)
    code_records = load_code_manifest() or write_code_manifest()
    write_training_index(inventory_for_catalog, extracted)
    write_source_summary(inventory_for_catalog, extracted)
    write_method_map(extracted)
    write_case_catalog(extracted, code_records)
    write_code_patterns(code_records, extracted)
    flashcard_count = write_flashcards(extracted)
    update_indexes()
    summary = {
        "pdf_count": inventory_for_catalog.get("pdf_count", 0),
        "video_count": isolated_video_count,
        "code_count": inventory_for_catalog.get("code_count", 0),
        "markdown_count": extracted.get("markdown_count", 0),
        "flashcard_count": flashcard_count,
        "pdf_status_counts": current_pdf_status_counts(),
    }
    append_log(summary)
    return summary


def command_inventory(args: argparse.Namespace) -> None:
    ensure_dirs()
    inventory = scan_inventory()
    if args.write_manifest:
        write_json(INVENTORY_MANIFEST, inventory)
    print(json.dumps(inventory, ensure_ascii=False, indent=2))


def command_separate_videos(args: argparse.Namespace) -> None:
    rows = separate_videos(args.dry_run)
    print(json.dumps({"count": len(rows), "status_counts": status_counts(rows), "manifest": rel(VIDEO_MANIFEST)}, ensure_ascii=False, indent=2))


def command_convert_pdfs(args: argparse.Namespace) -> None:
    records = convert_pdfs(args)
    print(json.dumps({"pdf_count": len(records), "status_counts": status_counts(records), "manifest": rel(PDF_MANIFEST)}, ensure_ascii=False, indent=2))


def command_extract_info(args: argparse.Namespace) -> None:
    payload = extract_info()
    print(json.dumps({"markdown_count": payload["markdown_count"], "code_file_count": payload["code_file_count"], "output": rel(EXTRACTED_INFO)}, ensure_ascii=False, indent=2))


def command_catalog(args: argparse.Namespace) -> None:
    summary = write_catalogs()
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def command_retry_plan(args: argparse.Namespace) -> None:
    plan = write_retry_plan()
    print(json.dumps({"failed_count": plan["failed_count"], "failure_class_counts": plan["failure_class_counts"], "manifest": rel(RETRY_MANIFEST), "note": rel(RETRY_NOTE)}, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory = subparsers.add_parser("inventory", help="Inventory training source files.")
    inventory.add_argument("--write-manifest", action="store_true")
    inventory.set_defaults(func=command_inventory)

    videos = subparsers.add_parser("separate-videos", help="Move videos to ignored media/videos.")
    videos.add_argument("--dry-run", action="store_true")
    videos.set_defaults(func=command_separate_videos)

    convert = subparsers.add_parser("convert-pdfs", help="Convert PDFs with MinerU.")
    convert.add_argument("--only", action="append", default=[], help="Substring filter for smoke/partial conversion.")
    convert.add_argument("--limit", type=int, default=None)
    convert.add_argument("--min-mb", type=float, default=None, help="Only convert PDFs at least this many MiB.")
    convert.add_argument("--max-mb", type=float, default=None, help="Only convert PDFs at most this many MiB.")
    convert.add_argument("--workers", type=int, default=4, help="Parallel PDF conversions.")
    convert.add_argument("--inner-workers", type=int, default=4, help="MinerU worker option for each invocation.")
    convert.add_argument("--api", choices=["auto", "agent", "standard"], default="standard")
    convert.add_argument("--engine", choices=["cloud", "local", "auto"], default="cloud")
    convert.add_argument("--split", action=argparse.BooleanOptionalAction, default=True)
    convert.add_argument("--chunk", action=argparse.BooleanOptionalAction, default=True)
    convert.add_argument("--resume", action=argparse.BooleanOptionalAction, default=True)
    convert.add_argument("--json", action=argparse.BooleanOptionalAction, default=True)
    convert.add_argument("--dry-run", action="store_true")
    convert.add_argument("--force", action="store_true")
    convert.add_argument("--failed-only", action="store_true", help="Only run records currently marked failed in pdf_manifest.json.")
    convert.add_argument("--reset-runs", action="store_true")
    convert.add_argument("--timeout", type=int, default=3600)
    convert.set_defaults(func=command_convert_pdfs)

    extract = subparsers.add_parser("extract-info", help="Extract structured info from MinerU Markdown and source code.")
    extract.set_defaults(func=command_extract_info)

    catalog = subparsers.add_parser("catalog", help="Write SCIO wiki indexes, method map, patterns, examples, and flashcards.")
    catalog.set_defaults(func=command_catalog)

    retry = subparsers.add_parser("retry-plan", help="Write retry queue for failed MinerU PDFs.")
    retry.set_defaults(func=command_retry_plan)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
