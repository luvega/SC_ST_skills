from __future__ import annotations

import importlib.util
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts" / "book" / "validate_book_structure.py"


def load_validator():
    spec = importlib.util.spec_from_file_location("validate_book_structure", VALIDATOR_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_quarto_book_structure_is_valid():
    validator = load_validator()
    assert validator.validate() == []


def test_book_validator_requires_support_docs_and_chapter_map():
    validator = load_validator()
    expected = {
        validator.BOOK / "outline.qmd",
        validator.BOOK / "AGENTS.md",
        validator.BOOK / "STYLE_GUIDE.md",
        validator.ROOT / "references" / "book_chapter_map.md",
    }

    assert expected.issubset(set(validator.REQUIRED_FILES))


def test_book_validator_requires_chapter_section_outline():
    validator = load_validator()

    assert "本章分节大纲" in validator.REQUIRED_CORE_SECTION_HEADINGS


def test_missing_required_sections_reports_absent_heading():
    validator = load_validator()

    missing = validator.missing_required_sections(
        "# Chapter\n\n## 学习目标\n\ncontent\n",
        ["学习目标", "实例数据与代码", "结果解释边界"],
    )

    assert missing == ["实例数据与代码", "结果解释边界"]


def test_quarto_uses_folder_index_chapters_and_outline():
    validator = load_validator()
    config_text = validator.CONFIG.read_text(encoding="utf-8")

    qmd_paths = list(dict.fromkeys(validator.extract_qmd_paths(config_text)))
    relative_paths = [path.relative_to(validator.BOOK).as_posix() for path in qmd_paths]
    chapter_paths = [path for path in relative_paths if path.startswith("chapters/")]

    assert relative_paths[:2] == ["index.qmd", "outline.qmd"]
    assert len(chapter_paths) == 25
    assert all(path.endswith("/index.qmd") for path in chapter_paths)
    assert not any(re.fullmatch(r"chapters/[^/]+\.qmd", path) for path in relative_paths)


def test_core_chapter_detection_accepts_folder_index_paths():
    validator = load_validator()

    assert validator.is_core_chapter(
        validator.BOOK / "chapters" / "01-introduction" / "index.qmd"
    )
    assert not validator.is_core_chapter(validator.BOOK / "outline.qmd")
    assert not validator.is_core_chapter(validator.BOOK / "cases" / "index.qmd")


def test_book_agents_records_external_skill_writing_policy():
    text = (ROOT / "book" / "AGENTS.md").read_text(encoding="utf-8")

    required_terms = [
        "External Scientific Skill Bridge",
        "citation-management",
        "scientific-writing",
        "markdown-mermaid-writing",
        "infographics",
        "K-Dense",
        "skill provenance",
    ]

    for term in required_terms:
        assert term in text
