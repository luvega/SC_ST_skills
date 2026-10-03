"""Audit K-Dense Scientific Agent Skills for SCST routing.

This script records external skill metadata and produces a local-only audit
report. It does not install or mirror external skills into SCST.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPO_URL = "https://github.com/K-Dense-AI/scientific-agent-skills.git"
DEFAULT_OUTPUT_DIR = ROOT / "outputs" / "maintenance" / "external_skill_audit"
DEFAULT_LOCAL_SKILLS_DIR = Path.home() / ".codex" / "skills"

ANALYSIS_CORE = {
    "scanpy",
    "anndata",
    "scvi-tools",
    "scvelo",
    "cellxgene-census",
}
DOWNSTREAM_EXPLANATION = {
    "pathway-enrichment",
    "pydeseq2",
    "statsmodels",
    "statistical-analysis",
    "networkx",
    "umap-learn",
}
BOOK_VISUAL = {
    "matplotlib",
    "seaborn",
    "scientific-visualization",
    "scientific-schematics",
    "infographics",
    "markdown-mermaid-writing",
}
LARGE_DATA_SUPPORT = {"zarr-python", "polars", "dask"}

DEFAULT_CANDIDATES = sorted(
    ANALYSIS_CORE | DOWNSTREAM_EXPLANATION | BOOK_VISUAL
)

LOCAL_COVERAGE = {
    "matplotlib": "covered-by-local-scientific-visualization",
    "seaborn": "covered-by-local-scientific-visualization",
    "infographics": "missing-local-book-visual-skill",
}

BOOK_VISUAL_ROLE = {
    "matplotlib": "real-data plotting backend",
    "seaborn": "real-data statistical plotting",
    "scientific-visualization": "publication-ready real-data figures",
    "scientific-schematics": "generated schematic for concepts/workflows",
    "infographics": "generated infographic for chapter summaries",
    "markdown-mermaid-writing": "version-controlled structural diagram source",
}

THREE_ROW_MODEL = {
    "scanpy": "post-count-qc-annotation-umap",
    "anndata": "post-count-qc-annotation-umap",
    "scvi-tools": "post-count-qc-annotation-umap",
    "scvelo": "downstream-statistics",
    "cellxgene-census": "source-discovery",
    "pathway-enrichment": "downstream-statistics",
    "pydeseq2": "downstream-statistics",
    "statsmodels": "downstream-statistics",
    "statistical-analysis": "downstream-statistics",
    "networkx": "downstream-statistics",
    "umap-learn": "post-count-qc-annotation-umap",
    "zarr-python": "large-data-support",
    "polars": "large-data-support",
    "dask": "large-data-support",
    "matplotlib": "visualization",
    "seaborn": "visualization",
    "scientific-visualization": "visualization",
    "scientific-schematics": "book-visual-communication",
    "infographics": "book-visual-communication",
    "markdown-mermaid-writing": "book-visual-communication",
}


@dataclass(frozen=True)
class SkillMeta:
    skill: str
    name: str
    description: str
    license: str
    source_repo: str
    source_url: str
    commit: str
    scst_layer: str
    three_row_model: str
    book_visual_role: str
    local_overlap: str
    recommended_action: str
    risk: str
    reference_count: int
    script_count: int
    test_count: int
    exists: bool


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def run_git(args: list[str], cwd: Path | None = None) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        check=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return completed.stdout.strip()


def ensure_repo(repo_url: str, repo_dir: Path | None, output_dir: Path) -> Path:
    if repo_dir:
        return repo_dir.resolve()
    target = output_dir / "_scientific-agent-skills"
    if target.exists():
        if (target / ".git").exists() and not (target / "skills").exists():
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(target),
                    "sparse-checkout",
                    "set",
                    "--no-cone",
                    "README.md",
                    "LICENSE.md",
                    "pyproject.toml",
                    "docs/*",
                    "skills/*/SKILL.md",
                    "skills/*/references/*",
                    "skills/*/scripts/*",
                    "skills/*/tests/*",
                ],
                check=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        return target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["git", "clone", "--depth=1", "--filter=blob:none", "--sparse", repo_url, str(target)],
            check=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        subprocess.run(
            [
                "git",
                "-C",
                str(target),
                "sparse-checkout",
                "set",
                "--no-cone",
                "README.md",
                "LICENSE.md",
                "pyproject.toml",
                "docs/*",
                "skills/*/SKILL.md",
                "skills/*/references/*",
                "skills/*/scripts/*",
                "skills/*/tests/*",
            ],
            check=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"failed to clone K-Dense skills repository: {exc.stderr}") from exc
    return target.resolve()


def get_commit(repo: Path) -> str:
    try:
        return run_git(["rev-parse", "HEAD"], cwd=repo)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown-local"


def list_all_skill_names(repo: Path) -> list[str]:
    skills_dir = repo / "skills"
    if not skills_dir.exists():
        return []
    return sorted(path.parent.name for path in skills_dir.glob("*/SKILL.md"))


def extract_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        return {}
    match = re.match(r"^---\s*\n(.*?)\n---\s*", text, flags=re.DOTALL)
    if not match:
        return {}
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if not line or line.startswith((" ", "\t")) or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        fields[key.strip()] = value
    return fields


def read_skill_frontmatter(repo: Path, skill: str) -> tuple[bool, dict[str, str]]:
    path = repo / "skills" / skill / "SKILL.md"
    if not path.exists():
        return False, {}
    return True, extract_frontmatter(path.read_text(encoding="utf-8", errors="replace"))


def count_files(repo: Path, skill: str, folder: str) -> int:
    root = repo / "skills" / skill / folder
    if not root.exists():
        return 0
    return sum(1 for path in root.rglob("*") if path.is_file())


def scst_layer(skill: str) -> str:
    if skill in ANALYSIS_CORE:
        return "analysis-core"
    if skill in DOWNSTREAM_EXPLANATION:
        return "downstream-statistics-and-interpretation"
    if skill in BOOK_VISUAL:
        return "book-visual-communication"
    if skill in LARGE_DATA_SUPPORT:
        return "large-data-support"
    return "out-of-scope"


def local_overlap(skill: str, local_skills_dir: Path) -> str:
    if (local_skills_dir / skill).exists():
        return "exact-local-skill-exists"
    return LOCAL_COVERAGE.get(skill, "no-local-skill")


def recommended_action(skill: str, overlap: str) -> str:
    if overlap in {"exact-local-skill-exists", "covered-by-local-scientific-visualization"}:
        return "bridge-not-copy"
    if skill in {"scientific-schematics", "infographics"}:
        return "summarize-for-book-visual-routing"
    if skill in BOOK_VISUAL:
        return "summarize-for-visual-routing"
    if skill in LARGE_DATA_SUPPORT:
        return "summarize-as-support-layer"
    return "summarize-and-route"


def risk(skill: str, overlap: str, exists: bool) -> str:
    risks = []
    if not exists:
        risks.append("source-skill-not-found")
    if overlap.startswith("exact") or overlap.startswith("covered"):
        risks.append("local-overlap")
    if skill in {"scientific-schematics", "infographics"}:
        risks.append("generated-visuals-need-prompt-provenance-and-human-review")
    if skill in {"scanpy", "anndata", "scvi-tools", "scvelo", "cellxgene-census"}:
        risks.append("package-version-and-runtime-drift")
    if not risks:
        risks.append("external-reference-only")
    return "; ".join(risks)


def audit_candidates(
    repo: Path,
    repo_url: str,
    candidates: list[str],
    local_skills_dir: Path,
) -> tuple[dict, list[SkillMeta]]:
    commit = get_commit(repo)
    all_skills = list_all_skill_names(repo)
    rows: list[SkillMeta] = []
    for skill in candidates:
        exists, frontmatter = read_skill_frontmatter(repo, skill)
        overlap = local_overlap(skill, local_skills_dir)
        rows.append(
            SkillMeta(
                skill=skill,
                name=frontmatter.get("name", skill),
                description=frontmatter.get("description", ""),
                license=frontmatter.get("license", ""),
                source_repo=repo_url,
                source_url=f"https://github.com/K-Dense-AI/scientific-agent-skills/tree/{commit}/skills/{skill}",
                commit=commit,
                scst_layer=scst_layer(skill),
                three_row_model=THREE_ROW_MODEL.get(skill, "unclassified"),
                book_visual_role=BOOK_VISUAL_ROLE.get(skill, ""),
                local_overlap=overlap,
                recommended_action=recommended_action(skill, overlap),
                risk=risk(skill, overlap, exists),
                reference_count=count_files(repo, skill, "references") if exists else 0,
                script_count=count_files(repo, skill, "scripts") if exists else 0,
                test_count=count_files(repo, skill, "tests") if exists else 0,
                exists=exists,
            )
        )
    summary = {
        "generated_at": now_iso(),
        "source_repo": repo_url,
        "commit": commit,
        "repo_dir": str(repo),
        "all_skill_count": len(all_skills),
        "candidate_count": len(rows),
        "candidate_layers": dict(sorted(count_by(row.scst_layer for row in rows).items())),
        "recommended_actions": dict(sorted(count_by(row.recommended_action for row in rows).items())),
    }
    return summary, rows


def count_by(values) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_tsv(path: Path, rows: list[SkillMeta]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(asdict(rows[0]).keys()) if rows else [field.name for field in SkillMeta.__dataclass_fields__.values()]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(asdict(row))


def render_markdown(summary: dict, rows: list[SkillMeta]) -> str:
    lines = [
        "# K-Dense Skill Audit For SCST",
        "",
        f"- Generated at: `{summary['generated_at']}`",
        f"- Source repository: `{summary['source_repo']}`",
        f"- Commit: `{summary['commit']}`",
        f"- Total skills seen: {summary['all_skill_count']}",
        f"- Candidate skills audited: {summary['candidate_count']}",
        "",
        "## Layer Counts",
        "",
        "| SCST layer | Count |",
        "|:---|---:|",
    ]
    for layer, count in summary["candidate_layers"].items():
        lines.append(f"| `{layer}` | {count} |")
    lines.extend(
        [
            "",
            "## Candidate Matrix",
            "",
            "| Skill | Layer | Three-row model | Book visual role | Local overlap | Action | Risk |",
            "|:---|:---|:---|:---|:---|:---|:---|",
        ]
    )
    for row in rows:
        visual = row.book_visual_role or "-"
        lines.append(
            f"| [`{row.skill}`]({row.source_url}) | `{row.scst_layer}` | `{row.three_row_model}` | "
            f"{visual} | `{row.local_overlap}` | `{row.recommended_action}` | {row.risk} |"
        )
    lines.extend(
        [
            "",
            "## Integration Boundary",
            "",
            "- This audit indexes external skills; it does not install or mirror them.",
            "- Use `bridge-not-copy` rows as routing references because a local SCST/Codex skill already covers the task.",
            "- Use generated schematic/infographic skills only for book visual communication, not as validation evidence for biological results.",
            "- Keep real-data figures on reproducible plotting routes such as FigureYa, matplotlib, seaborn, or scientific-visualization.",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(output_dir: Path, summary: dict, rows: list[SkillMeta]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "kdense_skill_audit.json", {"summary": summary, "skills": [asdict(row) for row in rows]})
    write_tsv(output_dir / "kdense_skill_candidates.tsv", rows)
    (output_dir / "kdense_skill_audit.md").write_text(render_markdown(summary, rows), encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-url", default=DEFAULT_REPO_URL, help="K-Dense skills repository URL.")
    parser.add_argument("--repo-dir", type=Path, help="Existing local checkout to audit.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Directory for local audit outputs.")
    parser.add_argument("--local-skills-dir", type=Path, default=DEFAULT_LOCAL_SKILLS_DIR, help="Local Codex skills directory for overlap checks.")
    parser.add_argument("--candidate", action="append", dest="candidates", help="Candidate skill to audit; repeat to override defaults.")
    parser.add_argument("--write-report", action="store_true", help="Write JSON, TSV, and Markdown audit outputs.")
    parser.add_argument("--json", action="store_true", help="Print summary as JSON.")
    return parser


def run(args: argparse.Namespace) -> tuple[dict, list[SkillMeta]]:
    output_dir = args.output_dir.resolve()
    repo = ensure_repo(args.repo_url, args.repo_dir, output_dir)
    candidates = sorted(args.candidates or DEFAULT_CANDIDATES)
    summary, rows = audit_candidates(repo, args.repo_url, candidates, args.local_skills_dir.resolve())
    if args.write_report:
        write_outputs(output_dir, summary, rows)
    return summary, rows


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        summary, _rows = run(args)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if args.json or not args.write_report:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
