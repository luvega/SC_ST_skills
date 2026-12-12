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

from scripts.scst_routing import hd_unit, resolve_request, row_platforms, term_present
from scripts.scst_run_evidence import case_evidence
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
}


def resolve_index(root: Path) -> tuple[Path, str]:
    """Prefer the complete local index; a public checkout has metadata only."""
    for relative, scope in ((PRIVATE_INDEX, "complete-local"), (PUBLIC_INDEX, "public-metadata")):
        index = Path(root).resolve() / relative
        if index.is_file():
            return index, scope
    raise FileNotFoundError(f"SCST code index unavailable: {Path(root).resolve() / PRIVATE_INDEX} (or {PUBLIC_INDEX})")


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
         "adaptations": [{**code, "path": (root / code["reference"]).as_posix(),
                          "validation_record_path": (root / code["validation_record"]).as_posix()
                          if code.get("validation_record") else None}
                         for code in study.get("adaptations", [])
                         if (not language or language == code["language"])
                         and (not task or not code.get("tasks") or task in code["tasks"])
                         and (root / code["reference"]).is_file()]}
        for study in json.loads(registry.read_text(encoding="utf-8"))
        if (root / study["reference"]).is_file()
        and (not task or task in study["tasks"])
        and (task in {"tls-he", "tls-table"} or any(term_present(term.casefold(), text) for term in study["aliases"]))
    ]


def query_library(query: str, task: str | None = None, language: str | None = None,
                  platform: str | None = None, limit: int = 5, root: Path = ROOT,
                  *, verify_files: bool = False) -> list[dict]:
    """Return code candidates using the existing list interface."""
    return search_library(query, task, language, platform, limit, root,
                          verify_files=verify_files)["candidates"]


def search_library(query: str, task: str | None = None, language: str | None = None,
                   platform: str | None = None, limit: int = 5, root: Path = ROOT,
                   *, verify_files: bool = False) -> dict:
    """Return candidates and separate sources users can consult without a script."""
    root = Path(root).resolve()
    index, index_scope = resolve_index(root)
    if limit < 1: raise ValueError("limit must be a positive integer")
    language = language.strip().casefold() if language else None
    language = {"py": "python", "bash": "shell"}.get(language, language)
    exact_id = query.strip().casefold() if re.fullmatch(r"(?:code|scst-(?:core|ch\d{2}|spatial))-[\w-]+", query.strip(), re.I) else None
    route = resolve_request("" if exact_id else query, task, platform)
    tokens = re.findall(r"h&e|[A-Za-z0-9_.-]+|[\u4e00-\u9fff]+", query.lower())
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
    for row in rows:
        row = dict(row)
        if exact_id and row["unit_id"].casefold() != exact_id:
            continue
        if row.get("kind", "code") != "code" or row.get("status") == "mentioned-not-code": continue
        if not exact_id and row.get("canonical_unit_id") and row["canonical_unit_id"] != row["unit_id"]: continue
        if language and row.get("language", "").lower() != language: continue
        tasks = {value.casefold() for value in row.get("tasks", [row.get("purpose", "")])}
        if route.task and route.task not in tasks:
            continue
        if route.platforms:
            supported = {name.casefold() for name in row_platforms(row)}
            if not any(name.casefold() in supported for name in route.platforms):
                continue
        if route.single_cell and route.task == "qc" and row.get("platform"):
            continue
        if route.observation_unit:
            unit = hd_unit(row.get("source_title", "").casefold())
            if unit and unit != route.observation_unit:
                continue
        haystack = json.dumps({key:row.get(key) for key in ("unit_id","canonical_unit_id","source_title","source_family","source_version","context","code_preview","tasks","framework","dependencies","input_object","platform")},ensure_ascii=False).lower()
        token_hits = [t for t in tokens if t in haystack]
        task_hits = [t for t in inferred if t in tasks]
        if query.strip() and not token_hits and not task_hits and not route.platforms: continue
        score = len(token_hits)*2 + len(task_hits)*4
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
        if row.get("case_id", "").startswith("scst-core-") and (root / "examples/core/validation_record.json").is_file():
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
    for _, _, candidate in sorted(scores, key=lambda x: (-x[0], x[1])):
        form, check, reason = inspect_candidate(candidate, read_h5ad=read_h5ad)
        fields = {"candidate_form": form, "code_check": check, "code_check_reason": reason}
        if check in {"unreadable", "non-code", "extraction-damaged", "syntax-error", "input-mismatch"}:
            if len(excluded) < limit:
                excluded.append({key: candidate[key] for key in ("unit_id", "source_path", "local_code_path")} | fields)
            continue
        candidates.append(candidate | fields)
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
    study_task = route.task if route.task in {"tls-he", "tls-table"} else task
    studies = study_methods(root, query, study_task, language)
    for study in studies:
        for case in candidates:
            if case.get("study_id") == study["id"]:
                record = case["historical_validation_record"]
                study["adaptations"].append({
                    "title": case["source_title"], "language": case["language"],
                    "reference": case["relative_code_path"], "path": case["local_code_path"],
                    "validation_status": case["validation_status"], "evidence_status": case["evidence_status"],
                    "validation_record": record, "validation_record_path": (root / record).as_posix(),
                })
    result = {"candidates": candidates, "index_scope": index_scope,
              "excluded_candidates": excluded,
              "resolved": {"task": route.task, "platforms": route.platforms,
                           "observation_unit": route.observation_unit}, "source_hints": [],
              "study_methods": studies}
    if index_scope == "public-metadata":
        result["scope_note"] = "Public checkout: source metadata, selected SCST scripts and historical run records. Complete source code and local run artifacts stay with the maintainer."
    if not candidates:
        result["gap"] = ("Matching files need review before use." if excluded else
                         "No code matches the task, language and platform in this checkout.")
        result["gap_reason"] = ("code-needs-review" if excluded else "source-only"
                                if sources or result["study_methods"] else "no-matching-code")
        hints = {}
        guide_keys = (*route.platforms, "velocity") if route.velocity else route.platforms
        for key in guide_keys:
            if key in SOURCE_GUIDES:
                title, url = SOURCE_GUIDES[key]
                hints[url] = {"title": title, "url": url, "kind": "documentation"}
        if result["study_methods"]:
            result["gap"] = "No matching indexed script. See study-specific methods and code below."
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
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--verify-files", action="store_true", help="hash inputs and outputs for recorded fixed cases")
    parser.add_argument("--json",action="store_true")
    parser.add_argument("--root",type=Path,default=ROOT)
    args = parser.parse_args(argv)
    try: payload = search_library(args.query,args.task,args.language,args.platform,args.limit,args.root,
                                  verify_files=args.verify_files)
    except (OSError,ValueError) as e: parser.exit(2,f"{e}\n")
    candidates = payload["candidates"]
    payload.update(query=args.query, filters={"task":args.task,"language":args.language,"platform":args.platform},
                   count=len(candidates), status="retrieval-only; analysis-not-executed")
    if args.json: print(json.dumps(payload,ensure_ascii=False,indent=2))
    else:
        print(f"Library: {payload['index_scope']}")
        if not candidates: print(payload["gap"])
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
        for c in candidates:
            evidence = f" | {c['evidence_reason']}" if c.get("evidence_reason") else ""
            print(f"{c['unit_id']} | {c['language']} | {', '.join(c.get('tasks', []))}\n  {c['local_code_path']}\n  {c['source_title']} / {c.get('source_version')}\n  {c['candidate_scope']} | {c['validation_status']}{evidence} | match: {c['match_reason']}")
            print(f"  {c['candidate_form']} | {c['code_check_reason']}")
            for origin in c["source_origins"]:
                if origin.get("source_url"):
                    print(f"  {origin.get('source_title', 'Source')}: {origin['source_url']}")
            if c.get("validation_method_reviews"):
                for method, review in c["validation_method_reviews"].items():
                    print(f"  {method}: {review}")
        for item in payload["excluded_candidates"]:
            print(f"  {item['unit_id']} 暂不作代码候选。{item['code_check_reason']}")
    return 0


if __name__ == "__main__": raise SystemExit(main())
