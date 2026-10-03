"""Convert active executable chunks to source-preserving static display fences.

Only the 25 approved body drafts are edited. Synchronize qmd separately.
Mermaid and ordinary fences are untouched. No scientific code is executed.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
EXECUTABLE_CHUNK = re.compile(r"^```\{(r|R|python|py|bash|sh|powershell)(?:[ ,][^}]*)?\}\s*$", re.MULTILINE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    changed = 0
    for chapter in json.loads((ROOT / "references/scst_chapters.json").read_text(encoding="utf-8")):
        path = ROOT / chapter["active_body"]
        text = path.read_text(encoding="utf-8")
        new, count = EXECUTABLE_CHUNK.subn(lambda m: "```" + m.group(1), text)
        changed += count
        if count and args.write:
            path.write_text(new, encoding="utf-8")
    print(f"{'Converted' if args.write else 'Found'} {changed} executable chunks in active drafts; code contents preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
