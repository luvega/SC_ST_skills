"""Regeneration must never overwrite a manually expanded textbook chapter."""
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/book/restructure_book_20261003.py"


def test_retired_replace_flag_fails_before_any_source_access():
    body = ROOT / "book/chapters/06-normalization-feature-selection/正文.md"
    before = hashlib.sha256(body.read_bytes()).hexdigest()
    result = subprocess.run([sys.executable, str(SCRIPT), "--write", "--replace-active"],
                            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert result.returncode == 2
    assert "--replace-active is retired" in result.stderr
    assert hashlib.sha256(body.read_bytes()).hexdigest() == before


def test_preview_destination_cannot_be_the_book_or_output_root():
    spec = importlib.util.spec_from_file_location("migration_preview", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for directory in [ROOT, ROOT / "book", ROOT / "outputs"]:
        try:
            module.preview_root(directory)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Unsafe migration write target accepted: {directory}")
    assert module.preview_root(ROOT / "outputs/test-preview") == (ROOT / "outputs/test-preview").resolve()
