"""Export source facts for publication without third-party code or prose excerpts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path("materials/markdown/code_library/code_units.jsonl")
TARGET = Path("materials/markdown/code_library/public_code_units.jsonl")
# Explicit allowlists prevent new extractor context fields from leaking into a release.
FIELDS = {
    "unit_id", "canonical_unit_id", "source_id", "source_family", "source_path", "source_title",
    "source_version", "source_role", "source_encoding", "source_byte_sha256",
    "language", "purpose", "framework", "module", "local_code_path", "line_count",
    "status", "validation_status", "tasks", "input_object", "platform", "dependencies",
    "chapter_ids", "content_hash", "publication_status", "kind", "case_id",
    "validation_manifest", "tested_input_manifest", "tested_input_manifest_sha256",
    "tested_helper_path", "tested_helper_sha256",
}
ORIGIN_FIELDS = {"source_id", "source_family", "source_path", "source_title", "source_version", "source_role"}
PATH_FIELDS = {"source_path", "local_code_path", "validation_manifest", "tested_input_manifest", "tested_helper_path"}
PUBLIC_SOURCE_HOSTS = {"bioconductor.org", "lmweber.org", "www.sc-best-practices.org"}


def public_fields(row: dict, fields: set[str]) -> dict:
    return {key: value for key, value in row.items() if key in fields
            and (key not in PATH_FIELDS or isinstance(value, str) and ":" not in value
                 and not PureWindowsPath(value).anchor and ".." not in PureWindowsPath(value).parts)}


def public_source_url(value: object) -> str | None:
    if not isinstance(value, str) or any(not char.isprintable() or char.isspace() or char in "<>\\()?"
                                        for char in value):
        return None
    try:
        parsed = urlsplit(value)
    except ValueError:
        return None
    if parsed.scheme == "https" and parsed.netloc.lower() in PUBLIC_SOURCE_HOSTS:
        return value
    return None


def public_row(row: dict) -> dict:
    out = public_fields(row, FIELDS)
    out["source_origins"] = []
    for origin in row.get("source_origins", []):
        reference = public_fields(origin, ORIGIN_FIELDS)
        if url := public_source_url(origin.get("source_url")):
            reference["source_url"] = url
        out["source_origins"].append(reference)
    out["index_scope"] = "public-metadata"
    out["source_payload_distributed"] = bool(out.get("local_code_path")) and (
        row.get("publication_status") == "scst-selected-script"
    )
    if out["source_payload_distributed"]:
        out["historical_validation_record"] = "examples/core/validation_record.json"
    return out


def export_index(root: Path = ROOT, check: bool = False) -> dict:
    root = Path(root).resolve()
    source, target = root / SOURCE, root / TARGET
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [row["unit_id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate code IDs in complete local index")
    exported = [public_row(row) for row in rows]
    text = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in exported)
    if check:
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            raise ValueError("Public metadata index does not match the complete local index")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
    return {"records": len(rows), "selected_scripts": sum(r["source_payload_distributed"] for r in exported),
            "path": str(target), "mode": "check" if check else "export"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(export_index(args.root, args.check), ensure_ascii=False))
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
