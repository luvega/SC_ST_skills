"""Preserve byte-exact local snapshots before restructuring the SCST book."""
from __future__ import annotations
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "outputs/maintenance/restructure_20261003"

def snapshot() -> dict:
    DEST.mkdir(parents=True, exist_ok=True)
    manifest_path = DEST / "snapshot_manifest.json"
    if manifest_path.exists():
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = []
    selections = [ROOT / "book", ROOT / "scst", ROOT / "references", ROOT / "knowledge", ROOT / "patterns", ROOT / "examples", ROOT / "scripts", ROOT / "tests", ROOT / "AGENTS.md", ROOT / "README.md", ROOT / "log.md"]
    for src in selections:
        files = sorted(src.rglob("*")) if src.is_dir() else [src]
        for path in files:
            if not path.is_file() or any(p in {"_book", ".quarto", "__pycache__"} for p in path.parts):
                continue
            rel = path.relative_to(ROOT)
            target = DEST / "repository" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            rows.append({"path": rel.as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size})
    external = Path("E:/WorkBuddy/SC00_2026")
    raw = ROOT / "materials/raw/workbuddy_sc00_2026"
    raw.mkdir(parents=True, exist_ok=True)
    external_rows = []
    for path in sorted(external.rglob("*")):
        if not path.is_file() or ".workbuddy" in path.relative_to(external).parts:
            continue
        rel = path.relative_to(external)
        target = raw / rel
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Immutable snapshot conflict: {target}")
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
        external_rows.append({"path": rel.as_posix(), "sha256": digest, "bytes": path.stat().st_size})
    result = {"date": "2026-10-03", "repository": rows, "external_root": str(external), "raw_snapshot": str(raw), "external_files": external_rows}
    manifest_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (raw / "snapshot_manifest.json").write_text(json.dumps({"date": "2026-10-03", "source_root": str(external), "files": external_rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result

if __name__ == "__main__":
    data = snapshot()
    print(json.dumps({"snapshot": str(DEST), "repository_files": len(data["repository"]), "source_files": len(data["external_files"])}, ensure_ascii=False))
