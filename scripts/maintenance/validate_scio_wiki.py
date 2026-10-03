"""Validate core SCIO wiki structure and local Markdown links."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REQUIRED_ROOT_FILES = ["AGENTS.md", "index.md", "log.md", "materials/markdown/_index.md", "knowledge/_index.md"]
REQUIRED_INDEXES = [
    "knowledge/sources/_index.md",
    "knowledge/methods/_index.md",
    "patterns/_index.md",
    "examples/_index.md",
    "flashcards/_index.md",
    "references/_index.md",
    "schemas/_index.md",
]
LINK_RE = re.compile(r"(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)")
SKIP_DIRS = {"outputs", "__pycache__", ".git", ".pytest_cache", ".quarto", "_book", ".venv", "renv"}


def is_external(target: str) -> bool:
    return target.startswith(("http://", "https://", "mailto:", "#"))


def strip_anchor(target: str) -> str:
    target = target.strip().strip("<>")
    return target.split("#", 1)[0]


def validate_links() -> list[str]:
    issues: list[str] = []
    for path in ROOT.rglob("*.md"):
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if any(part in {"materials", "raw"} for part in path.parts) and "materials" in path.parts and "raw" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in LINK_RE.finditer(text):
            target = strip_anchor(match.group(1))
            if not target or is_external(target):
                continue
            if target.startswith("..") or not re.match(r"^[A-Za-z]:", target):
                resolved = (path.parent / target).resolve()
            else:
                resolved = Path(target)
            if not resolved.exists():
                rel_path = path.relative_to(ROOT).as_posix()
                issues.append(f"{rel_path}: missing link target {target}")
    return issues


def validate_jsonl() -> list[str]:
    issues: list[str] = []
    for jsonl_path in (ROOT / "materials" / "markdown").rglob("*.jsonl"):
        with jsonl_path.open(encoding="utf-8") as handle:
            for lineno, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    json.loads(line)
                except json.JSONDecodeError as exc:
                    issues.append(f"{jsonl_path.relative_to(ROOT).as_posix()}:{lineno}: invalid JSONL: {exc}")
    return issues


def run_validation() -> list[str]:
    issues: list[str] = []
    for item in REQUIRED_ROOT_FILES + REQUIRED_INDEXES:
        if not (ROOT / item).exists():
            issues.append(f"missing required file: {item}")
    issues.extend(validate_links())
    issues.extend(validate_jsonl())
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit JSON result.")
    args = parser.parse_args(argv)
    issues = run_validation()
    if args.json:
        print(json.dumps({"ok": not issues, "issues": issues}, ensure_ascii=False, indent=2))
    else:
        if issues:
            print("SCIO wiki validation failed:")
            for issue in issues:
                print(f"- {issue}")
        else:
            print("OK: SCIO wiki structure and local links are valid.")
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
