from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts" / "maintenance" / "audit_kdense_skills.py"


def load_audit_module():
    spec = importlib.util.spec_from_file_location("audit_kdense_skills", SCRIPT_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def write_skill(repo: Path, skill: str, description: str, license_name: str = "MIT") -> None:
    skill_dir = repo / "skills" / skill
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(
        "\n".join(
            [
                "---",
                f"name: {skill}",
                f"description: {description}",
                f"license: {license_name}",
                "---",
                "",
                f"# {skill}",
                "",
                "Body.",
                "",
            ]
        ),
        encoding="utf-8",
    )


def test_frontmatter_parsing_accepts_kdense_style_metadata():
    audit = load_audit_module()
    fields = audit.extract_frontmatter(
        """---
name: scanpy
description: "Standard single-cell RNA-seq analysis pipeline."
license: BSD-3-Clause
metadata: {"version": "1.3", "skill-author": "K-Dense Inc."}
---

# Scanpy
"""
    )

    assert fields["name"] == "scanpy"
    assert fields["description"] == "Standard single-cell RNA-seq analysis pipeline."
    assert fields["license"] == "BSD-3-Clause"


def test_audit_classifies_scst_layers_and_book_visual_roles(tmp_path):
    audit = load_audit_module()
    repo = tmp_path / "repo"
    write_skill(repo, "scanpy", "Standard single-cell RNA-seq analysis pipeline.")
    write_skill(repo, "pathway-enrichment", "Run pathway and gene-set enrichment analysis.")
    write_skill(repo, "scientific-schematics", "Create publication-quality scientific diagrams.")
    write_skill(repo, "infographics", "Create professional infographics.")
    (repo / "skills" / "scientific-schematics" / "references").mkdir()
    (repo / "skills" / "scientific-schematics" / "references" / "best_practices.md").write_text(
        "x", encoding="utf-8"
    )

    local_skills = tmp_path / "local-skills"
    (local_skills / "scientific-schematics").mkdir(parents=True)

    summary, rows = audit.audit_candidates(
        repo,
        "https://github.com/K-Dense-AI/scientific-agent-skills.git",
        ["scanpy", "pathway-enrichment", "scientific-schematics", "infographics"],
        local_skills,
    )
    by_skill = {row.skill: row for row in rows}

    assert summary["all_skill_count"] == 4
    assert by_skill["scanpy"].three_row_model == "post-count-qc-annotation-umap"
    assert by_skill["pathway-enrichment"].three_row_model == "downstream-statistics"
    assert by_skill["scientific-schematics"].scst_layer == "book-visual-communication"
    assert by_skill["scientific-schematics"].book_visual_role == "generated schematic for concepts/workflows"
    assert by_skill["scientific-schematics"].local_overlap == "exact-local-skill-exists"
    assert by_skill["scientific-schematics"].recommended_action == "bridge-not-copy"
    assert by_skill["infographics"].recommended_action == "summarize-for-book-visual-routing"


def test_audit_writes_json_tsv_and_markdown_report(tmp_path):
    audit = load_audit_module()
    repo = tmp_path / "repo"
    write_skill(repo, "scanpy", "Standard single-cell RNA-seq analysis pipeline.")
    write_skill(repo, "infographics", "Create professional infographics.")

    parser = audit.build_parser()
    args = parser.parse_args(
        [
            "--repo-dir",
            str(repo),
            "--output-dir",
            str(tmp_path / "out"),
            "--local-skills-dir",
            str(tmp_path / "local-skills"),
            "--candidate",
            "scanpy",
            "--candidate",
            "infographics",
            "--write-report",
        ]
    )
    summary, rows = audit.run(args)

    assert summary["candidate_count"] == 2
    assert len(rows) == 2
    json_path = tmp_path / "out" / "kdense_skill_audit.json"
    assert json_path.exists()
    assert (tmp_path / "out" / "kdense_skill_candidates.tsv").exists()
    assert (tmp_path / "out" / "kdense_skill_audit.md").exists()
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["skills"][1]["skill"] == "scanpy"
