"""Check source-use records and teaching links, without judging prose quality."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
ACTIONS = {"正文展开", "深读专题", "案例专题", "重复合并", "不采用"}


def digest(value):
    return hashlib.sha256(value).hexdigest()


def validate_rows(rows, root=ROOT, local_sources=False):
    issues = []
    identities = [r.get("coverage_id") for r in rows]
    if len(set(identities)) != len(identities) or None in identities:
        issues.append("Missing or duplicate coverage ID")
    known = set(identities)
    for row in rows:
        label = row.get("coverage_id", "unknown")
        for field in ["knowledge_point", "teaching_question", "source_id", "source_role",
                      "source_version", "source_path", "source_file_sha256",
                      "source_fragment", "body_path", "body_anchor",
                      "adoption", "treatment_reason", "statement_review"]:
            if not row.get(field):
                issues.append(f"{label}: missing {field}")
        if row.get("adoption") not in ACTIONS:
            issues.append(f"{label}: unknown adoption")
        if row.get("adoption") == "重复合并" and not row.get("merged_into"):
            issues.append(f"{label}: merged record needs destination")
        for target in row.get("merged_into", []):
            if target not in known or target == label:
                issues.append(f"{label}: invalid merge destination {target}")
        body = root / row.get("body_path", "")
        if not body.is_file():
            issues.append(f"{label}: missing chapter body")
            continue
        content = body.read_text(encoding="utf-8")
        anchors = set(re.findall(r"\{#([A-Za-z0-9_-]+)(?:[ }])", content))
        for anchor in [row.get("body_anchor")] + row.get("figure_ids", []) + row.get("exercise_ids", []):
            if anchor not in anchors:
                issues.append(f"{label}: missing body anchor {anchor}")
        for region in row.get("code_regions", []):
            path = root / region["path"]
            if not path.is_file():
                issues.append(f"{label}: missing code {region['path']}")
                continue
            code = path.read_text(encoding="utf-8")
            tag = re.escape(region["region"])
            if not re.search(rf"(?m)^\s*# region {tag}\s*$", code) or not re.search(
                    rf"(?m)^\s*# endregion {tag}\s*$", code):
                issues.append(f"{label}: missing code region {region['region']}")
        if local_sources:
            source = root / row.get("source_path", "")
            if not source.is_file():
                issues.append(f"{label}: local source unavailable")
                continue
            raw = source.read_bytes()
            if digest(raw) != row.get("source_file_sha256"):
                issues.append(f"{label}: source file changed")
            fragment = row.get("source_fragment", {})
            start, end = fragment.get("line_start", 0), fragment.get("line_end", 0)
            lines = raw.decode("utf-8").splitlines()
            if not (1 <= start <= end <= len(lines)):
                issues.append(f"{label}: invalid source range")
            elif digest(("\n".join(lines[start-1:end]) + "\n").encode("utf-8")) != fragment.get("sha256_utf8_lf"):
                issues.append(f"{label}: source fragment changed")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-sources", action="store_true",
                        help="Check ignored provenance hashes on the author workstation")
    parser.add_argument("--ledger", type=Path, default=ROOT / "references/teaching_coverage/ch06.jsonl")
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
    issues = validate_rows(rows, local_sources=args.local_sources)
    if issues:
        print("\n".join(issues))
        return 1
    print(f"OK: {len(rows)} source-use records; anchors, destinations and code regions resolve"
          + ("; local source hashes match" if args.local_sources else ""))
    print("Scope: record consistency only; teaching and scientific review remain separate.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

