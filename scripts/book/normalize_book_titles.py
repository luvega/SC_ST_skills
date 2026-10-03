"""Retain source titles but publish one numbered Book title per chapter."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
from sync_chapter_bodies import split_frontmatter

ROOT = Path(__file__).resolve().parents[2]


def normalize_titles(root: Path = ROOT, write: bool = False) -> int:
    chapters = json.loads((root / "references/scst_chapters.json").read_text(encoding="utf-8"))
    core = {root / c["active_qmd"] for c in chapters}
    paths = core | {root / "book/index.qmd", root / "book/outline.qmd"}
    paths |= set((root / "book/cases").glob("*.qmd")) | set((root / "book/appendices").glob("*.qmd"))
    changed = 0
    for path in paths:
        text = path.read_text(encoding="utf-8")
        header, prose = split_frontmatter(text)
        header = re.sub(r"(?m)^title-block-style:[^\n]*\n", "", header)
        if path not in core:
            def title_attribute(m):
                raw = m.group(1).strip()
                value = json.loads(raw) if raw.startswith('"') else raw.strip("'")
                if ".unnumbered" not in value:
                    value += " {.unnumbered}"
                # Quarto 1.9.38 parsePandocTitle recognizes attributes only
                # on a '# title {attrs}' string, including YAML title values.
                if not value.startswith("# "):
                    value = "# " + value
                return "title: " + json.dumps(value, ensure_ascii=False)
            header = re.sub(r"(?m)^title:\s*(.+)$", title_attribute, header, count=1)
        # Quarto Book already generates a numbered title from YAML. Keep the
        # editing surface title, then remove only this marked duplicate in Lua.
        def source_title(m):
            value = re.sub(r"\s*\{[^}]*\}\s*$", "", m.group(1))
            return "# " + value + " {.unnumbered .scst-body-title}"
        prose = re.sub(r"(?m)^# ([^\n]+)$", source_title, prose, count=1)
        new = header + prose
        if new != text:
            changed += 1
            if write:
                path.write_text(new, encoding="utf-8")
                if path in core:
                    (path.parent / "正文.md").write_text(prose, encoding="utf-8")
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    changed = normalize_titles(write=args.write)
    print(f"{'Normalized' if args.write else 'Found'} {changed} public title/numbering changes; legacy chapters untouched.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
