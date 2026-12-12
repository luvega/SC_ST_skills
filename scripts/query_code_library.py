"""Read-only task/language/platform search over the SCST JSONL code index."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.scst_routing import COMPARISON_TASKS, TLS_IMAGE_TASKS, TLS_TASKS, hd_unit, resolve_request, row_platforms, term_present
from scripts.scst_run_evidence import adapter_evidence, case_evidence
from scripts.scst_candidate_form import inspect_candidate

PRIVATE_INDEX = Path("materials/markdown/code_library/code_units.jsonl")
PUBLIC_INDEX = Path("materials/markdown/code_library/public_code_units.jsonl")
TEACHING_CASES = Path("examples/scst_teaching_cases.json")
SPATIAL_CASES = Path("examples/spatial/cases.json")
STUDY_METHODS = Path("scst/references/study-methods.json")
SOURCE_GUIDES = {
    "Visium": ("10x Genomics · Visium spatial outputs", "https://www.10xgenomics.com/support/software/space-ranger/latest/analysis/outputs/spatial-outputs"),
    "Visium HD": ("10x Genomics · Space Ranger outputs", "https://www.10xgenomics.com/support/software/space-ranger/latest/analysis/outputs/output-overview"),
    "Xenium": ("10x Genomics · Xenium outputs", "https://www.10xgenomics.com/support/software/xenium-onboard-analysis/latest/analysis/outputs/xoa-output-understanding-outputs"),
    "CosMx": ("OSTA · CosMx workflow", "https://lmweber.org/OSTA/pages/img-workflow-cosmx.html"),
    "velocity": ("scVelo · RNA Velocity Basics", "https://scvelo.readthedocs.io/en/stable/VelocityBasics.html"),
    "doublet": ("Single-cell best practices · Quality control", "https://www.sc-best-practices.org/preprocessing-visualization/quality-control"),
    "composition": ("OSCA · Changes in cluster abundance", "https://bioconductor.org/books/release/OSCA/"),
    "fastq-to-count": ("Single-cell best practices · Raw data processing", "https://www.sc-best-practices.org/"),
}


def resolve_index(root: Path) -> tuple[Path, str]:
    """Prefer the complete local index; a public checkout has metadata only."""
    for relative, scope in ((PRIVATE_INDEX, "complete-local"), (PUBLIC_INDEX, "public-metadata")):
        index = Path(root).resolve() / relative
        if index.is_file():
            return index, scope
    raise FileNotFoundError(f"SCST code index unavailable: {Path(root).resolve() / PRIVATE_INDEX} (or {PUBLIC_INDEX})。"
                            "请恢复中心库的公开索引或本地完整索引。")


def study_methods(root: Path, query: str, task: str | None, language: str | None) -> list[dict]:
    """Match named papers or distinctive study terms independently of code ranking."""
    registry = root / STUDY_METHODS
    if not registry.is_file():
        return []
    text = query.casefold()
    task = task.strip().casefold() if task else None
    return [
        {**study, "path": (root / study["reference"]).as_posix(),
         "author_modules": [module for module in study.get("author_modules", [])
                            if not language or module["language"] == language],
         "adaptations": [{**code, "path": (root / code["reference"]).as_posix(), **adapter_evidence(root, code)}
                         for code in study.get("adaptations", [])
                         if (not language or language == code["language"])
                         and (not task or not code.get("tasks") or task in code["tasks"])
                         and (root / code["reference"]).is_file()]}
        for study in json.loads(registry.read_text(encoding="utf-8"))
        if (root / study["reference"]).is_file()
        and (not task or task in study["tasks"])
        and (task in TLS_TASKS or any(term_present(term.casefold(), text) for term in study["aliases"]))
    ]


def query_library(query: str, task: str | None = None, language: str | None = None,
                  platform: str | None = None, limit: int = 5, root: Path = ROOT,
                  *, verify_files: bool = False) -> list[dict]:
    """Return code candidates using the existing list interface."""
    return search_library(query, task, language, platform, limit, root,
                          verify_files=verify_files)["candidates"]


def shortlist(retrieval, limit=None):
    rows = retrieval["candidates"]
    scope = retrieval["resolved"]
    if scope.get("missing") and scope["task"] == "velocity":
        return []
    if limit is not None:
        return rows[:limit]
    if retrieval["study_methods"] and scope["task"] not in TLS_TASKS:
        studies = {s["id"] for s in retrieval["study_methods"]}
        return [r for r in rows if r.get("study_id") in studies][:3]
    if scope["task"] == "composition":
        return [r for r in rows if r["match_reason"]["sample_counts"]][:3]
    if scope["task"] in COMPARISON_TASKS | {"qc", "annotation"} and scope.get("operation") != "doublet":
        examples = [r for r in rows if r.get("case_id")]
        if examples:
            return examples[:3]
    return rows[:3]


def fixed_handoff(row: dict) -> dict[str, str]:
    """Describe outputs of the recorded scripts, never results from the user's data."""
    case = row["case_id"]
    language = row["language"]
    family = case.removesuffix(f"-{language}")
    helper = "common.R" if language == "r" else "common.py"
    if family == "scst-core-pbmc":
        obj = "pbmc3k.rds" if language == "r" else "pbmc3k.h5ad"
        flags = "、doublet_flags.csv" if language == "r" else ""
        return dict(
            input=f"保留同目录 {helper}。--input 下 filtered_gene_bc_matrices/hg19/ 的 matrix.mtx、genes.tsv、barcodes.tsv"
                  "（PBMC3k 原始计数，32738 个基因 × 2700 个细胞）。",
            output=f"过滤前 qc_all_cells.csv、qc.png{flags}，过滤后 metadata.csv、umap.csv、markers.csv 及 {obj}。",
            next="按条码检查 passes_QC 和双细胞标记。示例未按双细胞标记过滤。按样本重审阈值，再用 marker 复核分群和注释。")
    if family in {"scst-core-pseudobulk", "scst-ch10-pseudobulk"}:
        obj = "pseudobulk_dds.rds" if language == "r" else "pseudobulk.h5ad"
        extra = "，另有 size_factors.csv、normalized_counts.csv、gene_diagnostics.csv" if family == "scst-ch10-pseudobulk" else ""
        return dict(
            input=f"保留同目录 {helper}。counts.mtx 为基因 × 细胞原始整数计数，按行列顺序配 genes.csv（gene_id）"
                  "和 cell_metadata.csv（首列细胞 ID，另有 replicate、label、cell_type）。固定例为 8 位配对供体的 CD14+ Monocytes。",
            output=f"逐基因求和的 pseudobulk_counts.mtx、design.csv、model_matrix.csv、differential_expression.csv 和 {obj}{extra}。",
            next="逐群核对供体与条件的配对、n_cells 和原始计数之和。确认 ~ replicate + label 的设计矩阵满秩后，再解读 stim 相对 ctrl 的 log2FoldChange 和 padj。")
    if family in {"scst-core-visium", "scst-ch17-visium"}:
        obj = "visium.rds" if language == "r" else "visium.h5ad"
        return dict(
            input=f"保留同目录 {helper}。Visium_HumanBreast_Janesick/outs 下的 filtered_feature_bc_matrix.h5，"
                  "以及 spatial/ 的 tissue_positions.csv、tissue_lowres_image.png 和 scalefactors_json.json。",
            output=f"按 spot 记录的 metadata.csv、coordinates.csv、spatial_qc.png 和 {obj}。",
            next="按 barcode 对齐计数与坐标。核对左上原点、列为 x、行为 y 和图像缩放，再叠图检查组织内 spot。")
    if family == "scst-spatial-xenium-qc":
        return dict(
            input="--cells 指向单张 XOA cells.csv.gz 或 cells.csv。必需列为唯一非空 cell_id、transcript_counts、"
                  "control_probe_counts、control_codeword_counts、total_counts、x_centroid、y_centroid、cell_area。"
                  "nucleus_count 可选，缺列时 n_zero_nucleus_cells 为 null。",
            output="--output 指定整表 QC 汇总 JSON，含 n_cells、n_zero_transcript_cells、n_total_count_mismatches。"
                   "negative_controls_fraction_of_exported_total 用全表两类负对照计数之和除以全表 total_counts 之和，分母为 0 时为 null。",
            next="逐片核对 XOA 版本与计数类别。汇总不含异常细胞清单，须回原始细胞表逐行查差额，再按质心回原图检查分割。")
    inputs = "、".join(row.get("input_object", []))
    followup = "".join(row.get("adaptation_points", []))
    if family == "scst-ch06-normalization":
        obj = "pbmc3k_normalization.rds" if language == "r" else "pbmc3k_normalization.h5ad"
        return dict(input=f"--input 指向 hg19 目录，包含 {inputs}。",
                    output=f"cell_metrics.csv、hvg.csv、metadata.csv 和 {obj}。",
                    next=f"{followup}核对高变基因列表后再选取 PCA 特征。")
    if family == "scst-spatial-visium-hd-whole-stitch":
        return dict(
            input="配准图像的重叠核掩膜及 tiles.json，同次 Space Ranger 的 2 µm 位置表和缩放参数。",
            output="nuclei.npy、assignments.parquet、components.tsv、matches.tsv 和 summary.json。",
            next="检查接缝与跨块去重。将 assignments.parquet 和同次 outs 交给 visium_hd_audit.py，核对 bin 归属和逐基因计数守恒。")
    spatial = {
        "scst-spatial-cosmx-qc": (
            "cells_qc.csv 记录逐细胞计数和负探针比例，fov_qc.csv 汇总每个视野的匹配和缺失。",
            "逐视野追查单表细胞和缺失质心，再用 fov 与 cell_ID 联合键把 QC 标记并回表达矩阵。"),
        "scst-spatial-visium-hd-segmentation": (
            "--output 指定已有边界的 ID 核查 JSON，含 matrix_cells、matched_matrix_cells 和 segmentation_features_outside_filtered_matrix。",
            "核对过滤矩阵中的每个细胞都有边界，再用同源图像叠加多边形，单独复核分割质量。"),
        "scst-spatial-visium-hd-nuclei": (
            "--output 写入图块像素坐标下的 .npy 整数核掩膜，背景为 0。终端报告 nuclear_instances。",
            "核对原图叠加和像素尺度，再把掩膜与对应 hires 裁框传给 visium_hd_bin_to_cell.py 做 bin 归属。"),
        "scst-spatial-visium-hd-bin-to-cell": (
            "bins.tsv、cell_overlap.tsv、predicted_nucleus.npz、predicted_cell.npz、space_ranger_crop.npz 和 summary.json。",
            "核对 bin 归属和计数总和，再把 predicted_cell.npz 与 features.tsv、predicted_cells.tsv 对齐做细胞 QC。"),
        "scst-spatial-visium-hd-tile-sensitivity": (
            "radius_summary.tsv、edge_transitions.tsv、分图块和半径的稀疏矩阵及 summary.json。",
            "在相同组织内 bin 上比较各半径的边缘归属变化，记录拟用于后续聚合的半径和缓冲区。"),
        "scst-spatial-tls-he-detect": ("单窗 summary.json、参考裁图和检出的候选裁图。", followup),
        "scst-spatial-tls-he-classify": ("--out 指定预测 JSON。predictions 按裁图记录 stage 和 step2_used。", followup),
        "scst-spatial-tls-he-whole": ("merge 写出 detections.json 和裁图。report 写出 structures.csv、slide.csv 和 audit.json。", followup),
    }
    output, followup = spatial.get(family, ("具体输出未核实。", followup))
    return dict(input=inputs or "核查脚本读入参数。", output=output,
                next=followup or "按验证记录核对数据范围与参数。")


def fragment_handoff(row: dict, operation: str | None) -> dict[str, str]:
    """Only suggest a reusable step when it was located in this file."""
    call = row["match_reason"].get("operation_call")
    if call and operation == "composition":
        return dict(input="逐细胞的样本 ID 和分群标签，以及样本、供体、条件对照表。",
                    output=f"可借用 {call} 构建分组计数表。目标群比例和配对差值需另算。",
                    next="核对行列含义。逐样本用目标群计数除以约定的合格细胞总数，缺访或分母为零时留缺失。只有同一供体两侧都合格才配对。")
    if call and operation == "doublet":
        return dict(input="原始计数、对齐的细胞条码与建库批次。先核对检测函数要求的矩阵方向。",
                    output=f"定位到 {call}，需核实逐细胞分数或分类的返回字段。未确认过滤后对象。",
                    next="按建库批次检查分数分布，明确标记与剔除规则，保留各批次剔除前后的细胞数。")
    if call and operation == "pseudobulk":
        return dict(input="原始整数计数及按细胞 ID 对齐的样本、供体、条件和细胞类型。",
                    output=f"定位到 {call}。需核实是否按样本和细胞类型逐基因求和，差异分析结果未核实。",
                    next="核对每组细胞数与计数总和，检查样本键、供体配对和设计矩阵后再建模。")
    hints = row.get("input_object") or []
    return dict(input="索引提示 " + "、".join(hints) if 0 < len(hints) <= 3 else "需从来源上下文确认输入对象和字段。",
                output="该候选的返回对象和写出文件未核实。",
                next="在原文定位前置对象、赋值和保存语句。确认结果的行列单位和 ID 后再接入下一步。")


def search_library(query: str, task: str | None = None, language: str | None = None,
                   platform: str | None = None, limit: int = 5, root: Path = ROOT,
                   *, verify_files: bool = False) -> dict:
    """Return candidates and separate sources users can consult without a script."""
    root = Path(root).resolve()
    index, index_scope = resolve_index(root)
    if limit < 1: raise ValueError("limit must be a positive integer")
    if not task and re.search(r"TLS\s*(?:证书|certificate)|(?:翻译成|翻成|润色成|译成|只要译文|改写成邮件)", query, re.I):
        return {"index_scope": index_scope, "candidates": [], "study_methods": [], "source_hints": [],
                "excluded_candidates": [], "resolved": {"task": None, "platforms": (), "observation_unit": None},
                "gap_reason": "out-of-scope", "gap": "当前请求涉及文字处理或证书。若需研究代码，请单独说明分析任务。"}
    ids = set(re.findall(r"(?<![a-z0-9_-])(?:code-[0-9a-f]{14}|scst-(?:core|ch\d{2}|spatial)-[a-z0-9_-]+)", query.casefold()))
    if re.fullmatch(r"code-[\w-]+", query.strip(), re.I):
        ids = {query.strip().casefold()}
    exact_id = next(iter(ids)) if len(ids) == 1 else None
    route = resolve_request(query.casefold().replace(exact_id, " ") if exact_id else query, task, platform)
    required = bool(language) or route.language_required
    excluded_languages = () if language else route.excluded_languages
    language = language.strip().casefold() if language else route.language
    language = {"py": "python", "bash": "shell"}.get(language, language)
    operation = "doublet" if route.doublet else route.task
    ambiguous = route.endpoint_unknown and not exact_id
    tokens = [t for t in re.findall(r"h&e|[A-Za-z0-9_.-]+|[\u4e00-\u9fff]+", query.lower())
              if len(t) > 1 and t not in {"scst", "python", "py"}]
    inferred = sorted(set(route.terms) | ({route.task} if route.task else set()))
    scores = []
    sources = []
    origins: dict[str,list[dict]] = {}
    rows = [json.loads(line) for line in index.read_text(encoding="utf-8").splitlines() if line.strip()]
    for registry in (TEACHING_CASES, SPATIAL_CASES):
        if (root / registry).is_file():
            rows.extend(json.loads((root / registry).read_text(encoding="utf-8")))
    for row in rows:
        cid = row.get("canonical_unit_id") or row["unit_id"]
        origins.setdefault(cid, []).extend(row.get("source_origins",[]))
    no_counts = route.comparison and "raw-counts" in route.missing
    for row in (() if ambiguous or (no_counts and not exact_id) else rows):
        row = dict(row)
        if exact_id and row["unit_id"].casefold() != exact_id:
            continue
        if row.get("kind", "code") != "code" or row.get("status") == "mentioned-not-code": continue
        if not exact_id and row.get("canonical_unit_id") and row["canonical_unit_id"] != row["unit_id"]: continue
        if language and row.get("language", "").lower() != language: continue
        if row.get("language", "").lower() in excluded_languages:
            continue
        tasks = {value.casefold() for value in row.get("tasks", [row.get("purpose", "")])}
        if route.task and route.task not in tasks:
            continue
        if route.platforms or route.excluded_platforms:
            supported = row_platforms(row)
            if not platform and set(supported).intersection(route.excluded_platforms):
                continue
            if route.platforms and not set(supported).intersection(route.platforms):
                continue
        if route.single_cell and route.task in {"qc", "annotation"} and row.get("platform"):
            continue
        if route.task == "qc" and "pseudobulk" in tasks and row.get("case_id"):
            continue
        if route.single_cell and route.task == "qc" and not exact_id and not re.search(
            r"atac|adt|cite[- ]?seq|mudata|multiome|lineage|谱系|多模态|表面蛋白", query, re.I
        ) and re.search(r"chromatin[_ -]accessibility|surface[_ -]protein|lineage[_ -]tracing|\b(?:atac|mdata\w*)\b",
                        f"{row.get('source_path')} {row.get('code_preview')}", re.I):
            continue
        if route.observation_unit:
            unit = hd_unit(row.get("source_title", "").casefold())
            if unit and unit != route.observation_unit:
                continue
        haystack = json.dumps({key:row.get(key) for key in ("unit_id","canonical_unit_id","source_title","source_family","source_version","context","code_preview","tasks","framework","dependencies","input_object","platform")},ensure_ascii=False).lower()
        token_hits = [t for t in tokens if t in haystack]
        task_hits = [t for t in inferred if t in tasks]
        if query.strip() and not exact_id and not token_hits and not task_hits and not route.platforms: continue
        score = len(token_hits)*2 + len(task_hits)*4
        preview = row.get("code_preview", "")
        sample_counts = route.task == "composition" and bool(
            re.search(r"\b(?:table|crosstab|groupby)\s*\([^)]*sample", preview, re.I))
        if row.get("source_role", "").endswith("unreviewed"):
            score -= 4 if row["source_role"].startswith("ai-") else 2
        if route.task == "qc" and re.search(r"\b(?:calculate_qc_metrics|PercentageFeatureSet|perCellQCMetrics)\s*\(", preview):
            score += 5
        code_evidence = {t:row.get("task_evidence",{}).get(t,[]) for t in task_hits if row.get("task_evidence",{}).get(t)}
        score += min(12, sum(len(v)*2 for v in code_evidence.values()))
        for t in tokens:
            if t in [v.lower() for v in row.get("dependencies", [])]: score += 3
            if t == row.get("framework", "").lower(): score += 3
        code_path = row.get("local_code_path")
        if not code_path or not (root / code_path).is_file():
            if index_scope == "public-metadata":
                for origin in origins.get(row["unit_id"], []):
                    if origin.get("source_url"):
                        sources.append((score, origin))
            continue
        if row.get("case_id", "").startswith("scst-core-"):
            row.setdefault("historical_validation_record", "examples/core/validation_record.json")
        if row.get("case_id") and (row.get("validation_status") == "smoke-tested-fixed-input"
                                   or row.get("historical_validation_record")):
            row.update(case_evidence(root, row, verify_files=verify_files))
            row["status"] = row["validation_status"]
        verified_case_bonus = 8 if row.get("evidence_status") in {"files-verified", "manifests-matched"} else 0
        historical_reference_bonus = 6 if row.get("evidence_status") == "historical-only" else 0
        score += verified_case_bonus + historical_reference_bonus
        candidate = dict(row)
        candidate["index_root"] = root.as_posix()
        candidate["index_scope"] = index_scope
        candidate["local_code_path"] = (root / code_path).as_posix()
        candidate["relative_code_path"] = code_path
        source_path = row.get("source_path")
        candidate["source_path"] = (root / source_path).as_posix() if source_path else ""
        candidate["relative_source_path"] = source_path
        candidate["source_available"] = bool(source_path and (root / source_path).exists())
        candidate["code_available"] = True
        candidate["candidate_scope"] = "fixed-input-reference" if row.get("case_id") else "source-reference"
        candidate["source_origins"] = origins.get(row["unit_id"],row.get("source_origins",[]))
        candidate["source_versions"] = sorted({o.get("source_version") for o in candidate["source_origins"] if o.get("source_version")})
        candidate["requires_source_version_review"] = not row.get("case_id") and len(candidate["source_versions"]) > 1
        candidate["match_reason"] = {"tokens": token_hits, "inferred_tasks": task_hits,
                                     "sample_counts": sample_counts,
                                     "executable_task_evidence": code_evidence,
                                     "fixed_input_case_bonus": verified_case_bonus,
                                     "historical_reference_bonus": historical_reference_bonus,
                                     "filters": {"task": route.task, "language": language,
                                                 "platform": route.platform, "platforms": route.platforms},
                                     "score": score}
        candidate["validation_status"] = row.get("validation_status",row.get("status","not-validated"))
        scores.append((score,row["unit_id"],candidate))
    candidates, excluded = [], []
    read_h5ad = route.task == "load-data" and bool(re.search(r"(?<![a-z0-9])h5ad(?![a-z0-9])|readh5ad\b", query, re.I))
    def rank(entry):
        score, uid, row = entry
        sample_level = route.comparison and "pseudobulk" in row.get("tasks", [])
        reference = route.comparison and bool(row.get("case_id")) and sample_level
        return not reference, not row["match_reason"]["sample_counts"], -score, not sample_level, uid

    fraction = operation == "composition" and not exact_id and re.search(r"比例|占比|proportion|cell fraction", query, re.I)
    originals = {c["relative_source_path"] for _, _, c in scores}
    seen_calls = {}
    for _, _, candidate in sorted(scores, key=rank):
        source = candidate["relative_source_path"] or ""
        if not exact_id and "/.ipynb_checkpoints/" in source and source.replace(
            "/.ipynb_checkpoints/", "/").replace("-checkpoint.ipynb", ".ipynb") in originals:
            continue
        if fraction and not route.spatial and candidate.get("platform"):
            continue
        form, check, reason = inspect_candidate(candidate, read_h5ad=read_h5ad,
                                                operation="fraction" if fraction else operation,
                                                exclude_doublet=route.exclude_doublet)
        fields = {"candidate_form": form, "code_check": check, "code_check_reason": reason}
        if check in {"unreadable", "non-code", "extraction-damaged", "syntax-error", "input-mismatch"}:
            if len(excluded) < limit:
                excluded.append({key: candidate[key] for key in ("unit_id", "source_path", "local_code_path")} | fields)
            continue
        match = candidate["match_reason"]
        if fraction:
            match["sample_counts"] = True
        line = match.get("operation_code", "")
        if (fraction or route.doublet) and source and not candidate.get("case_id") and line.endswith(")"):
            family = candidate.get("source_family")
            version = candidate.get("source_version", "")
            group = Path(source).parent
            if family == "course-workbuddy" and candidate.get("source_role", "").endswith("unreviewed"):
                group = family
            key = family, group, None if version.startswith("current source SHA-256") else version, candidate["language"], line
            if key in seen_calls:
                seen_calls[key].setdefault("same_call_ids", []).append(candidate["unit_id"])
                continue
            seen_calls[key] = match
        case_id = candidate.get("case_id")
        matched_case = case_id == candidate["unit_id"] and candidate.get("evidence_status") in {
            "files-verified", "manifests-matched", "historical-only"}
        if case_id and not matched_case:
            fit = "需重新核对。当前副本与固定案例的实测记录无法匹配。"
        elif route.doublet:
            fit = "仅供参考。定位到双细胞检测调用，另查输入、建库批次、过滤规则和保留记录。"
            if candidate.get("source_role", "").endswith("unreviewed"):
                fit += "来源未审校。10x 原矩阵需转为细胞×基因，补条码、基因符号及 QC 标志列，先清理占位符。"
        elif operation == "fastq-to-count":
            fit = "仅供参考。按建库方案选择工具，补齐参考索引、变量及前序文件。"
        elif route.task == "qc" and candidate.get("source_role", "").endswith("unreviewed"):
            fit = "仅供参考。先核对细胞与基因的矩阵方向、线粒体等基因标志列、前置变量与依赖。"
        elif case_id == "scst-core-pbmc-python":
            fit = "需适配。固定 PBMC 案例可按 ID 合并外部 doublet_flags.csv，仅此步骤不能检测双细胞。"
        elif candidate["match_reason"]["sample_counts"]:
            fit = "仅供参考。只借用按样本制表步骤。核实分群和样本字段，用合格样本名册区分零和缺访，另算有效分母。有配对时再算患者配对差值。"
        elif route.task == "composition":
            fit = "仅供参考。核实分组与分母，按项目的样本和细胞标签重建频数表，另查供体配对。"
        elif case_id in {"scst-core-pseudobulk-python", "scst-ch10-pseudobulk-python"}:
            fit = "需适配。aggregate_counts 一次只传单一细胞群。混合传入会重复 sample_id，并把各群 n_cells 写成样本总数。分群调用后核对供体、条件、类型联合键及逐基因计数。"
        elif operation == "pseudobulk" and not candidate.get("case_id"):
            fit = "仅供参考。按目标群汇总原始计数。配对时每个样本键只能对应一个供体和一个条件，否则会合并两次测量。核对供体项和批次可估性。"
        elif route.comparison and "pseudobulk" not in candidate.get("tasks", []):
            fit = "仅供参考。尚未核实独立样本层级的比较。细胞群 marker 或逐细胞检验不能替代供体层级推断。"
        elif candidate.get("case_id"):
            fit = "需适配。核对固定案例的输入限制、辅助文件和参数。"
        elif form != "standalone-script":
            fit = "仅供参考。先找回前置对象和上下文。"
        else:
            fit = "需适配。核对实际操作、入口和项目字段。"
        if line:
            fit += f" 从候选文件第 {match['operation_line']} 行核对 `{match['operation_call']}`。"
        if record := candidate.get("historical_validation_record"):
            path = (root / record).resolve()
            candidate["validation_record_path"] = path.as_posix() if path.is_relative_to(root) and path.is_file() else None
        if matched_case:
            handoff = fixed_handoff(candidate)
        elif not case_id:
            handoff = fragment_handoff(candidate, operation)
        else:
            handoff = dict(input="当前副本所需文件和字段待核对。", output="当前副本的输出未核实。",
                           next="对照验证记录核查入口脚本及辅助文件，再确认读入参数和写出位置。")
        candidates.append(candidate | fields | {"applicability": fit, "handoff": handoff})
        if len(candidates) == limit:
            break
    # Separate code versions need not hash identically. Expose competing book
    # versions in the returned shortlist without collapsing code differences.
    series_versions: dict[str,set[str]] = {}
    for candidate in candidates:
        family = candidate.get("source_family", "")
        version = candidate.get("source_version", "")
        series = "osta" if "osta" in family.lower() or version.startswith("OSTA ") else ("osca" if "osca" in family.lower() or version.startswith("OSCA") else family)
        candidate["source_series"] = series
        series_versions.setdefault(series,set()).add(version)
    for candidate in candidates:
        versions = sorted(series_versions[candidate["source_series"]])
        if candidate["source_series"] in {"osta","osca"} and len(versions)>1:
            candidate["competing_source_versions"] = versions
            candidate["requires_source_version_review"] = True
    study_task = route.task if route.task in TLS_TASKS else task
    studies = study_methods(root, query, study_task, language)
    for study in studies:
        for key in ("author_modules", "adaptations"):
            study[key] = [a for a in study[key] if a["language"] not in excluded_languages]
        if route.task in TLS_IMAGE_TASKS:
            study["author_modules"] = [m for m in study["author_modules"]
                                       if route.platforms == ("H&E",) and m["language"] in {"python", "shell"}]
        elif route.task == "tls-table":
            study["author_modules"] = [m for m in study["author_modules"] if "Fig5.R" in m["url"]]
        for case in candidates:
            if case.get("study_id") == study["id"]:
                record = case["historical_validation_record"]
                study["adaptations"].append({
                    "title": case["source_title"], "language": case["language"],
                    "reference": case["relative_code_path"], "path": case["local_code_path"],
                    **{k: case[k] for k in ("validation_status", "historical_validation_status", "evidence_status",
                                           "evidence_reason", "validation_scope", "validation_limitations") if k in case},
                    "validation_record": record,
                    "validation_record_path": (root / record).as_posix() if (root / record).is_file() else None,
                })
    result = {"candidates": candidates, "index_scope": index_scope,
              "excluded_candidates": excluded,
              "resolved": {"task": route.task, "platforms": route.platforms, "language": language,
                           "language_required": required,
                           "missing": route.missing, "operation": operation, "exclude_doublet": route.exclude_doublet,
                           "observation_unit": route.observation_unit}, "source_hints": [],
              "study_methods": studies}
    if index_scope == "public-metadata":
        result["scope_note"] = "Public checkout: source metadata, selected SCST scripts and historical run records. Complete source code and local run artifacts stay with the maintainer."
    if not candidates or route.doublet or (route.velocity and route.missing) or route.task == "composition":
        result["gap"] = ("Matching files need review before use." if excluded else
                         "No code matches the task, language and platform in this checkout.")
        result["gap_reason"] = ("code-needs-review" if excluded else "source-only"
                                if sources or result["study_methods"] else "no-matching-code")
        hints = {}
        guide_keys = (*route.platforms, "velocity" if route.velocity else operation)
        for key in guide_keys:
            if key in SOURCE_GUIDES:
                title, url = SOURCE_GUIDES[key]
                hints[url] = {"title": title, "url": url, "kind": "documentation"}
        if result["study_methods"]:
            result["gap"] = "No matching indexed script. See study-specific methods and code below."
        if ambiguous:
            result.update(gap_reason="endpoint-unknown", gap="请确认比较样本检出率、细胞比例还是细胞内基因表达。")
        if candidates:
            result.update(gap_reason="partial-match", gap="所列代码仅供参考，尚未确认能在项目输入上完成整个任务。")
        if no_counts:
            result.update(gap_reason="missing-input", gap="缺少原始计数，暂不推荐用于计数模型的差异分析脚本。")
        if route.velocity and route.missing:
            result.update(gap_reason="missing-input", gap=f"缺少 {'、'.join(route.missing)}，暂不能估计 RNA velocity。")
        for _, origin in sorted(sources, key=lambda entry: entry[0], reverse=True):
            url = origin["source_url"]
            hints.setdefault(url, {"title": origin.get("source_title") or url, "url": url,
                                   "kind": "source-only", "source_version": origin.get("source_version", "")})
        result["source_hints"] = list(hints.values())[:limit]
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default="")
    parser.add_argument("--task")
    parser.add_argument("--language")
    parser.add_argument("--platform")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--verify-files", action="store_true", help="hash inputs and outputs for recorded fixed cases")
    parser.add_argument("--json",action="store_true")
    parser.add_argument("--root",type=Path,default=ROOT)
    args = parser.parse_args(argv)
    try: payload = search_library(args.query, args.task, args.language, args.platform,
                                  5 if args.limit is None else args.limit, args.root,
                                  verify_files=args.verify_files)
    except (OSError,ValueError) as e: parser.exit(2,f"{e}\n")
    candidates = payload["candidates"]
    payload.update(query=args.query, filters={"task":args.task,"language":args.language,"platform":args.platform},
                   count=len(candidates), status="retrieval-only; analysis-not-executed")
    if args.json: print(json.dumps(payload,ensure_ascii=False,indent=2))
    else:
        print(f"Library: {payload['index_scope']}")
        if payload.get("gap"): print(payload["gap"])
        for hint in payload["source_hints"]:
            print(f"  {hint['title']}: {hint['url']}")
        for study in payload["study_methods"]:
            print(f"{study['title']} | {study['validation_status']}\n  {study['path']}\n  {study['source_url']}")
            if study.get("code_url"):
                print(f"  {study['code_url']}")
            for module in study["author_modules"]:
                print(f"  {module['title']} | {module['validation_status']} | {module['url']}")
            for code in study["adaptations"]:
                print(f"  {code['title']} | {code['validation_status']} | {code['path']}")
                print(f"  {code['evidence_status']} | {code['evidence_reason']}")
        shown = shortlist(payload, args.limit)
        if len(candidates) > len(shown):
            print(f"共 {len(candidates)} 条候选，按输入和用途展示 {len(shown)} 条。用 --json 查看全部条目和来源。")
        for c in shown:
            evidence = f" | {c['evidence_reason']}" if c.get("evidence_reason") else ""
            print(f"{c['unit_id']} | {c['language']} | {c['source_title']} / {c.get('source_version')}\n  {c['local_code_path']}")
            print(f"  {c['validation_status']} | {c.get('evidence_status', '无运行文件核验')}{evidence}")
            print(f"  {c['candidate_form']} | {c['applicability']} | {c['code_check_reason']}")
            if c.get("dependencies"):
                print("  依赖  " + "、".join(c["dependencies"]))
            for key, label in (("input", "输入"), ("output", "预期输出"), ("next", "下一步")):
                print(f"  {label}  {c['handoff'][key]}")
            for origin in c["source_origins"]:
                if origin.get("source_url"):
                    print(f"  {origin.get('source_title', 'Source')}: {origin['source_url']}")
            if c.get("validation_method_reviews"):
                for method, review in c["validation_method_reviews"].items():
                    print(f"  {method}: {review}")
        if not candidates and payload["excluded_candidates"]:
            print(payload["excluded_candidates"][0]["code_check_reason"])
    return 0


if __name__ == "__main__": raise SystemExit(main())
