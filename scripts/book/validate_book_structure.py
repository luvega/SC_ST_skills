"""Validate the task-based SCST book, body sync and public source boundary."""

from __future__ import annotations

import re
import json
import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / "book"
CONFIG = BOOK / "_quarto.yml"
MANIFEST = ROOT / "references/scst_chapters.json"
REQUIRED_FILES = [
    BOOK / "_quarto.yml",
    BOOK / "index.qmd",
    BOOK / "outline.qmd",
    BOOK / "references.bib",
    BOOK / "AGENTS.md",
    BOOK / "STYLE_GUIDE.md",
    ROOT / "references" / "book_chapter_map.md",
    ROOT / "references" / "book_migration_map.md",
    MANIFEST,
    BOOK / "filters/single-chapter-title.lua",
    ROOT / ".github" / "workflows" / "publish-book.yml",
]
REQUIRED_FRONTMATTER_FIELDS = [
    "title",
    "date",
    "chapters_role",
    "source_files",
    "status",
    "claims",
    "relations",
]
REQUIRED_CORE_SECTION_HEADINGS = [
    "本章分节大纲",
    "课程来源",
    "参考来源",
    "学习目标",
    "实例数据与代码",
    "结果解释边界",
    "可晋级素材",
]
QMD_RE = re.compile(r"^\s*-\s+([A-Za-z0-9_./-]+\.qmd)\s*$")
CODE_METADATA_FIELDS = ["source_path", "data_source", "input_object", "expected_output", "validation_status"]


def split_frontmatter(text: str) -> tuple[str, str]:
    if not text.startswith("---\n"):
        return "", text
    match = re.search(r"\n---\s*\n", text[4:])
    if not match:
        return "", text
    end = 4 + match.end()
    return text[:end], text[end:].lstrip("\n")


def without_fences(text: str) -> str:
    return re.sub(r"^\s*```[^\n]*\n.*?^\s*```\s*$", "", text, flags=re.MULTILINE | re.DOTALL)


def code_metadata_issues(text: str) -> list[str]:
    issues = []
    for number, match in enumerate(re.finditer(r"^```([^\n]*)\n(.*?)^```\s*$", text, re.MULTILINE | re.DOTALL), 1):
        language, body = match.groups()
        if not re.search(r"\b(r|R|python|py|bash|sh|powershell|json|yaml|yml)\b", language):
            continue
        content = body
        if "json" in language.lower():
            content = text[max(0, match.start() - 1200):match.start()] + body
        for field in CODE_METADATA_FIELDS:
            if not re.search(rf"\b{field}`?\s*:", content):
                issues.append(f"code block {number}: missing {field}")
    return issues


def private_link_issues(text: str, origin: Path) -> list[str]:
    """Book hrefs resolve only to rendered qmd, selected assets, or web URLs."""
    issues = []
    for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", without_fences(text)):
        value = target.strip().strip("<>")
        if value.startswith(("https://", "http://", "#", "mailto:")):
            continue
        resolved = (origin / value.split("#", 1)[0]).resolve()
        if not resolved.is_relative_to(BOOK):
            issues.append(f"public link points outside book: {value}")
        elif resolved.suffix != ".qmd" and "assets" not in resolved.parts:
            issues.append(f"public link points to unselected source: {value}")
        elif not resolved.exists() and not (resolved.parent == BOOK / "assets/code/core" and (ROOT / "examples/core" / resolved.name).is_file()):
            issues.append(f"missing public book link: {value}")
    return issues


def local_only_provenance(path: Path) -> bool:
    relative = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else ""
    return relative.startswith(("materials/raw/workbuddy_sc00_2026/", "materials/markdown/workbuddy_sc00_2026/documents/"))


def metadata_path_issues(text: str, origin: Path, check_local_sources: bool = False) -> list[str]:
    header, _ = split_frontmatter(text)
    targets = re.findall(r"(?m)^\s*target:\s*\"([^\"]+)\"", header)
    match = re.search(r"(?ms)^source_files:\s*(\[[^\n]*\]|\n(?:\s+-[^\n]*\n)+)", header)
    if match:
        targets += re.findall(r'"([^\"]+)"', match.group(1))
    issues = []
    for value in targets:
        if value.startswith(("http://", "https://")) or not value.startswith(("./", "../")):
            continue
        path = (origin / value).resolve()
        if local_only_provenance(path) and not check_local_sources:
            continue
        if not path.exists():
            issues.append(f"missing managed metadata path: {value}")
    return issues


def extract_qmd_paths(config_text: str) -> list[Path]:
    paths: list[Path] = []
    for line in config_text.splitlines():
        match = QMD_RE.match(line)
        if match:
            paths.append(BOOK / match.group(1))
    return paths


def read_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    fields: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" not in line or line.startswith(" "):
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields


def missing_required_sections(text: str, headings: list[str]) -> list[str]:
    present = set()
    for line in text.splitlines():
        if not line.startswith("## "):
            continue
        heading = re.sub(r"\s+\{[^}]*\}\s*$", "", line[3:]).strip()
        # Numbered teaching sections and Quarto anchors preserve the contract title.
        present.add(re.sub(r"^\d+\.\s*", "", heading))
    return [heading for heading in headings if heading not in present]


def is_core_chapter(path: Path) -> bool:
    """Return true for publishable core chapters in folder-index form."""
    return path.name == "index.qmd" and path.parent.parent == BOOK / "chapters"


def validate(check_local_sources: bool = False) -> list[str]:
    issues: list[str] = []
    for path in REQUIRED_FILES:
        if not path.exists():
            issues.append(f"missing required file: {path.relative_to(ROOT).as_posix()}")

    if not CONFIG.exists():
        return issues

    config_text = CONFIG.read_text(encoding="utf-8")
    # render whitelist and chapters repeat entries; a page is validated once.
    qmd_paths = list(dict.fromkeys(extract_qmd_paths(config_text)))
    if not qmd_paths:
        issues.append("book/_quarto.yml lists no .qmd chapters")

    for path in qmd_paths:
        if path.parent == BOOK / "chapters" and path.name.endswith(".qmd"):
            issues.append(
                f"{path.relative_to(ROOT).as_posix()}: flat core chapter path listed; "
                "use chapters/<chapter>/index.qmd"
            )
        if not path.exists():
            issues.append(f"missing chapter: {path.relative_to(ROOT).as_posix()}")
            continue
        text = path.read_text(encoding="utf-8")
        fields = read_frontmatter(path)
        if not fields:
            issues.append(f"{path.relative_to(ROOT).as_posix()}: missing YAML frontmatter")
            continue
        for field in REQUIRED_FRONTMATTER_FIELDS:
            if field not in fields:
                issues.append(f"{path.relative_to(ROOT).as_posix()}: missing frontmatter field {field}")
        if is_core_chapter(path):
            if re.search(r"(?m)^```\{(?:r|R|python|py|bash|sh|powershell)(?:[ ,}])", text):
                issues.append(f"{path.relative_to(ROOT).as_posix()}: executable chunk in static public chapter")
            if ".scst-body-title}" not in split_frontmatter(text)[1].splitlines()[0]:
                issues.append(f"{path.relative_to(ROOT).as_posix()}: missing source-title rendering marker")
            for section in missing_required_sections(text, REQUIRED_CORE_SECTION_HEADINGS):
                issues.append(
                    f"{path.relative_to(ROOT).as_posix()}: missing required section {section}"
                )
            body_path = path.parent / "正文.md"
            if not body_path.is_file():
                issues.append(f"{path.relative_to(ROOT).as_posix()}: missing 正文.md")
            else:
                body = body_path.read_text(encoding="utf-8")
                if body.startswith("---") or not body.startswith("# "):
                    issues.append(f"{body_path.relative_to(ROOT).as_posix()}: body-only title required")
                if split_frontmatter(text)[1] != body:
                    issues.append(f"{path.relative_to(ROOT).as_posix()}: body out of sync with 正文.md")
                # Guards against replacing existing methods with an empty contract.
                if len(body) < 3500:
                    issues.append(f"{path.relative_to(ROOT).as_posix()}: insufficient method prose")
            for issue in code_metadata_issues(text):
                issues.append(f"{path.relative_to(ROOT).as_posix()}: {issue}")
        for issue in private_link_issues(split_frontmatter(text)[1], path.parent):
            issues.append(f"{path.relative_to(ROOT).as_posix()}: {issue}")
        for issue in metadata_path_issues(text, path.parent, check_local_sources):
            issues.append(f"{path.relative_to(ROOT).as_posix()}: {issue}")
        if not is_core_chapter(path) and (".unnumbered" not in fields.get("title", "") or not fields.get("title", "").strip('"').startswith("# ")):
            issues.append(f"{path.relative_to(ROOT).as_posix()}: supporting YAML title must use '# Title {{.unnumbered}}' for Book parser")

    if MANIFEST.is_file():
        chapters = json.loads(MANIFEST.read_text(encoding="utf-8"))
        expected_ids = [f"{i:02}" for i in range(1, 26)]
        if [c.get("id") for c in chapters] != expected_ids:
            issues.append("chapter manifest must list exactly ordered ids 01..25")
        active_paths = [ROOT / c.get("active_qmd", "") for c in chapters]
        if len(set(active_paths)) != 25:
            issues.append("chapter manifest contains duplicate or missing active qmd paths")
        if {p for p in qmd_paths if is_core_chapter(p)} != set(active_paths):
            issues.append("Quarto navigation/render differs from the 25 active chapter manifest")
        for chapter, path in zip(chapters, active_paths):
            if chapter.get("method_ids") != chapter.get("tasks"):
                issues.append(f"{chapter.get('id')}: method_ids must match canonical task slugs")
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8")
            for task in chapter.get("tasks", []):
                method = ROOT / "materials/markdown/code_library/methods" / (task + ".md")
                if not method.is_file():
                    issues.append(f"{chapter['id']}: missing task method card {task}")
                if f'    method_id: "{task}"' not in text or f"/methods/{task}.md" not in text:
                    issues.append(f"{chapter['id']}: missing applies_to relation for {task}")
            for source in chapter.get("source_files", []):
                if local_only_provenance(ROOT / source) and not check_local_sources:
                    continue
                if not (ROOT / source).is_file():
                    issues.append(f"{chapter['id']}: missing source file {source}")
        render_section = re.search(r"(?ms)^  render:\n(.*?)(?=^\S|\Z)", config_text)
        if not render_section:
            issues.append("project.render must explicitly whitelist public pages")
        elif "*" in render_section.group(1):
            issues.append("project.render cannot use glob for legacy/source pages")
        if not re.search(r"(?m)^execute:\s*\n\s+eval:\s*false", config_text):
            issues.append("book config must keep execute.eval false")

    bibliography = re.search(r"^bibliography:\s+(.+)$", config_text, re.MULTILINE)
    if bibliography:
        bib_path = BOOK / bibliography.group(1).strip().strip('"')
        if not bib_path.exists():
            issues.append(f"missing bibliography: {bib_path.relative_to(ROOT).as_posix()}")
    else:
        issues.append("book/_quarto.yml missing bibliography field")

    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-local-sources", action="store_true", help="Additionally require ignored raw/derived provenance on this machine")
    args = parser.parse_args()
    issues = validate(check_local_sources=args.check_local_sources)
    if issues:
        print("SCST book validation failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print("OK: SCST book structure is valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
