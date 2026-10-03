"""Check or synchronize the 25 active body-only chapter drafts.

正文.md is the editing surface. --write updates only qmd bodies, preserving YAML.
Historical chapters and frontmatter are never rewritten by this tool.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def split_frontmatter(text: str) -> tuple[str, str]:
    if not text.startswith("---\n"):
        raise ValueError("Missing YAML frontmatter")
    match = re.search(r"\n---\s*\n", text[4:])
    if not match:
        raise ValueError("Unterminated YAML frontmatter")
    end = 4 + match.end()
    return text[:end], text[end:].lstrip("\n")


def synchronize(root: Path = ROOT, write: bool = False) -> list[str]:
    manifest = json.loads((root / "references/scst_chapters.json").read_text(encoding="utf-8"))
    issues = []
    for chapter in manifest:
        qmd, body = root / chapter["active_qmd"], root / chapter["active_body"]
        if not qmd.is_file() or not body.is_file():
            issues.append(f"{chapter['id']}: missing qmd/body")
            continue
        text = body.read_text(encoding="utf-8")
        if text.startswith("---") or not text.startswith("# "):
            issues.append(f"{chapter['id']}: 正文.md must start with body title, without YAML")
            continue
        try:
            header, current = split_frontmatter(qmd.read_text(encoding="utf-8"))
        except ValueError as error:
            issues.append(f"{chapter['id']}: {error}")
            continue
        if text != current:
            if write:
                qmd.write_text(header + text, encoding="utf-8")
            else:
                issues.append(f"{chapter['id']}: qmd body differs from 正文.md")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    issues = synchronize(write=args.write)
    if issues:
        print("\n".join(issues))
        return 1
    print("OK: 25 active chapter bodies are synchronized; YAML and legacy files preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
