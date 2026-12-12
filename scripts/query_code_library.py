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
        if fraction:
            candidate["match_reason"]["sample_counts"] = True
        if route.doublet:
            fit = "仅供参考。定位到双细胞检测调用，另查输入、建库批次、过滤规则和保留记录。"
            if candidate.get("source_role", "").endswith("unreviewed"):
                fit += "来源未审校。核对矩阵方向、质控标记和占位符，不能直接运行。"
        elif operation == "fastq-to-count":
            fit = "仅供参考。按建库方案选择工具，补齐参考索引、变量及前序文件。"
        elif route.task == "qc" and candidate.get("source_role", "").endswith("unreviewed"):
            fit = "仅供参考。先核对细胞与基因的矩阵方向、线粒体等基因标志列、前置变量与依赖。"
        elif candidate["unit_id"] == "scst-core-pbmc-python":
            fit = "需适配。固定 PBMC 案例可按 ID 合并外部 doublet_flags.csv，仅此步骤不能检测双细胞。"
        elif candidate["match_reason"]["sample_counts"]:
            fit = "仅供参考。这里按样本制表。将原对象的分群、样本字段换成项目列，另算有效分母和患者配对差值。"
        elif route.task == "composition":
            fit = "仅供参考。核实分组与分母，按项目的样本和细胞标签重建频数表，另查供体配对。"
        elif operation == "pseudobulk" and not candidate.get("case_id"):
            fit = "仅供参考。定位到可能的汇总操作。核对原始计数、目标群和样本键，逐项检查供体配对与批次设计。"
        elif route.comparison and "pseudobulk" not in candidate.get("tasks", []):
            fit = "仅供参考。尚未核实独立样本层级的比较。细胞群 marker 或逐细胞检验不能替代供体层级推断。"
        elif candidate.get("case_id"):
            fit = "需适配。核对固定案例的输入限制、辅助文件和参数。"
        elif form != "standalone-script":
            fit = "仅供参考。先找回前置对象和上下文。"
        else:
            fit = "需适配。核对实际操作、入口和项目字段。"
        if record := candidate.get("historical_validation_record"):
            path = (root / record).resolve()
            candidate["validation_record_path"] = path.as_posix() if path.is_relative_to(root) and path.is_file() else None
        candidates.append(candidate | fields | {"applicability": fit})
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
