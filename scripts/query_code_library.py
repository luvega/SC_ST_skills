"""Read-only task/language/platform search over the SCST JSONL code index."""
from __future__ import annotations

import argparse
import json
import re
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_INDEX = Path("materials/markdown/code_library/code_units.jsonl")
PUBLIC_INDEX = Path("materials/markdown/code_library/public_code_units.jsonl")
ALIASES = {
    "质控": ["qc"], "读取": ["load-data"], "归一化": ["normalization"],
    "标准化": ["normalization"], "聚类": ["clustering"], "注释": ["annotation"],
    "整合": ["integration"], "批次": ["integration"], "差异": ["differential"],
    "配对": ["pseudobulk"], "供体": ["pseudobulk"], "伪批量": ["pseudobulk"],
    "组成": ["composition"], "通路": ["gene-programs"], "基因程序": ["gene-programs"],
    "调控": ["grn"], "扰动": ["perturbation"], "轨迹": ["trajectory"],
    "通讯": ["communication"], "空间": ["spatial"], "邻域": ["niche"],
    "分割": ["segmentation"], "空间变异": ["spatial-variable-genes"],
    "多模态": ["multimodal"], "对象转换": ["interoperability"],
    "pseudobulk": ["pseudobulk"], "qc": ["qc"], "normalization": ["normalization"],
    "annotation": ["annotation"], "integration": ["integration"],
    "rctd": ["deconvolution"], "cell2location": ["deconvolution"],
    "niche": ["niche"], "velocity": ["velocity"], "trajectory": ["trajectory"],
}


def resolve_index(root: Path) -> tuple[Path, str]:
    """Prefer the complete local index; a public checkout has metadata only."""
    for relative, scope in ((PRIVATE_INDEX, "complete-local"), (PUBLIC_INDEX, "public-metadata")):
        index = Path(root).resolve() / relative
        if index.is_file():
            return index, scope
    raise FileNotFoundError(f"SCST code index unavailable: {Path(root).resolve() / PRIVATE_INDEX} (or {PUBLIC_INDEX})")


def query_library(query: str, task: str | None = None, language: str | None = None,
                  platform: str | None = None, limit: int = 5, root: Path = ROOT) -> list[dict]:
    """Return canonical code candidates only; never promote mentions or outputs.

    Natural-language matching is transparent token/alias ranking, not a claim of
    semantic validation. Explicit filters are strict and are not relaxed.
    """
    root = Path(root).resolve()
    index, index_scope = resolve_index(root)
    if limit < 1: raise ValueError("limit must be a positive integer")
    language = {"py":"python", "R":"r", "bash":"shell"}.get(language, language)
    if language: language = language.lower()
    tokens = re.findall(r"[A-Za-z0-9_.-]+|[\u4e00-\u9fff]+", query.lower())
    inferred = sorted({tag for term,tags in ALIASES.items() if term in query.lower() for tag in tags})
    scores = []
    origins: dict[str,list[dict]] = {}
    rows = [json.loads(line) for line in index.read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        cid = row.get("canonical_unit_id") or row["unit_id"]
        origins.setdefault(cid, []).extend(row.get("source_origins",[]))
    for row in rows:
        row = dict(row)
        if row.get("kind", "code") != "code" or row.get("status") == "mentioned-not-code": continue
        if row.get("canonical_unit_id") and row["canonical_unit_id"] != row["unit_id"]: continue
        if language and row.get("language", "").lower() != language: continue
        if task and task.lower() not in [v.lower() for v in row.get("tasks", [row.get("purpose", "")])]: continue
        if platform and platform.lower() not in [v.lower() for v in row.get("platform", [])]: continue
        if row.get("case_id") and row.get("validation_status") == "smoke-tested-fixed-input":
            script = root / row["local_code_path"]
            inputs = root / row.get("tested_input_manifest", "")
            recorded = root / row.get("validation_manifest", "")
            helper = root / row.get("tested_helper_path", "")
            try: manifest = json.loads(recorded.read_text(encoding="utf-8"))
            except (OSError, ValueError): manifest = {}
            if (not script.is_file() or not inputs.is_file() or not recorded.is_file()
                or manifest.get("status") != "passed" or manifest.get("case_id") != row["case_id"]
                or not helper.is_file() or hashlib.sha256(helper.read_bytes()).hexdigest() != manifest.get("helper_sha256")
                or manifest.get("helper_sha256") != row.get("tested_helper_sha256")
                or manifest.get("script_sha256") != row.get("source_version")
                or manifest.get("source_manifest_sha256") != row.get("tested_input_manifest_sha256")
                or hashlib.sha256(script.read_bytes()).hexdigest() != row.get("source_version")
                or hashlib.sha256(inputs.read_bytes()).hexdigest() != row.get("tested_input_manifest_sha256")):
                row["validation_status"] = "validation-evidence-stale"
                row["status"] = "validation-evidence-stale"
        haystack = json.dumps({key:row.get(key) for key in ("unit_id","canonical_unit_id","source_title","source_family","source_version","context","code_preview","tasks","framework","dependencies","input_object","platform")},ensure_ascii=False).lower()
        token_hits = [t for t in tokens if t in haystack]
        task_hits = [t for t in inferred if t in row.get("tasks", [])]
        if query.strip() and not token_hits and not task_hits: continue
        score = len(token_hits)*2 + len(task_hits)*4
        evidence_tasks = sorted(set(task_hits + ([task] if task else [])))
        code_evidence = {t:row.get("task_evidence",{}).get(t,[]) for t in evidence_tasks if row.get("task_evidence",{}).get(t)}
        score += min(12, sum(len(v)*2 for v in code_evidence.values()))
        verified_case_bonus = 0
        if row.get("case_id") and row.get("validation_status") == "smoke-tested-fixed-input":
            verified_case_bonus = 8
            score += verified_case_bonus
        for t in tokens:
            if t in [v.lower() for v in row.get("dependencies", [])]: score += 3
            if t == row.get("framework", "").lower(): score += 3
        # Return every requested contract field. Paths are absolute and can be
        # opened from another project; relative provenance is also retained.
        candidate = dict(row)
        candidate["index_root"] = root.as_posix()
        candidate["index_scope"] = index_scope
        candidate["local_code_path"] = (root / row["local_code_path"]).as_posix()
        candidate["relative_code_path"] = row["local_code_path"]
        candidate["source_path"] = (root / row["source_path"]).as_posix()
        candidate["relative_source_path"] = row["source_path"]
        candidate["source_available"] = Path(candidate["source_path"]).exists()
        candidate["code_available"] = Path(candidate["local_code_path"]).is_file()
        if not candidate["code_available"]: continue
        candidate["source_origins"] = origins.get(row["unit_id"],row.get("source_origins",[]))
        candidate["source_versions"] = sorted({o.get("source_version") for o in candidate["source_origins"] if o.get("source_version")})
        candidate["requires_source_version_review"] = len(candidate["source_versions"]) > 1
        candidate["match_reason"] = {"tokens":token_hits,"inferred_tasks":task_hits,"executable_task_evidence":code_evidence,"fixed_input_case_bonus":verified_case_bonus,"filters":{"task":task,"language":language,"platform":platform},"score":score}
        candidate["validation_status"] = row.get("validation_status",row.get("status","not-validated"))
        scores.append((score,row["unit_id"],candidate))
    candidates = [c for _,_,c in sorted(scores,key=lambda x:(-x[0],x[1]))[:limit]]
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
    return candidates


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default="")
    parser.add_argument("--task")
    parser.add_argument("--language")
    parser.add_argument("--platform")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--json",action="store_true")
    parser.add_argument("--root",type=Path,default=ROOT)
    args = parser.parse_args(argv)
    try: candidates = query_library(args.query,args.task,args.language,args.platform,args.limit,args.root)
    except (OSError,ValueError) as e: parser.exit(2,f"{e}\n")
    payload = {"query":args.query,"filters":{"task":args.task,"language":args.language,"platform":args.platform},"count":len(candidates),"candidates":candidates,"status":"retrieval-only; analysis-not-executed"}
    payload["index_scope"] = resolve_index(args.root)[1]
    if payload["index_scope"] == "public-metadata":
        payload["scope_note"] = "Public checkout: source metadata and selected SCST scripts only; complete source code and local run evidence are not distributed."
    if not candidates: payload["gap"] = "No matching executable candidate in the local index; consult verified official documentation before generating an adaptation."
    if args.json: print(json.dumps(payload,ensure_ascii=False,indent=2))
    else:
        if not candidates: print(payload["gap"])
        for c in candidates:
            print(f"{c['unit_id']} | {c['language']} | {', '.join(c.get('tasks', []))}\n  {c['local_code_path']}\n  {c['source_title']} / {c.get('source_version')}\n  {c['validation_status']} | match: {c['match_reason']}")
    return 0


if __name__ == "__main__": raise SystemExit(main())
