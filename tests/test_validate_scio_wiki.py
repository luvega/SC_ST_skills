from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts" / "maintenance" / "validate_scio_wiki.py"


def load_validator():
    spec = importlib.util.spec_from_file_location("validate_scio_wiki", VALIDATOR_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_validate_links_skips_outputs_directory(tmp_path):
    validator = load_validator()
    validator.ROOT = tmp_path

    (tmp_path / "outputs" / "external").mkdir(parents=True)
    (tmp_path / "outputs" / "external" / "bad.md").write_text(
        "[broken](missing.md)\n", encoding="utf-8"
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "bad.md").write_text("[broken](missing.md)\n", encoding="utf-8")

    issues = validator.validate_links()

    assert issues == ["docs/bad.md: missing link target missing.md"]
