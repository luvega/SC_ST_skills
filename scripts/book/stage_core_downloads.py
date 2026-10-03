"""Stage only explicitly selected, small public core scripts for the book."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "examples/core/publication_manifest.json"
TARGET = ROOT / "book/assets/code/core"

def stage(check: bool = False) -> dict:
    definition = json.loads(MANIFEST.read_text(encoding="utf-8"))
    records = []
    for item in definition["files"]:
        value = item if isinstance(item, str) else item["path"]
        source = (ROOT / value).resolve()
        if not source.is_relative_to(ROOT / "examples/core") and not source.is_relative_to(ROOT / "environments"):
            raise ValueError(f"Unapproved source directory: {value}")
        if source.suffix.lower() not in {".r", ".py", ".md", ".json", ".toml", ".lock", ".txt", ".in", ".yml", ".yaml"}:
            raise ValueError(f"Not a source/configuration file: {value}")
        if source.stat().st_size > 2_000_000:
            raise ValueError(f"Public download is too large: {value}")
        target = TARGET / source.name
        if any(record["download_name"] == target.name for record in records):
            raise ValueError(f"Duplicate public download filename: {target.name}")
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if check:
            if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Book download differs from maintained source: {target.name}")
        else:
            TARGET.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        records.append({"source": value, "download_name": target.name, "sha256": digest, "bytes": source.stat().st_size})
    result = {"files": records, "source_urls": definition.get("source_urls", []), "scope": "authored adapted scripts and environment configuration; no raw datasets"}
    if not check:
        (TARGET / "download_manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with zipfile.ZipFile(TARGET / "core_scripts.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            for record in records:
                archive.write(TARGET / record["download_name"], record["download_name"])
            archive.write(TARGET / "download_manifest.json", "download_manifest.json")
            archive.write(ROOT / "LICENSE", "LICENSE.txt")
    else:
        with zipfile.ZipFile(TARGET / "core_scripts.zip") as archive:
            expected = {record["download_name"] for record in records} | {"download_manifest.json", "LICENSE.txt"}
            if set(archive.namelist()) != expected:
                raise ValueError("The public ZIP must contain only selected source files and provenance")
            if json.loads(archive.read("download_manifest.json")) != result or json.loads((TARGET / "download_manifest.json").read_text(encoding="utf-8")) != result:
                raise ValueError("Public download provenance differs from the maintained selection")
            for record in records:
                if hashlib.sha256(archive.read(record["download_name"])).hexdigest() != record["sha256"]:
                    raise ValueError(f"Public ZIP differs from maintained source: {record['download_name']}")
            if archive.read("LICENSE.txt") != (ROOT / "LICENSE").read_bytes():
                raise ValueError("Public ZIP license notice differs from repository")
    return result

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = stage(args.check)
    print(json.dumps({"downloads": len(result["files"]), "check": args.check}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
