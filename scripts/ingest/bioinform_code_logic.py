"""Index reusable logic from local G:/Bioinform R/Python code.

The Bioinform tree is an external provenance layer. This script reads code
files, records source paths and hashes, then writes SCIO wiki manifests and
generated pattern seeds without copying source code into the workspace.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BIOINFORM_ROOT = Path("G:/Bioinform")
CODE_EXTENSIONS = {".r", ".rmd", ".py", ".ipynb", ".qmd"}

ROLE_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("checkpoint_or_cache", re.compile(r"(?i)(/\.ipynb_checkpoints/|checkpoint|__pycache__)")),
    ("old_or_archive", re.compile(r"(?i)(/old/|/archive/|/archives/|/legacy/|/bak/|/backup/|deprecated)")),
    (
        "third_party_package",
        re.compile(
            r"(?i)(Rtoolbox-master|seurat-wrappers-master|seurat-disk-master|"
            r"UCell-master|jjAnno-master|ggunchull-main|SepstratifieR|"
            r"/resource/|/resources/|/third_party/|/third-party/|/vendor/|/vignettes/|/docs/)"
        ),
    ),
    ("explicit_example_or_tutorial", re.compile(r"(?i)(/examples?/|教程|案例|/Lab[0-9]+/|STAT115|README\.Rmd)")),
    ("application_case", re.compile(r"(?i)^(scStroke|scDC|scHCC-ST|Pan_Fib|05_GZ_scRNA_FMRP_science|scCRC-ST)(/|$)")),
    (
        "method_training_project",
        re.compile(
            r"(?i)^(SC00|SC00_TA|SC00_GRN|SC00-GRN-2025|SC00_RM|"
            r"SP00-CellNiche-2025|scMST_scib|04_GZ_scRNA_gene_sets|GZ|"
            r"果子学生信SC00大课20230603|果子学生信SCMST单细胞大师班|"
            r"scMST_ImmuneDictionary)(/|$)"
        ),
    ),
]

FRAMEWORK_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("Seurat", re.compile(r"(?i)\bSeurat\b|NormalizeData|FindVariableFeatures|RunPCA|RunUMAP|FindClusters")),
    ("Scanpy/AnnData", re.compile(r"(?i)\bscanpy\b|\banndata\b|read_h5ad|read_visium|sc\.pp|sc\.tl|sc\.pl")),
    ("SingleCellExperiment", re.compile(r"(?i)SingleCellExperiment|\bSCE\b")),
    ("SpatialExperiment", re.compile(r"(?i)SpatialExperiment|\bSPE\b")),
    ("STARsolo", re.compile(r"(?i)STARsolo|solo_count")),
    ("scVelo", re.compile(r"(?i)scVelo|velocity|velocyto")),
    ("SCENIC/pySCENIC", re.compile(r"(?i)SCENIC|pySCENIC|RcisTarget|GENIE3|regulon")),
    ("RCTD", re.compile(r"(?i)\bRCTD\b|spacexr")),
    ("cell2location", re.compile(r"(?i)cell2location")),
    ("Harmony", re.compile(r"(?i)Harmony|RunHarmony")),
    ("scVI/totalVI", re.compile(r"(?i)\bscVI\b|totalVI|scvi")),
    ("Symphony", re.compile(r"(?i)symphony")),
    ("ProjectSVR", re.compile(r"(?i)ProjectSVR")),
    ("scIB", re.compile(r"(?i)\bscib\b")),
    ("CellChat", re.compile(r"(?i)CellChat")),
    ("LIANA", re.compile(r"(?i)\bLIANA\b|liana")),
    ("NicheNet", re.compile(r"(?i)NicheNet|nichenet")),
    ("COMMOT", re.compile(r"(?i)COMMOT|commot")),
    ("BANKSY", re.compile(r"(?i)BANKSY")),
    ("BayesSpace", re.compile(r"(?i)BayesSpace")),
    ("CosMx", re.compile(r"(?i)CosMx|NanoString")),
    ("Xenium", re.compile(r"(?i)Xenium")),
    ("Visium", re.compile(r"(?i)Visium|Load10X_Spatial|read_visium")),
]


@dataclass(frozen=True)
class ModuleRule:
    module_id: str
    analysis_row: str
    pattern: re.Pattern[str]
    required_inputs: tuple[str, ...]
    core_steps: tuple[str, ...]
    outputs: tuple[str, ...]
    canonical_pattern: re.Pattern[str]


MODULE_RULES: list[ModuleRule] = [
    ModuleRule(
        "fastq-to-count",
        "FASTQ-to-count",
        re.compile(r"(?i)(STARsolo|cellranger|Cell Ranger|FASTQ|whitelist|solo_count|kb-python|kallisto|bustools|alevin|velocyto)"),
        ("FASTQ files", "chemistry or whitelist", "reference genome"),
        ("配置 barcode/UMI 和参考基因组", "生成 count matrix", "保留 feature/barcode metadata"),
        ("count matrix", "feature/barcode tables", "run manifest"),
        re.compile(r"(?i)(STARsolo|solo_count|FASTQ|whitelist|04_GZ_STARsolo)"),
    ),
    ModuleRule(
        "post-count-qc",
        "Post-count QC/annotation/UMAP",
        re.compile(
            r"(?i)(Read10X|Read10X_h5|read_h5ad|Load10X_Spatial|PercentageFeatureSet|percent\.mt|"
            r"DoubletFinder|scDblFinder|SoupX|decontX|NormalizeData|SCTransform|FindVariableFeatures|"
            r"ScaleData|RunPCA|RunUMAP|FindNeighbors|FindClusters|highly_variable_genes|normalize_total|log1p)"
        ),
        ("count matrix", "sample metadata", "raw counts"),
        ("读取对象", "计算 QC 指标", "归一化和高变基因", "PCA/UMAP/聚类"),
        ("QC-passed object", "cluster labels", "UMAP coordinates"),
        re.compile(r"(?i)(single_sample|multiple_samples|regular_step|preprocess|QC|qc|Seurat_regular)"),
    ),
    ModuleRule(
        "annotation-integration",
        "Post-count QC/annotation/UMAP",
        re.compile(
            r"(?i)(SingleR|Azimuth|celldex|FindAllMarkers|FindMarkers|\bmarker\b|celltypist|"
            r"annotation|annotaion|GPT-annotation|FindIntegrationAnchors|IntegrateData|Harmony|"
            r"RunHarmony|scVI|totalVI|RPCA|fastMNN|MNN|LIGER|scanorama|bbknn|symphony|ProjectSVR|label_transfer|scib)"
        ),
        ("QC-passed object", "reference labels or marker genes", "batch/sample metadata"),
        ("寻找 marker 或参考标签", "执行 batch correction/reference mapping", "回写 cell type 和整合 embedding"),
        ("annotated object", "integration embedding", "marker table"),
        re.compile(r"(?i)(annotation|annotaion|integration|integeration|SC00_RM|scMST_scib|label_transfer|symphony|ProjectSVR)"),
    ),
    ModuleRule(
        "trajectory-velocity",
        "Downstream statistics",
        re.compile(r"(?i)(Monocle|slingshot|palantir|scVelo|velocity|RNA velocity|CytoTRACE|pseudotime|lineage|differentiation_potential|tricycle)"),
        ("QC-passed object", "cluster/cell type labels", "spliced/unspliced or lineage features"),
        ("构建轨迹或 velocity 对象", "推断 pseudotime/lineage", "识别动态基因"),
        ("pseudotime vector", "lineage assignment", "dynamic gene table"),
        re.compile(r"(?i)(trajectory|velocity|palantir|scVelo|lineage|CytoTRACE)"),
    ),
    ModuleRule(
        "grn-regulon",
        "Downstream statistics",
        re.compile(r"(?i)(SCENIC|pySCENIC|AUCell|regulon|GENIE3|RcisTarget|\bTF\b|transcription factor|decoupleR|dorothea|SC00_GRN|GRN)"),
        ("expression matrix", "TF/regulon database", "cell metadata"),
        ("构建 metacell 或表达输入", "推断 regulon/TF module", "计算 regulon activity/specificity"),
        ("regulon activity matrix", "TF module table", "network plot"),
        re.compile(r"(?i)(SC00_GRN|SC00-GRN|GRN|scenic|regulon|tf_module)"),
    ),
    ModuleRule(
        "gene-set-scoring",
        "Downstream statistics",
        re.compile(r"(?i)(AddModuleScore|UCell|AUCell|GSVA|ssGSEA|msigdbr|fgsea|\bGSEA\b|clusterProfiler|signature|module score|gene set)"),
        ("expression object", "gene sets or signatures", "cell/sample labels"),
        ("准备 gene set", "计算 signature score", "比较 cell type/sample/condition"),
        ("score matrix", "enrichment table", "signature plots"),
        re.compile(r"(?i)(gene_sets|GSEA|GSVA|UCell|AUCell|AddModuleScore|clusterProfiler)"),
    ),
    ModuleRule(
        "downstream-statistics",
        "Downstream statistics",
        re.compile(r"(?i)(pseudobulk|edgeR|DESeq2|limma|miloR|\bMilo\b|\bAugur\b|differential abundance|\bDEG(s)?\b|FindMarkers|\bwilcox\b|mixed model|\bDA\b)"),
        ("QC-passed object", "condition labels", "sample/donor statistical unit"),
        ("定义比较设计", "构建 pseudobulk 或邻域统计对象", "执行差异表达/差异丰度"),
        ("DE table", "DA table", "comparison plots"),
        re.compile(r"(?i)(pseudobulk|edgeR|DESeq2|limma|Milo|Augur|differential|diff|DEG)"),
    ),
    ModuleRule(
        "spatial-io-qc",
        "Post-count QC/annotation/UMAP",
        re.compile(r"(?i)(Visium|SpatialFeaturePlot|SpatialDimPlot|spatial|stereo-seq|Stereo|Slide-seq|10X HD|\bHD\b|CosMx|NanoString|Xenium|CODEX|tissue_positions|coordinates|coords|read_visium|Load10X_Spatial)"),
        ("spatial count matrix", "coordinates", "image or segmentation metadata"),
        ("读取空间对象", "校验坐标和图像", "执行空间 QC 和基础可视化"),
        ("spatial object", "coordinate table", "QC plots"),
        re.compile(r"(?i)(GZ_ST|11_GZ_ST|SP00-CellNiche|Visium|CosMx|Xenium|spatial|Spatial|tissue_positions)"),
    ),
    ModuleRule(
        "spatial-deconvolution",
        "Downstream statistics",
        re.compile(r"(?i)(\bRCTD\b|cell2location|deconv|deconvolution|Tangram|stereoscope|SPOTlight|cell type proportion|label transfer)"),
        ("spatial object", "single-cell reference", "cell type labels"),
        ("准备 reference 和 spatial query", "估计 spot/bin cell type composition", "回写比例或 label"),
        ("cell type proportion matrix", "deconvolution plots", "mapped spatial object"),
        re.compile(r"(?i)(RCTD|cell2location|deconv|deconvolution|GZ_ST|11_GZ_ST)"),
    ),
    ModuleRule(
        "spatial-niche-domain",
        "Downstream statistics",
        re.compile(r"(?i)(BANKSY|BayesSpace|SpaGCN|niche|neighborhood|neighbourhood|cooccurrence|co-?occur|CellCharter|scniche|domain|hotspot|Moran)"),
        ("spatial object", "coordinates", "cell type or expression features"),
        ("构建空间邻接/域模型", "识别 niche/domain/hotspot", "比较跨 slide 或 condition 的空间结构"),
        ("niche/domain labels", "co-occurrence table", "spatial domain plots"),
        re.compile(r"(?i)(SP00-CellNiche|niche|BANKSY|BayesSpace|hotspot|domain|cooccurrence)"),
    ),
    ModuleRule(
        "spatial-communication",
        "Downstream statistics",
        re.compile(r"(?i)(CellChat|LIANA|NicheNet|COMMOT|SpaTalk|CellPhoneDB|MISTy|ligand|receptor|LR_pairs|communication)"),
        ("annotated single-cell or spatial object", "ligand-receptor database", "sender/receiver labels"),
        ("构建 communication 输入", "筛选 ligand-receptor/pathway", "比较条件或空间邻近关系"),
        ("LR pair table", "pathway activity table", "communication network plot"),
        re.compile(r"(?i)(GZ_CCC|CellChat|LIANA|NicheNet|COMMOT|ligand|receptor|LR_pairs|communication)"),
    ),
    ModuleRule(
        "visualization",
        "Auxiliary visualization",
        re.compile(r"(?i)(DimPlot|FeaturePlot|VlnPlot|DotPlot|SpatialPlot|SpatialFeaturePlot|ggplot|plot_|heatmap|pheatmap|sankey|visualization|可视化)"),
        ("analysis object", "feature/label metadata"),
        ("选择展示变量", "绘制 embedding/spatial/heatmap/network", "导出图形"),
        ("figures", "plot-ready tables"),
        re.compile(r"(?i)(plot|visual|heatmap|sankey|vd_plot|network_plot)"),
    ),
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def rel(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def language_for_path(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".ipynb":
        return "notebook"
    if suffix == ".r":
        return "r"
    if suffix == ".rmd":
        return "rmd"
    if suffix == ".py":
        return "python"
    if suffix == ".qmd":
        return "qmd"
    return suffix.lstrip(".") or "unknown"


def iter_code_paths(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in CODE_EXTENSIONS)


def extract_notebook_code(path: Path) -> str:
    try:
        payload = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError:
        return ""
    cells: list[str] = []
    for cell in payload.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        source = cell.get("source", "")
        if isinstance(source, list):
            cells.append("".join(str(part) for part in source))
        else:
            cells.append(str(source))
    return "\n".join(cells)


def read_code_text(path: Path) -> str:
    if path.suffix.lower() == ".ipynb":
        return extract_notebook_code(path)
    return path.read_text(encoding="utf-8", errors="replace")


def classify_role(relative_path: str) -> str:
    normalized = relative_path.replace("\\", "/")
    for role, pattern in ROLE_RULES:
        if pattern.search(normalized):
            return role
    return "other"


def eligible_for_pattern(role: str) -> bool:
    return role in {"method_training_project", "other"}


def detect_frameworks(text: str) -> list[str]:
    return [name for name, pattern in FRAMEWORK_RULES if pattern.search(text)]


def detect_packages(text: str) -> list[str]:
    packages: set[str] = set()
    for match in re.finditer(r"(?m)^\s*(?:library|require)\s*\(\s*['\"]?([A-Za-z0-9_.]+)", text):
        packages.add(match.group(1))
    for match in re.finditer(r"(?m)^\s*(?:import|from)\s+([A-Za-z0-9_]+)", text):
        packages.add(match.group(1))
    return sorted(packages)


def detect_logic_tags(relative_path: str, text: str) -> list[str]:
    haystack = f"{relative_path}\n{text}"
    return [rule.module_id for rule in MODULE_RULES if rule.pattern.search(haystack)]


def module_by_id(module_id: str) -> ModuleRule:
    for rule in MODULE_RULES:
        if rule.module_id == module_id:
            return rule
    raise KeyError(module_id)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def normalize_code(text: str) -> str:
    text = re.sub(r"(?m)^\s*(#|//).*$", "", text)
    return re.sub(r"\s+", "", text).lower()


def record_for_path(path: Path, root: Path) -> dict:
    relative_path = rel(path, root)
    code = read_code_text(path)
    normalized = normalize_code(code)
    role = classify_role(relative_path)
    tags = detect_logic_tags(relative_path, code)
    return {
        "source_path": str(path.resolve()),
        "relative_path": relative_path,
        "language": language_for_path(path),
        "role": role,
        "eligible_for_pattern": eligible_for_pattern(role),
        "project_family": relative_path.split("/", 1)[0],
        "analysis_row": sorted({module_by_id(tag).analysis_row for tag in tags}),
        "logic_tags": tags,
        "frameworks": detect_frameworks(f"{relative_path}\n{code}"),
        "packages": detect_packages(code),
        "input_objects": sorted({item for tag in tags for item in module_by_id(tag).required_inputs}),
        "outputs": sorted({item for tag in tags for item in module_by_id(tag).outputs}),
        "exact_hash": sha256_text(code),
        "normalized_hash": sha256_text(normalized) if normalized else "",
        "canonical_id": "",
        "duplicate_group_id": "",
        "size_bytes": path.stat().st_size,
        "validation_status": "generated" if eligible_for_pattern(role) else "reference-only",
    }


def base_canonical_sort_key(record: dict) -> tuple[int, int, str]:
    priority = {
        "method_training_project": 0,
        "other": 1,
        "application_case": 2,
        "explicit_example_or_tutorial": 3,
        "old_or_archive": 4,
        "checkpoint_or_cache": 5,
        "third_party_package": 6,
    }.get(record["role"], 9)
    return (priority, len(record["relative_path"]), record["relative_path"].lower())


def choose_canonical(records: Iterable[dict], module_id: str | None = None) -> dict:
    rows = list(records)
    if module_id is None:
        return sorted(rows, key=base_canonical_sort_key)[0]
    rule = module_by_id(module_id)
    return sorted(
        rows,
        key=lambda record: (
            0 if rule.canonical_pattern.search(record["relative_path"]) else 1,
            *base_canonical_sort_key(record),
        ),
    )[0]


def build_duplicate_groups(records: list[dict]) -> list[dict]:
    groups: list[dict] = []
    for kind, key_name in (("exact", "exact_hash"), ("normalized", "normalized_hash")):
        by_hash: dict[str, list[dict]] = defaultdict(list)
        for record in records:
            if record.get(key_name):
                by_hash[record[key_name]].append(record)
        for digest, members in sorted(by_hash.items()):
            if len(members) < 2:
                continue
            group_id = f"{kind}-{digest[:12]}"
            canonical = choose_canonical(members)
            paths = sorted(member["relative_path"] for member in members)
            groups.append(
                {
                    "duplicate_group_id": group_id,
                    "kind": kind,
                    "hash": digest,
                    "canonical_source": canonical["relative_path"],
                    "source_paths": paths,
                    "source_count": len(paths),
                }
            )
            if kind == "normalized":
                for member in members:
                    member["duplicate_group_id"] = group_id
    return sorted(groups, key=lambda item: (item["kind"], item["canonical_source"]))


def build_logic_units(records: list[dict]) -> list[dict]:
    units: list[dict] = []
    for rule in MODULE_RULES:
        tagged = [record for record in records if rule.module_id in record["logic_tags"]]
        eligible = [record for record in tagged if record["eligible_for_pattern"]]
        selected = eligible or [record for record in tagged if record["role"] == "application_case"]
        if not selected:
            continue
        canonical = choose_canonical(selected, rule.module_id)
        units.append(
            {
                "module_id": rule.module_id,
                "analysis_row": rule.analysis_row,
                "logic_tags": [rule.module_id],
                "language": sorted({record["language"] for record in selected}),
                "frameworks": sorted({framework for record in selected for framework in record["frameworks"]}),
                "source_paths": sorted({record["relative_path"] for record in selected}),
                "canonical_source": canonical["relative_path"],
                "required_inputs": list(rule.required_inputs),
                "core_steps": list(rule.core_steps),
                "outputs": list(rule.outputs),
                "validation_status": "generated" if eligible else "needs_review",
                "source_count": len({record["relative_path"] for record in selected}),
                "backfill_from_case": not bool(eligible),
            }
        )
    return units


def scan_code_root(root: Path | str = DEFAULT_BIOINFORM_ROOT) -> dict:
    root = Path(root)
    records = [record_for_path(path, root) for path in iter_code_paths(root)]
    duplicate_groups = build_duplicate_groups(records)
    for index, record in enumerate(sorted(records, key=lambda item: item["relative_path"]), start=1):
        record["canonical_id"] = f"bioinform-code-{index:04d}"
    logic_units = build_logic_units(records)
    module_counts = dict(Counter(tag for record in records for tag in record["logic_tags"]))
    return {
        "generated_at": utc_now(),
        "root": str(root.resolve()),
        "record_count": len(records),
        "records": records,
        "duplicate_groups": duplicate_groups,
        "logic_units": logic_units,
        "role_counts": dict(Counter(record["role"] for record in records)),
        "module_counts": module_counts,
        "logic_counts": module_counts,
    }


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def replace_or_append_table_row(path: Path, link: str, type_name: str, desc: str, source: str, external: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    row = f"| {link} | {type_name} | {desc} | {source} | {external} |"
    if row in text:
        return
    lines = [line for line in text.splitlines() if link not in line]
    if not lines:
        lines = ["# Index", "", "| File | Type | One-line Description | Source Files | External References |", "|:---|:---|:---|:---|:---|"]
    lines.append(row)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_source_manifest(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "relative_path",
        "source_path",
        "language",
        "role",
        "eligible_for_pattern",
        "project_family",
        "logic_tags",
        "frameworks",
        "duplicate_group_id",
        "validation_status",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for record in records:
            row = {key: record.get(key, "") for key in columns}
            row["logic_tags"] = ";".join(record.get("logic_tags", []))
            row["frameworks"] = ";".join(record.get("frameworks", []))
            writer.writerow(row)


def build_markdown_index(result: dict) -> str:
    return "\n".join(
        [
            "---",
            "title: G Bioinform 代码逻辑索引",
            f"created: {today()}",
            "type: source-summary",
            "status: generated",
            "topics: [bioinform-code-logic, code-library]",
            "source_files: [code_manifest.jsonl, logic_units.jsonl, duplicate_groups.jsonl]",
            "related: []",
            "wiki_role: source-summary",
            f"source_count: {result['record_count']}",
            f"last_reviewed: {today()}",
            "claims: []",
            "relations: []",
            "---",
            "",
            "# G Bioinform 代码逻辑索引",
            "",
            f"- scanned root: `{result['root']}`",
            f"- records: {result['record_count']}",
            f"- logic units: {len(result['logic_units'])}",
            f"- duplicate groups: {len(result['duplicate_groups'])}",
            "",
        ]
    )


def write_source_summary(path: Path, root: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        "title: G Bioinform 代码逻辑来源层",
        f"created: {today()}",
        "type: source-summary",
        "status: generated",
        "topics: [bioinform-code, single-cell, spatial-transcriptomics, provenance]",
        "source_files: [references/bioinform_code_logic_source_manifest.csv]",
        "related: [../methods/bioinform_code_logic_method_map.md, ../../patterns/bioinform_code_logic_patterns.md]",
        "wiki_role: source-summary",
        f"source_count: {result['record_count']}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: G:/Bioinform",
        "---",
        "",
        "# G Bioinform 代码逻辑来源层",
        "",
        f"`{root}` 是外部 provenance root。本次只读取 R/Python/notebook 源码并生成 hash、分类、模块和路径索引，不复制原始源码全文，也不改写外部目录。",
        "",
        "## 边界",
        "",
        "- 原始源码保留在 `G:/Bioinform`，本仓库只保存 manifest、方法图谱和模式种子。",
        "- 第三方包源码、checkpoint、旧版本、显式 examples/tutorial 和具体应用案例默认不提升为 pattern。",
        "- 没有 runner 或 smoke test 的条目保持 `generated` 或 `needs_review`，不能声称本地验证可运行。",
        "",
        "## 当前抽取概览",
        "",
        "| Role | Count |",
        "|:---|---:|",
    ]
    for role, count in sorted(result["role_counts"].items()):
        lines.append(f"| `{role}` | {count} |")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_method_map(path: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        "title: G Bioinform 代码逻辑方法图谱",
        f"created: {today()}",
        "type: method-note",
        "status: generated",
        "topics: [bioinform-code, method-map, single-cell, spatial-transcriptomics]",
        "source_files: [materials/markdown/bioinform_code_logic/logic_units.jsonl]",
        "related: [../sources/G_Bioinform_code_logic.md, ../../patterns/bioinform_code_logic_patterns.md]",
        "wiki_role: method",
        f"source_count: {len(result['logic_units'])}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../../materials/markdown/bioinform_code_logic/logic_units.jsonl",
        "---",
        "",
        "# G Bioinform 代码逻辑方法图谱",
        "",
        "按 SCIO 三行模型和空间下游模块整理。此页描述分析步骤，不复现具体项目案例。",
        "",
    ]
    by_row: dict[str, list[dict]] = defaultdict(list)
    for unit in result["logic_units"]:
        by_row[unit["analysis_row"]].append(unit)
    for row in ("FASTQ-to-count", "Post-count QC/annotation/UMAP", "Downstream statistics", "Auxiliary visualization"):
        if row not in by_row:
            continue
        lines.extend([f"## {row}", "", "| Module | Core Steps | Canonical Source | Sources |", "|:---|:---|:---|---:|"])
        for unit in sorted(by_row[row], key=lambda item: item["module_id"]):
            steps = "<br>".join(unit["core_steps"])
            lines.append(f"| `{unit['module_id']}` | {steps} | `{unit['canonical_source']}` | {unit['source_count']} |")
        lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_patterns(path: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        "title: G Bioinform 代码逻辑模式种子",
        f"created: {today()}",
        "type: code-pattern",
        "status: generated",
        "topics: [bioinform-code, code-patterns, single-cell, spatial-transcriptomics]",
        "source_files: [materials/markdown/bioinform_code_logic/logic_units.jsonl]",
        "related: [../knowledge/methods/bioinform_code_logic_method_map.md]",
        "wiki_role: code",
        f"source_count: {len(result['logic_units'])}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../materials/markdown/bioinform_code_logic/logic_units.jsonl",
        "---",
        "",
        "# G Bioinform 代码逻辑模式种子",
        "",
        "这些条目是去重后的流程/模块级 pattern seeds，不是 runner-backed workflow。`validation_status` 未达到 smoke test 前保持 `generated` 或 `needs_review`。",
        "",
    ]
    for unit in result["logic_units"]:
        lines.extend(
            [
                f"## `{unit['module_id']}`",
                "",
                f"- analysis_row: `{unit['analysis_row']}`",
                f"- language: `{', '.join(unit['language']) or 'unknown'}`",
                f"- frameworks: `{', '.join(unit['frameworks']) or 'general'}`",
                f"- canonical_source: `{unit['canonical_source']}`",
                f"- source_count: {unit['source_count']}",
                f"- validation_status: `{unit['validation_status']}`",
                f"- required_inputs: {', '.join(unit['required_inputs'])}",
                f"- core_steps: {' -> '.join(unit['core_steps'])}",
                f"- outputs: {', '.join(unit['outputs'])}",
                "",
            ]
        )
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_flashcards(path: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [("id", "front", "back", "tags", "source")]
    for index, unit in enumerate(result["logic_units"], start=1):
        rows.append(
            (
                f"bioinform-code-logic-{index:03d}",
                f"`{unit['module_id']}` 在 G:/Bioinform 素材中对应什么流程？",
                f"{unit['analysis_row']}；核心步骤：{' -> '.join(unit['core_steps'])}；状态 {unit['validation_status']}。",
                f"bioinform-code-logic;{unit['module_id']}",
                "materials/markdown/bioinform_code_logic/logic_units.jsonl",
            )
        )
    with path.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle, delimiter="\t", lineterminator="\n").writerows(rows)


def update_indexes(project_root: Path) -> None:
    replace_or_append_table_row(project_root / "materials" / "markdown" / "_index.md", "[bioinform_code_logic/_index.md](bioinform_code_logic/_index.md)", "source-index", "`G:/Bioinform` R/Python/notebook 代码逻辑索引。", "`G:/Bioinform`", "local-only")
    replace_or_append_table_row(project_root / "knowledge" / "sources" / "_index.md", "[G_Bioinform_code_logic.md](G_Bioinform_code_logic.md)", "source-summary", "`G:/Bioinform` 外部源码层边界、角色分类和生成物说明。", "`G:/Bioinform`", "local-only")
    replace_or_append_table_row(project_root / "knowledge" / "methods" / "_index.md", "[bioinform_code_logic_method_map.md](bioinform_code_logic_method_map.md)", "method-note", "按 SCIO 三行模型和空间下游模块整理的 `G:/Bioinform` 代码逻辑图谱。", "`materials/markdown/bioinform_code_logic/logic_units.jsonl`", "local-only")
    replace_or_append_table_row(project_root / "patterns" / "_index.md", "[bioinform_code_logic_patterns.md](bioinform_code_logic_patterns.md)", "code-pattern", "去重后的 `G:/Bioinform` 单细胞/空间组学代码逻辑模式种子。", "`materials/markdown/bioinform_code_logic/logic_units.jsonl`", "local-only")
    replace_or_append_table_row(project_root / "flashcards" / "_index.md", "[bioinform_code_logic_seed_cards.tsv](bioinform_code_logic_seed_cards.tsv)", "flashcard-index", "`G:/Bioinform` 方法模块检索卡。", "`materials/markdown/bioinform_code_logic/logic_units.jsonl`", "local-only")
    replace_or_append_table_row(project_root / "references" / "_index.md", "[bioinform_code_logic_source_manifest.csv](bioinform_code_logic_source_manifest.csv)", "source-reference", "`G:/Bioinform` 源码路径、角色、模块和去重状态清单。", "`G:/Bioinform`", "local-only")


def append_log(project_root: Path, result: dict) -> None:
    path = project_root / "log.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    marker = f"## {today()} - G Bioinform code logic ingest"
    if marker in text:
        return
    lines = [
        "",
        marker,
        "",
        f"- Scanned `{result['root']}` read-only.",
        f"- Indexed {result['record_count']} code candidates and generated {len(result['logic_units'])} logic units.",
        f"- Duplicate groups: {len(result['duplicate_groups'])}.",
        "- Source code remains outside this repository; generated patterns are not locally validated runners.",
    ]
    path.write_text(text.rstrip() + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


def output_paths(project_root: Path) -> dict[str, Path]:
    markdown_root = project_root / "materials" / "markdown" / "bioinform_code_logic"
    return {
        "markdown_root": markdown_root,
        "code_manifest": markdown_root / "code_manifest.jsonl",
        "logic_units": markdown_root / "logic_units.jsonl",
        "duplicate_groups": markdown_root / "duplicate_groups.jsonl",
        "markdown_index": markdown_root / "_index.md",
        "source_manifest": project_root / "references" / "bioinform_code_logic_source_manifest.csv",
        "source_summary": project_root / "knowledge" / "sources" / "G_Bioinform_code_logic.md",
        "method_map": project_root / "knowledge" / "methods" / "bioinform_code_logic_method_map.md",
        "patterns": project_root / "patterns" / "bioinform_code_logic_patterns.md",
        "flashcards": project_root / "flashcards" / "bioinform_code_logic_seed_cards.tsv",
    }


def write_catalog(root: Path | str = DEFAULT_BIOINFORM_ROOT, project_root: Path = ROOT) -> dict:
    project_root = Path(project_root)
    root = Path(root)
    paths = output_paths(project_root)
    result = scan_code_root(root)
    write_jsonl(paths["code_manifest"], result["records"])
    write_jsonl(paths["logic_units"], result["logic_units"])
    write_jsonl(paths["duplicate_groups"], result["duplicate_groups"])
    paths["markdown_index"].parent.mkdir(parents=True, exist_ok=True)
    paths["markdown_index"].write_text(build_markdown_index(result), encoding="utf-8")
    write_source_manifest(paths["source_manifest"], result["records"])
    write_source_summary(paths["source_summary"], root, result)
    write_method_map(paths["method_map"], result)
    write_patterns(paths["patterns"], result)
    write_flashcards(paths["flashcards"], result)
    update_indexes(project_root)
    append_log(project_root, result)
    return result


def write_scan_manifests(root: Path | str = DEFAULT_BIOINFORM_ROOT, project_root: Path = ROOT) -> dict:
    project_root = Path(project_root)
    paths = output_paths(project_root)
    result = scan_code_root(root)
    write_jsonl(paths["code_manifest"], result["records"])
    write_jsonl(paths["logic_units"], result["logic_units"])
    write_jsonl(paths["duplicate_groups"], result["duplicate_groups"])
    return result


def print_summary(result: dict) -> None:
    print(
        json.dumps(
            {
                "root": result["root"],
                "record_count": result["record_count"],
                "logic_unit_count": len(result["logic_units"]),
                "duplicate_group_count": len(result["duplicate_groups"]),
                "role_counts": result["role_counts"],
                "module_counts": result["module_counts"],
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    scan_parser = subparsers.add_parser("scan", help="Scan code and optionally write JSONL manifests.")
    scan_parser.add_argument("--root", default=str(DEFAULT_BIOINFORM_ROOT))
    scan_parser.add_argument("--project-root", default=str(ROOT))
    scan_parser.add_argument("--dry-run", action="store_true")
    catalog_parser = subparsers.add_parser("catalog", help="Write manifests, wiki pages, indexes, and flashcards.")
    catalog_parser.add_argument("--root", default=str(DEFAULT_BIOINFORM_ROOT))
    catalog_parser.add_argument("--project-root", default=str(ROOT))
    args = parser.parse_args(argv)
    if args.command == "scan":
        result = scan_code_root(Path(args.root)) if args.dry_run else write_scan_manifests(Path(args.root), Path(args.project_root))
        print_summary(result)
        return 0
    result = write_catalog(Path(args.root), Path(args.project_root))
    print_summary(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
