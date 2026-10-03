"""Record provenance for the single reviewed core Visium QC figure.

This records one selected existing image, never copies an output directory.
Run only after inspecting that image and its successful case manifest.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    source = ROOT / "outputs/core_validation/visium_python/spatial_qc.png"
    selected = ROOT / "book/assets/figures/core-visium-spatial-qc.png"
    manifest_path = ROOT / "outputs/core_validation/visium_python/validation_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["status"] != "passed" or not all(manifest["checks"].values()):
        raise ValueError("Figure source case has not passed")
    if source.read_bytes() != selected.read_bytes():
        raise ValueError("Selected figure differs from reviewed local-run output")
    actual = manifest["command"]
    command = []
    for item in actual:
        path = Path(item)
        command.append(path.relative_to(ROOT).as_posix() if path.is_absolute() and path.is_relative_to(ROOT) else item)
    record = {
        "figure_source_label": "local-run output",
        "asset": selected.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(selected.read_bytes()).hexdigest(),
        "bytes": selected.stat().st_size,
        "source": source.relative_to(ROOT).as_posix(),
        "case_id": manifest["case_id"], "validated_date": "2026-10-03",
        "command_relative_to_repository_root": command,
        "environment": manifest["environment"], "parameters": manifest["parameters"],
        "code_sha256": manifest["script_sha256"], "helper_sha256": manifest["helper_sha256"],
        "input_manifest_sha256": manifest["source_manifest_sha256"],
        "public_validation_record": "book/assets/code/core/validation_record.json",
        "source_data": "OSTA.data Visium_HumanBreast_Janesick; GEO GSM7782699; OSF 5n4q3; Janesick et al. 2023",
        "data_license": "Original OSF LICENSE.txt states 10x CC BY and attribution; no raw image directory mirrored",
        "code_license": "SCST original adapted code; repository MIT boundary",
        "prose_license": "Repository CC BY-NC 4.0 boundary",
        "meaning": "Spot log10(total_counts+1) over low-resolution tissue image; input geometry/QC illustration",
        "limitations": manifest["limitations"],
        "visual_review": "Reviewed displayed image on 2026-10-03; this review is not pathological validation",
    }
    selected.with_suffix(".provenance.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("OK: selected Visium figure matches its source and has recorded command/hash/license/boundary.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
