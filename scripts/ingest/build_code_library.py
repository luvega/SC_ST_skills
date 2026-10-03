"""Build a unified SCIO code-material library from ingested sources.

This script consolidates source-derived code without claiming local validation:

- Bioconductor OSTA/OSCA extracted code snippets.
- 2025 training source .py/.R/.sh/.ipynb files.
- fenced code blocks and function/tool mentions from MinerU Markdown.

Outputs are written under ``materials/markdown/code_library/`` and higher-level
teaching indexes under ``patterns/``, ``examples/``, and ``flashcards/``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import tokenize
import io
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict, field
from datetime import datetime
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[2]
CODE_LIBRARY_ROOT = ROOT / "materials" / "markdown" / "code_library"
SNIPPET_ROOT = CODE_LIBRARY_ROOT / "snippets"
MODULE_ROOT = CODE_LIBRARY_ROOT / "modules"
CODE_UNITS_JSONL = CODE_LIBRARY_ROOT / "code_units.jsonl"
CODE_MENTIONS_JSONL = CODE_LIBRARY_ROOT / "code_mentions.jsonl"

BIOC_SNIPPETS = ROOT / "materials" / "markdown" / "bioconductor_books" / "code_snippets.jsonl"
TRAINING_CODE_MANIFEST = ROOT / "materials" / "markdown" / "training_2025" / "code_manifest.jsonl"
TRAINING_EXTRACTED_INFO = ROOT / "materials" / "markdown" / "training_2025" / "extracted_info.json"
TRAINING_MINERU_ROOT = ROOT / "materials" / "markdown" / "training_2025" / "mineru"

SOURCE_CODE_LANGUAGES = {"r", "python", "bash", "shell", "notebook"}

PURPOSE_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("load-data", ("read", "load", "import", "cell ranger", "space ranger", "Load10X", "Read10X", "read_h5ad", "SpatialRNA")),
    ("qc", ("quality", "qc", "mitochond", "filter", "isOutlier", "perCell", "percent.mt", "nFeature")),
    ("normalization", ("normalize", "normalization", "SCTransform", "logNormCounts", "sizeFactors", "scale")),
    ("feature-selection", ("variable", "HVG", "highly_variable", "modelGeneVar", "SelectIntegrationFeatures")),
    ("dimensionality-reduction", ("pca", "umap", "tsne", "RunPCA", "RunUMAP", "sc.tl.pca", "sc.tl.umap")),
    ("clustering", ("cluster", "FindClusters", "FindNeighbors", "leiden", "louvain", "SNN")),
    ("annotation", ("annotat", "marker", "SingleR", "scType", "cell type", "FindAllMarkers")),
    ("spatial", ("spatial", "Visium", "Xenium", "CosMx", "CODEX", "spatialCoords", "SpatialDimPlot")),
    ("deconvolution", ("RCTD", "cell2location", "spacexr", "deconvolution", "CARD", "Stereoscope")),
    ("communication", ("CellChat", "COMMOT", "cellphonedb", "ligand", "receptor", "communication")),
    ("cnv", ("infercnv", "copykat", "cnv", "aneuploid")),
    ("differential", ("differential", "FindMarkers", "DESeq2", "edgeR", "MAST", "limma", "marker")),
    ("trajectory", ("trajectory", "pseudotime", "slingshot", "monocle", "RNA velocity", "scVelo")),
    ("visualization", ("plot", "ggplot", "DimPlot", "FeaturePlot", "SpatialPlot", "matplotlib", "seaborn")),
    ("workflow", ("workflow", "pipeline", "snakemake", "nextflow", "targets", "nf-core")),
]

FRAMEWORK_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("seurat", ("Seurat", "FindClusters", "FindMarkers", "SCTransform", "RunUMAP", "LoadNanostring")),
    ("scanpy", ("scanpy", "AnnData", "sc.", "anndata", "squidpy")),
    ("bioconductor", ("SingleCellExperiment", "SpatialExperiment", "SummarizedExperiment", "scran", "scater")),
    ("spacexr-rctd", ("RCTD", "spacexr", "SpatialRNA", "Reference", "run.RCTD")),
    ("cell2location", ("cell2location",)),
    ("cellchat", ("CellChat",)),
    ("commot", ("COMMOT", "commot")),
    ("trajectory", ("slingshot", "monocle", "scVelo", "RNA velocity")),
    ("workflow", ("snakemake", "nextflow", "nf-core", "targets")),
]

MENTION_TERMS = [
    "Seurat",
    "Scanpy",
    "AnnData",
    "SingleCellExperiment",
    "SpatialExperiment",
    "SpatialData",
    "RCTD",
    "spacexr",
    "cell2location",
    "CellChat",
    "COMMOT",
    "CellPhoneDB",
    "Squidpy",
    "stLearn",
    "Giotto",
    "BayesSpace",
    "Banksy",
    "NMF",
    "Harmony",
    "scVI",
    "inferCNV",
    "CopyKAT",
    "MAST",
    "DESeq2",
    "edgeR",
    "limma",
    "GSVA",
    "Monocle",
    "Slingshot",
    "scVelo",
    "Space Ranger",
    "Cell Ranger",
    "Xenium Ranger",
    "Spatial Ranger",
    "nf-core",
    "Snakemake",
]


@dataclass
class CodeUnit:
    unit_id: str
    source_family: str
    source_path: str
    source_title: str
    language: str
    purpose: str
    framework: str
    module: str
    local_code_path: str
    line_count: int
    code_preview: str
    context: str
    status: str = "source-extracted-not-validated"
    tasks: list[str] = field(default_factory=list)
    input_object: list[str] = field(default_factory=list)
    platform: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    source_version: str = "unrecorded; inspect source manifest"
    chapter_ids: list[str] = field(default_factory=list)
    validation_status: str = "source-extracted-not-validated"
    source_context: dict = field(default_factory=dict)
    chunk_options: dict = field(default_factory=dict)
    source_origins: list[dict] = field(default_factory=list)
    content_hash: str = ""
    canonical_unit_id: str = ""
    source_role: str = "source-code"
    publication_status: str = "review-license-before-publishing"
    adaptation_points: list[str] = field(default_factory=lambda: ["核实输入对象、路径、样本设计、包版本和参数；尚未本地实测。"])
    case_id: str = ""
    validation_manifest: str = ""
    tested_input_manifest: str = ""
    tested_input_manifest_sha256: str = ""
    tested_helper_path: str = ""
    tested_helper_sha256: str = ""
    kind: str = "code"
    source_encoding: str = "utf-8"
    source_byte_sha256: str = ""
    task_evidence: dict = field(default_factory=dict)


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def rel(path: Path, root: Path = ROOT) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def slugify(value: str, max_len: int = 80) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip())
    value = re.sub(r"-+", "-", value).strip("-._").lower()
    return (value or "item")[:max_len].strip("-._") or "item"


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def infer_language(label: str, code: str) -> str:
    lowered = (label or "").strip().lower()
    if lowered in {"r", "rscript"}:
        return "r"
    if lowered in {"py", "python", "ipython"}:
        return "python"
    if lowered in {"bash", "shell", "sh", "zsh"}:
        return "shell"
    if re.search(r"(^|\n)\s*(library|require)\s*\(|<-|%>%|::", code):
        return "r"
    if re.search(r"(^|\n)\s*(import|from)\s+[A-Za-z_]|sc\.|pd\.|plt\.", code):
        return "python"
    if re.search(r"(^|\n)\s*(#!/bin/(bash|sh)|wget |curl |conda |mamba )", code):
        return "shell"
    return "text"


def normalize_language(language: str) -> str:
    language = language.lower()
    if language == "bash":
        return "shell"
    if language == "notebook":
        return "python"
    return language


def classify_by_rules(text: str, rules: list[tuple[str, tuple[str, ...]]], default: str) -> str:
    lowered = text.lower()
    for label, terms in rules:
        if any(term.lower() in lowered for term in terms):
            return label
    return default


def classify_purpose(code: str, context: str = "") -> str:
    return classify_by_rules(f"{context}\n{code}", PURPOSE_RULES, "reference")


def classify_framework(code: str, context: str = "") -> str:
    return classify_by_rules(f"{context}\n{code}", FRAMEWORK_RULES, "general")


def code_preview(code: str, limit: int = 220) -> str:
    text = " ".join(line.strip() for line in code.splitlines() if line.strip())
    return text[:limit]


def unit_id_for(*parts: str) -> str:
    digest = hashlib.sha1("\n".join(parts).encode("utf-8", errors="replace")).hexdigest()[:14]
    return f"code-{digest}"


def extension_for(language: str) -> str:
    return {"r": "R", "python": "py", "shell": "sh"}.get(language, "txt")


def write_code_snippet(source_family: str, unit_id: str, language: str, code: str) -> str:
    ext = extension_for(language)
    target = SNIPPET_ROOT / source_family / f"{unit_id}.{ext}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(code.rstrip() + "\n", encoding="utf-8")
    return rel(target)


def make_unit(
    *,
    source_family: str,
    source_path: str,
    source_title: str,
    language: str,
    code: str,
    purpose: str | None = None,
    framework: str | None = None,
    context: str = "",
    chunk_key: str = "",
) -> CodeUnit | None:
    language = normalize_language(infer_language(language, code))
    if language not in {"r", "python", "shell"}:
        return None
    if not code.strip():
        return None
    purpose = purpose or classify_purpose(code, context)
    framework = framework or classify_framework(code, context)
    module = purpose or "reference"
    unit_id = unit_id_for(source_family, source_path, chunk_key, code[:1000])
    local_code_path = write_code_snippet(source_family, unit_id, language, code)
    return CodeUnit(
        unit_id=unit_id,
        source_family=source_family,
        source_path=source_path,
        source_title=source_title,
        language=language,
        purpose=purpose,
        framework=framework,
        module=module,
        local_code_path=local_code_path,
        line_count=len(code.splitlines()),
        code_preview=code_preview(code),
        context=context[:500],
    )


def collect_bioconductor_units() -> list[CodeUnit]:
    units: list[CodeUnit] = []
    for row in read_jsonl(BIOC_SNIPPETS):
        language = normalize_language(row.get("language", ""))
        if language not in {"r", "python", "shell"}:
            continue
        local = ROOT / row.get("local_path", "")
        if not local.exists():
            continue
        code = local.read_text(encoding="utf-8", errors="replace")
        unit = make_unit(
            source_family="bioconductor",
            source_path=row.get("local_path", ""),
            source_title=row.get("page_title", row.get("page_slug", "")),
            language=language,
            code=code,
            purpose=row.get("purpose") or None,
            framework=classify_framework(code, row.get("context_text", "")),
            context=f"{row.get('source')} / {row.get('context_heading')}: {row.get('context_text', '')}",
            chunk_key=row.get("chunk_id", ""),
        )
        if unit:
            units.append(unit)
    return units


def notebook_to_script(path: Path) -> str:
    try:
        notebook = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError:
        return ""
    lines: list[str] = []
    for idx, cell in enumerate(notebook.get("cells", []), start=1):
        if cell.get("cell_type") != "code":
            continue
        source = cell.get("source", "")
        code = "".join(source) if isinstance(source, list) else str(source)
        if code.strip():
            lines.extend([f"# %% cell {idx}", code.rstrip(), ""])
    return "\n".join(lines).rstrip()


def collect_training_source_units() -> list[CodeUnit]:
    units: list[CodeUnit] = []
    for row in read_jsonl(TRAINING_CODE_MANIFEST):
        language = row.get("language", "")
        if language not in SOURCE_CODE_LANGUAGES:
            continue
        source_path = ROOT / row.get("path", "")
        if not source_path.exists():
            continue
        if language == "notebook":
            code = notebook_to_script(source_path)
            unit_language = "python"
        else:
            code = source_path.read_text(encoding="utf-8", errors="replace")
            unit_language = language
        unit = make_unit(
            source_family="training_2025_source",
            source_path=row.get("path", ""),
            source_title=row.get("source_relative_path", source_path.name),
            language=unit_language,
            code=code,
            purpose=row.get("purpose") or None,
            framework=row.get("framework") or None,
            context=f"course={row.get('course', '')}; status={row.get('status', '')}",
            chunk_key=row.get("source_relative_path", ""),
        )
        if unit:
            units.append(unit)
    return units


FENCE_RE = re.compile(r"```(?P<lang>[A-Za-z0-9_+-]*)\s*\n(?P<code>.*?)(?:\n```|$)", re.DOTALL)


def extract_fenced_code_blocks(markdown: str) -> list[dict[str, str]]:
    blocks = []
    for idx, match in enumerate(FENCE_RE.finditer(markdown), start=1):
        code = match.group("code").strip("\n")
        language = infer_language(match.group("lang"), code)
        if language in {"r", "python", "shell"} and code.strip():
            start = max(0, match.start() - 500)
            context = re.sub(r"\s+", " ", markdown[start : match.start()]).strip()
            blocks.append({"chunk": str(idx), "language": language, "code": code, "context": context[-500:]})
    return blocks


def training_info_by_markdown() -> dict[str, dict]:
    payload = read_json(TRAINING_EXTRACTED_INFO)
    return {item.get("markdown_path", ""): item for item in payload.get("items", [])}


def collect_mineru_code_units() -> list[CodeUnit]:
    units: list[CodeUnit] = []
    info_map = training_info_by_markdown()
    for path in sorted(TRAINING_MINERU_ROOT.rglob("*.md")):
        source_path = rel(path)
        text = path.read_text(encoding="utf-8", errors="replace")
        info = info_map.get(source_path, {})
        title = info.get("title") or path.stem
        context_prefix = f"{info.get('course', '')}; {', '.join(info.get('tasks', []))}"
        for block in extract_fenced_code_blocks(text):
            unit = make_unit(
                source_family="training_2025_mineru",
                source_path=source_path,
                source_title=title,
                language=block["language"],
                code=block["code"],
                context=f"{context_prefix}; {block['context']}",
                chunk_key=block["chunk"],
            )
            if unit:
                units.append(unit)
    return units


def nearby_context(text: str, start: int, end: int, width: int = 160) -> str:
    snippet = text[max(0, start - width) : min(len(text), end + width)]
    return re.sub(r"\s+", " ", snippet).strip()


def collect_code_mentions() -> list[dict]:
    mentions: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    info_map = training_info_by_markdown()
    term_re = re.compile(r"\b(" + "|".join(re.escape(term) for term in sorted(MENTION_TERMS, key=len, reverse=True)) + r")\b", re.I)
    call_re = re.compile(r"\b[A-Za-z][A-Za-z0-9_.:]{2,}\s*\(")
    for path in sorted(TRAINING_MINERU_ROOT.rglob("*.md")):
        source_path = rel(path)
        text = path.read_text(encoding="utf-8", errors="replace")
        info = info_map.get(source_path, {})
        title = info.get("title") or path.stem
        matches = []
        matches.extend(("package_or_tool", m.group(1), m.start(), m.end()) for m in term_re.finditer(text))
        matches.extend(("function_call", m.group(0).rstrip("(").strip(), m.start(), m.end()) for m in call_re.finditer(text))
        per_file = 0
        for mention_type, mention, start, end in matches:
            normalized = mention.strip()
            if len(normalized) < 3:
                continue
            context = nearby_context(text, start, end)
            key = (source_path, normalized.lower(), context[:80])
            if key in seen:
                continue
            seen.add(key)
            mentions.append(
                {
                    "source_path": source_path,
                    "source_title": title,
                    "mention": normalized,
                    "mention_type": mention_type,
                    "purpose": classify_purpose(normalized, context),
                    "framework": classify_framework(normalized, context),
                    "context": context,
                    "status": "mentioned-not-code",
                }
            )
            per_file += 1
            if per_file >= 200:
                break
    return mentions


# Additive metadata and collectors. The legacy collectors and unit_id_for()
# intentionally retain their old inputs so existing code IDs remain stable.
TASK_RULES = PURPOSE_RULES + [
    ("integration", ("harmony", "integrat", "batch", "scvi", "batchelor", "fastmnn")),
    ("pseudobulk", ("pseudobulk", "pseudo-bulk", "aggregateAcrossCells", "AggregateExpression", "pseudo_bulk", "deseqdata")),
    ("composition", ("composition", "abundance", "sccoda", "milo")),
    ("gene-programs", ("gene set", "gene_set", "pathway", "enrichment", "decoupler", "UCell", "AUCell", "GSVA", "GSEA")),
    ("grn", ("regulon", "SCENIC", "regulatory", "grn")),
    ("perturbation", ("perturb", "crispr")),
    ("velocity", ("velocity", "scvelo", "spliced", "unspliced")),
    ("spatial-qc", ("spatial quality", "SpotSweeper", "spatial QC", "SpaceTrooper")),
    ("segmentation", ("segmentation", "segmented", "cellpose", "baysor")),
    ("spatial-domain", ("BayesSpace", "Banksy", "spatial domain", "spatial clustering")),
    ("spatial-variable-genes", ("nnSVG", "spatially variable", "spatial_autocorr", "Moran")),
    ("niche", ("niche", "neighborhood", "邻域", "邻近", "hoodscanR", "imcRtools")),
    ("spatial-statistics", ("spatial statistics", "spdep", "spatstat", "DESpace", "spicyR", "colocalization")),
    ("multimodal", ("multimodal", "totalvi", "CITE-seq", "ADT", "ATAC", "WNN", "immune receptor")),
    ("interoperability", ("interop", "anndataR", "zellkonverter", "reticulate", "SeuratDisk")),
    ("fastq-to-count", ("fastq", "STARsolo", "Cell Ranger", "Space Ranger", "reads to counts")),
    ("environment", ("renv", "conda", "pixi", "BiocManager", "install.packages", "sessionInfo")),
]


def content_digest(code: str) -> str:
    normalized = "\n".join(line.rstrip() for line in code.replace("\r\n", "\n").strip().splitlines())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def infer_dependencies(code: str, language: str) -> list[str]:
    if language == "r":
        return sorted(set(re.findall(r"(?:library|require)\s*\(\s*[\"']?([A-Za-z][A-Za-z0-9.]*)", code) + re.findall(r"\b([A-Za-z][A-Za-z0-9.]*)\s*::", code)))
    if language == "python":
        modules = re.findall(r"^\s*(?:from|import)\s+([A-Za-z_]\w*(?:\.\w+)*)", code, re.M)
        return sorted({m.split('.')[0] for m in modules})
    return []


def read_source_text(path: Path) -> tuple[str, str]:
    """Decode explicitly and strictly, preserving bytes and recording encoding.

    UTF-8/BOM is preferred. Python's declared encoding is respected; GB18030
    supports legacy Chinese R files. Undecodable data is reported, never repaired
    with replacement characters or silently presented as intact source.
    """
    data = path.read_bytes()
    if b"\x00" in data: raise UnicodeError("NUL bytes in a supposed text source")
    try: return data.decode("utf-8-sig"), "utf-8-sig" if data.startswith(b"\xef\xbb\xbf") else "utf-8"
    except UnicodeDecodeError: pass
    if path.suffix.lower() == ".py":
        try:
            encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
            if encoding.lower() not in {"utf-8", "utf-8-sig"}: return data.decode(encoding), encoding
        except (SyntaxError, UnicodeError, LookupError): pass
    return data.decode("gb18030"), "gb18030"


def classify_code_kind(code: str) -> str:
    lines = [line.strip() for line in code.splitlines() if line.strip()]
    if not lines or all(line.startswith("#") for line in lines): return "commentary"
    return "code"


def apply_core_contract(unit: CodeUnit) -> CodeUnit:
    """Curated case scope wins over methods mentioned in limitation comments."""
    if unit.case_id.startswith("scst-core-pbmc-"):
        unit.tasks = ["load-data", "data-import", "qc", "normalization", "feature-selection",
                      "dimensionality-reduction", "clustering", "annotation", "visualization"]
        unit.input_object = ["count matrix", "cell metadata"]
        unit.framework = "seurat" if unit.language == "r" else "scanpy"
        unit.platform = []
        unit.chapter_ids = ["04", "05", "06", "07", "08", "23"]
    elif unit.case_id.startswith("scst-core-pseudobulk-"):
        unit.tasks = ["load-data", "data-import", "qc", "pseudobulk", "differential", "differential-expression", "sample-metadata"]
        unit.input_object = ["count matrix", "donor/condition/cell-type metadata"]
        unit.framework = "bioconductor" if unit.language == "r" else "pydeseq2"
        unit.platform = []
        unit.chapter_ids = ["01", "04", "10", "23"]
    elif unit.case_id.startswith("scst-core-visium-"):
        unit.tasks = ["load-data", "data-import", "qc", "spatial", "spatial-input", "spatial-qc", "visualization"]
        unit.input_object = ["count matrix", "spot coordinates", "tissue image", "scalefactors"]
        unit.framework = "bioconductor" if unit.language == "r" else "scanpy"
        unit.platform = ["Visium"]
        unit.chapter_ids = ["04", "16", "17", "24"]
    else:
        return unit
    unit.tasks = sorted(set(unit.tasks))
    unit.task_evidence = {key:value for key,value in unit.task_evidence.items() if key in unit.tasks}
    return unit


def enrich_unit(unit: CodeUnit) -> CodeUnit:
    code = (ROOT / unit.local_code_path).read_text(encoding="utf-8", errors="replace")
    unit.kind = classify_code_kind(code)
    if "\ufffd" in code:
        unit.kind = "encoding-needs-review"
        unit.adaptation_points.append("历史提取代码含替换字符；保留ID但从可执行检索中排除，需回到原文件严格解码。")
    text = f"{unit.source_title}\n{unit.context}\n{code}".lower()
    executable_text = "\n".join(line for line in code.splitlines() if not line.lstrip().startswith("#")).lower()
    unit.task_evidence = {key:[t for t in terms if t.lower() in executable_text] for key,terms in TASK_RULES if any(t.lower() in executable_text for t in terms)}
    unit.tasks = sorted(set(unit.tasks + [key for key, terms in TASK_RULES if any(t.lower() in text for t in terms)])) or [unit.purpose]
    unit.dependencies = sorted(set(unit.dependencies + infer_dependencies(code, unit.language)))
    object_rules = [("Seurat", ("seurat", "FindClusters", "NormalizeData")), ("AnnData", ("adata", "anndata", "scanpy")), ("SingleCellExperiment", ("sce", "SingleCellExperiment", "logNormCounts")), ("SpatialExperiment", ("spe", "SpatialExperiment", "spatialCoords")), ("count matrix", ("counts", "read10x", "read_mtx"))]
    unit.input_object = sorted(set(unit.input_object + [obj for obj, terms in object_rules if any(t.lower() in text for t in terms)])) or ["source-specific object; inspect preceding chunks"]
    unit.platform = sorted(set(unit.platform + [p for p in ("Visium", "Visium HD", "Xenium", "CosMx", "CODEX", "MERFISH", "Slide-seq", "STEREO-seq") if p.lower() in text]))
    if "visium hd" in unit.source_title.lower() and "Visium" in unit.platform:
        # HD bin/segmented workflows use distinct observation units. A generic
        # readVisium call inside that chapter is not ordinary-Visium support.
        unit.platform.remove("Visium")
    chapter_path = ROOT / "references/scst_chapters.json"
    chapters = json.loads(chapter_path.read_text(encoding="utf-8")) if chapter_path.exists() else []
    # Terminology aliases used by the chapter inventory, without discarding
    # existing task tags imported from legacy logic indexes.
    aliases = {"load-data":["data-import"], "spatial":["spatial-input"], "differential":["differential-expression"], "gene-programs":["gene-set-scoring", "pathway"], "grn":["grn-regulon"], "spatial-domain":["domain"], "spatial-variable-genes":["svg"], "niche":["neighborhood"], "multimodal":["multiome"], "communication":["cell-communication"]}
    for task in list(unit.tasks): unit.tasks.extend(aliases.get(task, []))
    unit.tasks = sorted(set(unit.tasks))
    unit.chapter_ids = sorted(set(unit.chapter_ids) | {c["id"] for c in chapters if set(c.get("tasks", [])) & set(unit.tasks)})
    unit.content_hash = content_digest(code)
    unit.source_context = unit.source_context or {"before":unit.context, "heading":unit.source_title}
    if unit.source_family == "bioconductor":
        manifest = read_json(ROOT / "materials/markdown/bioconductor_books/source_manifest.json")
        packages = manifest.get("packages",{})
        package = next((p for p in sorted(packages,key=len,reverse=True) if p in unit.source_path or unit.context.startswith(p+" /")),None)
        if package: unit.source_version = f"{package} {packages[package].get('version','unrecorded')} / Bioconductor {manifest.get('bioconductor_version','unrecorded')}"
    unit.source_origins = unit.source_origins or [{"source_family":unit.source_family,"source_path":unit.source_path,"source_title":unit.source_title,"source_version":unit.source_version,"source_role":unit.source_role}]
    return apply_core_contract(unit)


def collect_workbuddy_units() -> list[CodeUnit]:
    rows = read_jsonl(ROOT / "materials/markdown/workbuddy_sc00_2026/code_blocks.jsonl")
    # Original English wins over translations; identical code retains every
    # provenance origin but is promoted to one candidate.
    rows.sort(key=lambda r: (r.get("source_role") != "original-english", r["source_path"], int(r["chunk"])))
    by_hash: dict[tuple[str, str], CodeUnit] = {}
    for row in rows:
        digest = (row["language"], content_digest(row["code"]))
        origin = {k:row.get(k, "") for k in ("source_id","source_family","source_path","source_title","source_role","source_version","source_url","chunk","line_start","line_end","chunk_options","source_context")}
        if digest in by_hash:
            by_hash[digest].source_origins.append(origin)
            continue
        unit = make_unit(source_family=row["source_family"], source_path=row["source_path"], source_title=row["source_title"], language=row["language"], code=row["code"], context=row["source_context"]["before"], chunk_key=row["chunk"])
        if unit:
            unit.source_context = row["source_context"]
            unit.chunk_options = row["chunk_options"]
            unit.source_version = row["source_version"]
            unit.source_role = row["source_role"]
            unit.publication_status = "local-provenance-only"
            unit.source_origins = [origin]
            by_hash[digest] = unit
    return list(by_hash.values())


def collect_bioinform_units() -> tuple[list[CodeUnit], list[dict]]:
    manifest = read_jsonl(ROOT / "materials/markdown/bioinform_code_logic/code_manifest.jsonl")
    logic = read_jsonl(ROOT / "materials/markdown/bioinform_code_logic/logic_units.jsonl")
    memberships: dict[str,list[str]] = defaultdict(list)
    for row in logic:
        for source in row.get("source_paths", []): memberships[source].append(row["module_id"])
    units, unavailable, by_hash = [], [], {}
    for row in manifest:
        source = Path(row["source_path"])
        if not source.is_file():
            unavailable.append({"source_path":row["source_path"], "canonical_id":row.get("canonical_id"), "status":"registered-source-unavailable"})
            continue
        language = row.get("language", "")
        try: source_text, source_encoding = read_source_text(source)
        except (UnicodeError, LookupError) as error:
            unavailable.append({"source_path":row["source_path"],"canonical_id":row.get("canonical_id"),"status":"source-encoding-needs-review","error":str(error)})
            continue
        if language == "notebook":
            try: notebook = json.loads(source_text)
            except json.JSONDecodeError as error:
                unavailable.append({"source_path":row["source_path"],"status":"source-notebook-needs-review","error":str(error)})
                continue
            parts = []
            for i,cell in enumerate(notebook.get("cells",[]),1):
                if cell.get("cell_type") != "code": continue
                value = cell.get("source","")
                parts.append(f"# %% cell {i}\n" + ("".join(value) if isinstance(value,list) else str(value)))
            code = "\n\n".join(parts); language = "python"
        elif language == "rmd":
            try:
                from workbuddy_sc00_2026 import parse_blocks
            except ImportError:
                from scripts.ingest.workbuddy_sc00_2026 import parse_blocks
            blocks = [b["code"] for b in parse_blocks(source_text) if b["kind"] == "code" and b["language"] == "r"]
            code = "\n\n".join(blocks); language = "r"
        else: code = source_text
        digest = (language, content_digest(code))
        actual_byte_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        origin = {"source_family":"bioinform-registered","source_path":source.as_posix(), "source_title":row.get("relative_path",source.name), "canonical_id":row.get("canonical_id"), "role":row.get("role"),"source_role":row.get("role"),"source_version":"current source SHA-256 " + actual_byte_hash, "exact_hash":row.get("exact_hash"),"current_byte_sha256":actual_byte_hash,"source_encoding":source_encoding,"registered_hash_matches":actual_byte_hash == row.get("exact_hash")}
        if digest in by_hash:
            by_hash[digest].source_origins.append(origin)
            continue
        unit = make_unit(source_family="bioinform-registered",source_path=source.as_posix(),source_title=row.get("relative_path",source.name),language=language,code=code,context="; ".join(row.get("logic_tags",[])),chunk_key=row.get("canonical_id", ""))
        if unit:
            unit.source_encoding = source_encoding
            unit.source_byte_sha256 = actual_byte_hash
            unit.tasks = row.get("logic_tags",[]) + memberships.get(row.get("relative_path", ""), [])
            unit.input_object = row.get("input_objects", [])
            unit.dependencies = row.get("packages", [])
            unit.source_origins = [origin]
            unit.source_role = row.get("role", "registered-source")
            unit.publication_status = "local-provenance-only"
            unit.source_version = "current source SHA-256 " + actual_byte_hash
            unit.adaptation_points += ["原项目路径与资源需重配；原许可证、数据来源和参数需逐项核实。"]
            units.append(unit); by_hash[digest] = unit
    return units, unavailable


def assign_canonical_ids(units: list[CodeUnit]) -> list[dict]:
    groups: dict[tuple[str,str],list[CodeUnit]] = defaultdict(list)
    for unit in units: groups[(unit.language,unit.content_hash)].append(unit)
    duplicates = []
    for (language,digest), rows in groups.items():
        canonical = rows[0].unit_id
        for unit in rows: unit.canonical_unit_id = canonical
        # A duplicate can contribute retrieval tags and provenance, never local
        # validation status. Evidence belongs only to the tested case script.
        rows[0].tasks = sorted({t for u in rows for t in u.tasks})
        rows[0].input_object = sorted({t for u in rows for t in u.input_object})
        rows[0].platform = sorted({t for u in rows for t in u.platform})
        rows[0].dependencies = sorted({t for u in rows for t in u.dependencies})
        rows[0].chapter_ids = sorted({t for u in rows for t in u.chapter_ids})
        if len(rows)>1 or len(rows[0].source_origins)>1:
            duplicates.append({"language":language,"content_hash":digest,"canonical_unit_id":canonical,"unit_ids":[u.unit_id for u in rows],"source_origins":[o for u in rows for o in u.source_origins]})
    return duplicates


def core_validation_status(script: Path, manifest_path: Path, expected_case_id: str | None = None) -> tuple[str, dict]:
    """Promote only a passed script with matching code and fixed data evidence."""
    if not manifest_path.is_file(): return "generated-not-validated", {}
    manifest = read_json(manifest_path)
    if manifest.get("status") != "passed": return "generated-not-validated", manifest
    if expected_case_id and manifest.get("case_id") != expected_case_id: return "validation-evidence-stale", manifest
    current_hash = hashlib.sha256(script.read_bytes()).hexdigest()
    if manifest.get("script_sha256") != current_hash: return "validation-evidence-stale", manifest
    source_path = Path(manifest.get("source_manifest_path", ""))
    if not source_path.is_absolute(): source_path = ROOT / source_path
    if not source_path.is_file() or not manifest.get("source_manifest_sha256"): return "passed-awaiting-fixed-input-evidence", manifest
    if hashlib.sha256(source_path.read_bytes()).hexdigest() != manifest["source_manifest_sha256"]: return "validation-evidence-stale", manifest
    helper = script.with_name("common.R" if script.suffix == ".R" else "common.py")
    if not helper.is_file() or hashlib.sha256(helper.read_bytes()).hexdigest() != manifest.get("helper_sha256"): return "validation-evidence-stale", manifest
    return "smoke-tested-fixed-input", manifest


def collect_core_cases() -> list[CodeUnit]:
    units = []
    cases = [("pbmc3k", "pbmc", "pbmc", ["load-data", "qc", "normalization", "feature-selection", "dimensionality-reduction", "clustering", "annotation"], ["05","06","07","08","23"]),
             ("kang_pseudobulk", "kang", "pseudobulk", ["pseudobulk", "differential", "sample-metadata"], ["01","10","23"]),
             ("visium", "visium", "visium", ["load-data", "spatial", "spatial-qc", "visualization"], ["16","17","24"])]
    for filename, dataset, case, tasks, chapters in cases:
        for ext, language in [("R", "r"),("py", "python")]:
            script = ROOT / "examples/core" / f"{filename}.{ext}"
            if not script.is_file(): continue
            case_id = f"scst-core-{case}-{'r' if language == 'r' else 'python'}"
            manifest_path = ROOT / "outputs/core_validation" / f"{dataset}_{language}" / "validation_manifest.json"
            status, evidence = core_validation_status(script,manifest_path,case_id)
            code = script.read_text(encoding="utf-8")
            context = f"SCST {case} fixed-input teaching adaptation"
            purpose = classify_purpose(code,context)
            # Index the maintained case file itself, preserving sibling helper
            # imports and avoiding an unreferenced duplicate script copy.
            unit = CodeUnit(unit_id=case_id,source_family="scst-core-adaptation",source_path=rel(script),source_title=case_id,language=language,purpose=purpose,framework=classify_framework(code,context),module=purpose,local_code_path=rel(script),line_count=len(code.splitlines()),code_preview=code_preview(code),context=context)
            unit.case_id = case_id
            unit.tasks = tasks
            unit.chapter_ids = chapters
            unit.validation_status = status
            unit.status = status
            unit.validation_manifest = rel(manifest_path) if manifest_path.is_file() else ""
            unit.tested_input_manifest = evidence.get("source_manifest_path", "")
            unit.tested_input_manifest_sha256 = evidence.get("source_manifest_sha256", "")
            unit.tested_helper_path = rel(script.with_name("common.R" if ext == "R" else "common.py"))
            unit.tested_helper_sha256 = evidence.get("helper_sha256", "")
            unit.source_version = evidence.get("script_sha256", "generated adaptation; no passed hash evidence")
            unit.source_role = "generated-adaptation"
            unit.publication_status = "scst-selected-script"
            unit.adaptation_points = ["实测结论只适用于validation manifest固定输入和参数；新数据或参数变更需重新验证。"] if status == "smoke-tested-fixed-input" else ["适配脚本尚未完成固定输入、环境与代码hash匹配的实测记录。"]
            units.append(unit)
    return units


def relative_link(from_dir: Path, repo_path: str, label: str) -> str:
    target = ROOT / repo_path
    href = Path(rel(target, from_dir)).as_posix()
    return f"[{label}]({href})"


def write_module_pages(units: list[CodeUnit]) -> None:
    by_module: dict[str, list[CodeUnit]] = defaultdict(list)
    for unit in units:
        by_module[unit.module].append(unit)
    MODULE_ROOT.mkdir(parents=True, exist_ok=True)
    for module, rows in sorted(by_module.items()):
        path = MODULE_ROOT / f"{slugify(module)}.md"
        lang_counts = Counter(unit.language for unit in rows)
        framework_counts = Counter(unit.framework for unit in rows)
        lines = [
            "---",
            f"title: {module} code module",
            f"created: {today()}",
            "type: code-pattern",
            "status: generated",
            f"topics: [code-library, {module}]",
            "source_files: [materials/markdown/code_library/code_units.jsonl]",
            "related: []",
            "wiki_role: code",
            f"source_count: {len(rows)}",
            f"last_reviewed: {today()}",
            "claims: []",
            "relations:",
            "  - type: derived_from",
            "    target: ../code_units.jsonl",
            "---",
            "",
            f"# {module} code module",
            "",
            "本页是源材料中抽取出的候选代码模块。状态为 `source-extracted-not-validated`，进入教程或项目复用前仍需补充环境、数据和 smoke test。",
            "",
            "## Counts",
            "",
            "- Language: " + ", ".join(f"`{key}` {value}" for key, value in sorted(lang_counts.items())),
            "- Framework: " + ", ".join(f"`{key}` {value}" for key, value in framework_counts.most_common(12)),
            "",
            "## Code Units",
            "",
            "| ID | Source | Language | Framework | Lines | Code | Preview |",
            "|:---|:---|:---|:---|---:|:---|:---|",
        ]
        for unit in rows[:160]:
            source = unit.source_title.replace("|", "\\|")[:80]
            preview = unit.code_preview.replace("|", "\\|").replace("`", "'")
            lines.append(
                f"| `{unit.unit_id}` | {source} | `{unit.language}` | `{unit.framework}` | {unit.line_count} | "
                f"{relative_link(path.parent, unit.local_code_path, 'code')} | `{preview}` |"
            )
        if len(rows) > 160:
            lines.extend(["", f"_Only the first 160 of {len(rows)} units are shown. Full list: `../code_units.jsonl`._"])
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_index(units: list[CodeUnit], mentions: list[dict]) -> None:
    by_source = Counter(unit.source_family for unit in units)
    by_module = Counter(unit.module for unit in units)
    lines = [
        "---",
        "title: SCIO unified code library",
        f"created: {today()}",
        "type: code-pattern",
        "status: generated",
        "topics: [code-library, single-cell, spatial-transcriptomics]",
        "source_files:",
        "  - materials/markdown/bioconductor_books/code_snippets.jsonl",
        "  - materials/markdown/training_2025/code_manifest.jsonl",
        "  - materials/markdown/training_2025/mineru/",
        "  - materials/markdown/workbuddy_sc00_2026/source_manifest.jsonl",
        "  - materials/markdown/bioinform_code_logic/code_manifest.jsonl",
        "  - examples/core/",
        "related: []",
        "wiki_role: code",
        f"source_count: {len(units)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations: []",
        "---",
        "",
        "# SCIO unified code library",
        "",
        "本目录将当前入库素材中的 R/Python/Shell 代码集中为可检索代码素材库。来源摘录保留未实测状态；精选适配脚本只依据自身固定输入、脚本 hash 与验证 manifest 晋级。",
        "",
        "## Entry Files",
        "",
        "- `code_units.jsonl`: 全部代码单元元数据。",
        "- `code_mentions.jsonl`: MinerU 与 WorkBuddy 文字/口播中提到的函数、包、工具和流程名，不能直接运行。",
        "- `duplicate_groups.jsonl`: 同代码的英文/译文/重复来源关联；旧 unit_id 保持稳定。",
        "- `registered_sources_unavailable.jsonl`: 已登记外部代码无法访问时的缺口。",
        "- `methods/`: 多任务方法卡，连接章节、候选与验证边界。",
        "- `snippets/`: 独立代码文件，按来源分组。",
        "- `modules/`: 按分析任务生成的教材模块入口。",
        "",
        "## Source Counts",
        "",
        "| Source family | Code units |",
        "|:---|---:|",
    ]
    for key, value in sorted(by_source.items()):
        lines.append(f"| `{key}` | {value} |")
    lines.extend(["", "## Module Counts", "", "| Module | Units | Module page |", "|:---|---:|:---|"])
    for module, count in by_module.most_common():
        page = f"modules/{slugify(module)}.md"
        lines.append(f"| `{module}` | {count} | [{page}]({page}) |")
    lines.extend(["", "## Mention Layer", "", f"- Code/tool mentions from MinerU Markdown: {len(mentions)}", ""])
    (CODE_LIBRARY_ROOT / "_index.md").write_text("\n".join(lines), encoding="utf-8")


def write_pattern_summary(units: list[CodeUnit]) -> None:
    by_module = Counter(unit.module for unit in units)
    by_framework = Counter(unit.framework for unit in units)
    lines = [
        "---",
        "title: SCIO 统一代码模块",
        f"created: {today()}",
        "type: code-pattern",
        "status: generated",
        "topics: [code-library, tutorial-materials, reusable-code]",
        "source_files: [materials/markdown/code_library/code_units.jsonl]",
        "related: [../materials/markdown/code_library/_index.md]",
        "wiki_role: code",
        f"source_count: {len(units)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../materials/markdown/code_library/_index.md",
        "---",
        "",
        "# SCIO 统一代码模块",
        "",
        "本页用于后续编写教程教材时定位代码素材。代码按任务模块聚合，仍需经过公开数据、环境文件和 smoke test 才能升级为可运行示例。",
        "",
        "## 优先模块",
        "",
        "| Module | Units |",
        "|:---|---:|",
    ]
    for module, count in by_module.most_common(20):
        lines.append(f"| `{module}` | {count} |")
    lines.extend(["", "## 框架覆盖", "", "| Framework | Units |", "|:---|---:|"])
    for framework, count in by_framework.most_common(20):
        lines.append(f"| `{framework}` | {count} |")
    lines.extend(
        [
            "",
            "## 教材化原则",
            "",
            "- 保留源代码路径和来源标题，避免把摘录代码误认为原创示例。",
            "- 先从 `load-data -> qc -> normalization -> dimensionality-reduction -> clustering -> annotation -> spatial/deconvolution` 这条主线组织教程。",
            "- 每个教程示例必须另建 runner、环境说明和小数据 smoke test；当前库只提供候选素材。",
            "",
        ]
    )
    (ROOT / "patterns" / "code_library_modules.md").write_text("\n".join(lines), encoding="utf-8")


def write_teaching_index(units: list[CodeUnit]) -> None:
    rows = []
    by_module: dict[str, list[CodeUnit]] = defaultdict(list)
    for unit in units:
        by_module[unit.module].append(unit)
    for module, module_units in sorted(by_module.items()):
        languages = ", ".join(sorted({unit.language for unit in module_units}))
        frameworks = ", ".join(framework for framework, _ in Counter(unit.framework for unit in module_units).most_common(4))
        rows.append((module, len(module_units), languages, frameworks))
    lines = [
        "---",
        "title: SCIO 教材代码素材目录",
        f"created: {today()}",
        "type: example-case",
        "status: generated",
        "topics: [tutorial-materials, code-library, examples]",
        "source_files: [materials/markdown/code_library/code_units.jsonl]",
        "related: [../materials/markdown/code_library/_index.md]",
        "wiki_role: example",
        f"source_count: {len(units)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../materials/markdown/code_library/_index.md",
        "---",
        "",
        "# SCIO 教材代码素材目录",
        "",
        "这里是后续编写教程教材时的代码素材入口，不等同于已经验证的教学案例。",
        "",
        "| Module | Units | Languages | Main frameworks | Suggested use |",
        "|:---|---:|:---|:---|:---|",
    ]
    for module, count, languages, frameworks in rows:
        suggested = {
            "load-data": "数据读取与对象结构章节",
            "qc": "质控和过滤章节",
            "normalization": "标准化与批次处理章节",
            "dimensionality-reduction": "PCA/UMAP 可视化章节",
            "clustering": "聚类和细胞群定义章节",
            "annotation": "细胞注释章节",
            "spatial": "空间转录组对象和可视化章节",
            "deconvolution": "空间解卷积和细胞组成章节",
            "communication": "细胞通讯章节",
            "differential": "差异表达和 marker 章节",
        }.get(module, "补充素材或附录")
        lines.append(f"| `{module}` | {count} | {languages} | {frameworks} | {suggested} |")
    lines.append("")
    (ROOT / "examples" / "code_materials_teaching_index.md").write_text("\n".join(lines), encoding="utf-8")


def write_flashcards(units: list[CodeUnit], mentions: list[dict]) -> int:
    target = ROOT / "flashcards" / "code_library_seed_cards.tsv"
    module_counts = Counter(unit.module for unit in units)
    framework_counts = Counter(unit.framework for unit in units)
    rows = [("id", "front", "back", "tags", "source")]
    idx = 1
    for module, count in module_counts.most_common(30):
        rows.append(
            (
                f"code-library-module-{idx:03d}",
                f"`{module}` 模块进入教材示例前需要补什么？",
                f"当前有 {count} 个源代码单元；需要公开数据、环境说明、runner 和 smoke test 才能升级为可运行示例。",
                "code-library;module",
                "materials/markdown/code_library/code_units.jsonl",
            )
        )
        idx += 1
    for framework, count in framework_counts.most_common(20):
        rows.append(
            (
                f"code-library-framework-{idx:03d}",
                f"`{framework}` 在 SCIO 代码库中覆盖什么？",
                f"当前有 {count} 个代码单元或上下文；回到 code library modules 查看对应任务和源路径。",
                "code-library;framework",
                "materials/markdown/code_library/code_units.jsonl",
            )
        )
        idx += 1
    rows.append(
        (
            f"code-library-mentions-{idx:03d}",
            "MinerU Markdown 中的函数/工具 mention 能直接当代码运行吗？",
            f"不能。mention 层有 {len(mentions)} 条记录，只说明资料提到了工具或函数；需要回到源文和代码单元确认实现。",
            "code-library;mentions",
            "materials/markdown/code_library/code_mentions.jsonl",
        )
    )
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerows(rows)
    return len(rows) - 1


def replace_or_append_table_row(path: Path, link: str, type_name: str, desc: str, source: str, external: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    row = f"| {link} | {type_name} | {desc} | {source} | {external} |"
    lines = [line for line in text.splitlines() if link not in line]
    lines.append(row)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def update_indexes() -> None:
    replace_or_append_table_row(
        ROOT / "materials" / "markdown" / "_index.md",
        "[code_library/_index.md](code_library/_index.md)",
        "code-library",
        "统一代码素材库：Bioconductor、WorkBuddy 2026、培训源码、已登记 Bioinform 和精选验证实例。",
        "`materials/markdown/code_library/`",
        "generated",
    )
    replace_or_append_table_row(
        ROOT / "patterns" / "_index.md",
        "[code_library_modules.md](code_library_modules.md)",
        "code-pattern",
        "SCIO 统一代码模块，用于后续教程教材代码素材组织。",
        "`materials/markdown/code_library/code_units.jsonl`",
        "generated",
    )
    replace_or_append_table_row(
        ROOT / "examples" / "_index.md",
        "[code_materials_teaching_index.md](code_materials_teaching_index.md)",
        "example-case",
        "按任务模块组织的教材代码素材目录。",
        "`materials/markdown/code_library/code_units.jsonl`",
        "generated",
    )
    replace_or_append_table_row(
        ROOT / "flashcards" / "_index.md",
        "[code_library_seed_cards.tsv](code_library_seed_cards.tsv)",
        "flashcard-index",
        "统一代码库的模块和框架检索卡。",
        "`materials/markdown/code_library/code_units.jsonl`",
        "generated",
    )


def append_log(summary: dict) -> None:
    path = ROOT / "log.md"
    text = path.read_text(encoding="utf-8") if path.exists() else "# SCIO Project Log\n"
    marker = f"## [{today()}] ingest | SCIO unified code library"
    if marker in text:
        text = text.split(marker, 1)[0].rstrip() + "\n"
    lines = [
        "",
        marker,
        "",
        f"- 代码单元：{summary['code_unit_count']} 个，写入 `materials/markdown/code_library/code_units.jsonl` 和 `snippets/`。",
        f"- 代码/工具 mention：{summary['mention_count']} 条，写入 `materials/markdown/code_library/code_mentions.jsonl`。",
        f"- 模块页：{summary['module_count']} 个，位于 `materials/markdown/code_library/modules/`。",
        "- 边界：所有代码均为源材料抽取态，尚未升级为本地验证示例。",
        "",
    ]
    path.write_text(text.rstrip() + "\n" + "\n".join(lines), encoding="utf-8")


def write_method_cards(units: list[CodeUnit]) -> int:
    """Task cards connect chapters, candidates and evidence without validation claims."""
    target = CODE_LIBRARY_ROOT / "methods"
    target.mkdir(parents=True, exist_ok=True)
    chapter_path = ROOT / "references/scst_chapters.json"
    chapters_data = json.loads(chapter_path.read_text(encoding="utf-8")) if chapter_path.exists() else []
    tasks = sorted({task for u in units for task in u.tasks} | {task for c in chapters_data for task in c.get("tasks", [])})
    for task in tasks:
        selected = [u for u in units if task in u.tasks and u.canonical_unit_id == u.unit_id and u.kind == "code"]
        chapters = sorted({cid for u in selected for cid in u.chapter_ids} | {c["id"] for c in chapters_data if task in c.get("tasks",[])})
        text = ["---", f"title: {task} 方法检索卡", f"created: {today()}", "type: method-note", "status: generated", f"topics: [{task}, code-retrieval]", "source_files: [materials/markdown/code_library/code_units.jsonl]", "related: []", "wiki_role: method", f"source_count: {len(selected)}", f"last_reviewed: {today()}", "claims: []", "relations:", "  - type: derived_from", "    target: ../code_units.jsonl", "---", "", f"# {task}", "", f"章节关联：{', '.join(chapters) or '待映射'}。", "", "候选代码提供来源线索。查看前面的数据读取代码，确认输入对象，再核对样本设计、依赖版本与参数；适配后的代码另存。", "", "使用 `scripts/query_code_library.py --task " + task + " --json` 获取带来源和适配点的完整候选。", "", "| ID | Language | Input | Dependencies | Validation | Candidate |", "|:---|:---|:---|:---|:---|:---|"]
        if not selected: text.extend(["", "当前统一索引没有精确匹配此任务的可执行代码。章节可说明设计与方法，具体实现仍需查官方文档核实；文字提及不能作为可执行代码。", ""])
        for u in selected[:30]:
            text.append(f"| `{u.unit_id}` | {u.language} | {'; '.join(u.input_object)} | {', '.join(u.dependencies)} | {u.validation_status} | {relative_link(target,u.local_code_path,'code')} |")
        text.extend(["", "## 案例与验证记录", ""])
        cases = [u for u in selected if u.case_id]
        if not cases: text.append("此任务目前没有独立实测核心案例；基础实例的结果不能直接支持这一专项方法。")
        for case in cases:
            evidence = relative_link(target,case.validation_manifest,"validation manifest") if case.validation_manifest else "尚无manifest"
            text.append(f"- `{case.case_id}`：`{case.validation_status}`；{evidence}。")
        text.extend(["", "案例的 runner、环境、数据 hash 和实测记录由独立验证层维护。验证只适用于相应脚本和案例，其他来源代码保留原状态。", ""])
        (target/f"{slugify(task)}.md").write_text("\n".join(text),encoding="utf-8")
    return len(tasks)


def build_library(*, log: bool = True) -> dict:
    CODE_LIBRARY_ROOT.mkdir(parents=True, exist_ok=True)
    units = []
    units.extend(collect_bioconductor_units())
    units.extend(collect_training_source_units())
    units.extend(collect_mineru_code_units())
    legacy_ids = [u.unit_id for u in units]
    units.extend(collect_workbuddy_units())
    bioinform, unavailable = collect_bioinform_units()
    units.extend(bioinform)
    units.extend(collect_core_cases())
    units = [enrich_unit(u) for u in units]
    duplicates = assign_canonical_ids(units)
    mentions = collect_code_mentions() + read_jsonl(ROOT / "materials/markdown/workbuddy_sc00_2026/code_mentions.jsonl")

    unit_rows = [asdict(unit) for unit in units]
    write_jsonl(CODE_UNITS_JSONL, unit_rows)
    write_jsonl(CODE_MENTIONS_JSONL, mentions)
    write_jsonl(CODE_LIBRARY_ROOT / "duplicate_groups.jsonl", duplicates)
    write_jsonl(CODE_LIBRARY_ROOT / "registered_sources_unavailable.jsonl", unavailable)
    (CODE_LIBRARY_ROOT / "legacy_unit_ids.json").write_text(json.dumps(legacy_ids,indent=2)+"\n",encoding="utf-8")
    method_card_count = write_method_cards(units)
    write_module_pages(units)
    write_index(units, mentions)
    write_pattern_summary(units)
    write_teaching_index(units)
    flashcard_count = write_flashcards(units, mentions)
    update_indexes()
    summary = {
        "code_unit_count": len(units),
        "mention_count": len(mentions),
        "module_count": len({unit.module for unit in units}),
        "flashcard_count": flashcard_count,
        "source_counts": dict(Counter(unit.source_family for unit in units)),
        "language_counts": dict(Counter(unit.language for unit in units)),
        "canonical_count": sum(u.canonical_unit_id == u.unit_id for u in units),
        "duplicate_group_count": len(duplicates),
        "registered_source_unavailable_count": len(unavailable),
        "method_card_count": method_card_count,
        "legacy_unit_count": len(legacy_ids),
        "kind_counts": dict(Counter(u.kind for u in units)),
        "source_encoding_counts": dict(Counter(u.source_encoding for u in units if u.source_family == 'bioinform-registered')),
        "executable_candidate_count": sum(u.kind == "code" and u.canonical_unit_id == u.unit_id for u in units),
        "validation_status_counts": dict(Counter(u.validation_status for u in units)),
    }
    (CODE_LIBRARY_ROOT / "build_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if log: append_log(summary)
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Write code library outputs.")
    parser.add_argument("--no-log", action="store_true", help="Leave the root log for coordinated maintenance.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.write:
        parser.error("Choose --write")
    print(json.dumps(build_library(log=not args.no_log), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
