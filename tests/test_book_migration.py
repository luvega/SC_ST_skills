"""Protect approved structure, authored prose, sync and publication boundaries."""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    path = ROOT / "scripts/book" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_active_25_bodies_are_exact_and_legacy_excluded():
    validator = load("validate_book_structure")
    entries = json.loads((ROOT / "references/scst_chapters.json").read_text(encoding="utf-8"))
    assert [c["id"] for c in entries] == [f"{i:02}" for i in range(1, 26)]
    for chapter in entries:
        assert chapter["method_ids"] == chapter["tasks"]
        text = (ROOT / chapter["active_qmd"]).read_text(encoding="utf-8")
        body = (ROOT / chapter["active_body"]).read_text(encoding="utf-8")
        assert validator.split_frontmatter(text)[1] == body
        assert body.startswith("# ") and not body.startswith("---")
        assert not set(chapter["old_chapters"]) & {chapter["slug"]}


def test_sync_preserves_frontmatter_and_updates_only_active_body(tmp_path):
    sync = load("sync_chapter_bodies")
    (tmp_path / "references").mkdir()
    (tmp_path / "active").mkdir()
    entry = {"id": "01", "active_qmd": "active/index.qmd", "active_body": "active/正文.md"}
    (tmp_path / "references/scst_chapters.json").write_text(json.dumps([entry]), encoding="utf-8")
    header = '---\ntitle: "immutable metadata"\nsource_files: ["old.md"]\n---\n\n'
    qmd = tmp_path / "active/index.qmd"
    qmd.write_text(header + "# old\n", encoding="utf-8")
    (tmp_path / "active/正文.md").write_text("# new\n\nbody\n", encoding="utf-8")
    legacy = tmp_path / "legacy.md"
    legacy.write_text("legacy\n", encoding="utf-8")
    assert sync.synchronize(tmp_path) == ["01: qmd body differs from 正文.md"]
    assert sync.synchronize(tmp_path, write=True) == []
    assert qmd.read_text(encoding="utf-8") == header + "# new\n\nbody\n"
    assert legacy.read_text(encoding="utf-8") == "legacy\n"


def test_sync_rejects_frontmatter_in_body(tmp_path):
    sync = load("sync_chapter_bodies")
    (tmp_path / "references").mkdir()
    (tmp_path / "references/scst_chapters.json").write_text(json.dumps([{"id": "01", "active_qmd": "index.qmd", "active_body": "正文.md"}]), encoding="utf-8")
    (tmp_path / "index.qmd").write_text("---\ntitle: test\n---\n\n# title\n", encoding="utf-8")
    (tmp_path / "正文.md").write_text("---\ntitle: wrong\n---\n", encoding="utf-8")
    assert "body title" in sync.synchronize(tmp_path, write=True)[0]


def test_validator_detects_private_links_and_missing_code_metadata():
    validator = load("validate_book_structure")
    origin = validator.BOOK / "chapters/01-research-design"
    assert "outside book" in validator.private_link_issues("[source](../../../materials/raw/private.pdf)", origin)[0]
    assert validator.private_link_issues("[official](https://example.org/book)\n`../../../materials/raw/private.pdf`", origin) == []
    issues = validator.code_metadata_issues("```python\nprint('unreviewed')\n```\n")
    assert any("validation_status" in issue for issue in issues)
    assert any("input_object" in issue for issue in issues)


def test_local_provenance_gate_is_optional_for_public_ci():
    validator = load("validate_book_structure")
    origin = validator.BOOK / "chapters/01-research-design"
    text = '---\ntitle: test\nsource_files:\n  - "../../../materials/raw/workbuddy_sc00_2026/nonexistent.md"\n---\n\n# title\n'
    assert validator.metadata_path_issues(text, origin) == []
    assert validator.metadata_path_issues(text, origin, check_local_sources=True)


def test_history_and_fixed_cases_remain_distinct():
    text = (ROOT / "book/chapters/23-multisample-case/正文.md").read_text(encoding="utf-8")
    assert "历史记录" in text and "smoke-tested-fixed-input" in text
    assert "~replicate+label" in text
    appendix = (ROOT / "book/appendices/05-source-maintenance.qmd").read_text(encoding="utf-8")
    assert "原稿专题 12.6" in appendix
    active = (ROOT / "book/chapters/25-templates-skill-use/正文.md").read_text(encoding="utf-8")
    assert "跨项目复用" in active
    assert "原稿专题 12.6" not in active
