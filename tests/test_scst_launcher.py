"""Exercise the skill directory link from an unrelated research project."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
ENTRY = Path("scripts/scst.py")


@pytest.fixture
def launcher(tmp_path):
    link = tmp_path / "技能目录" / "scst"
    link.parent.mkdir()
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(ROOT / "scst"), str(link))
    else:
        link.symlink_to(ROOT / "scst", target_is_directory=True)
    try:
        yield link / ENTRY
    finally:
        if sys.platform == "win32":
            link.rmdir()
        else:
            link.unlink()


def run(launcher, project, *args, check=True):
    return subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(launcher), *args],
        cwd=project, encoding="utf-8", capture_output=True, check=check,
    )


def test_linked_skill_uses_central_index_and_project_working_directory(launcher, tmp_path):
    project = tmp_path / "研究 项目"
    project.mkdir()
    query = run(launcher, project, "query", "--query", "scst-core-pseudobulk-r", "--json")
    row, = json.loads(query.stdout)["candidates"]
    assert row["unit_id"] == "scst-core-pseudobulk-r"
    assert Path(row["local_code_path"]).is_relative_to(ROOT)
    assert not list(project.iterdir())

    report = run(launcher, project, "plan", "--goal", "供体配对 pseudobulk", "--language", "R")
    result = json.loads(report.stdout)
    assert result["analysis_executed"] is False
    draft = Path(result["plan"])
    assert draft.parent == project.resolve() / "docs/analysis_plans"
    assert "供体配对 pseudobulk" in draft.read_text(encoding="utf-8")


def test_missing_index_keeps_recovery_message_and_creates_nothing(launcher, tmp_path):
    project = tmp_path / "unrelated"
    project.mkdir()
    error = run(launcher, project, "query", "--root", ".", "--query", "QC", check=False)
    assert error.returncode == 2
    assert "public_code_units.jsonl" in error.stderr and "恢复" in error.stderr
    assert not list(project.iterdir())


def test_detached_launcher_reports_missing_script(tmp_path):
    detached = tmp_path / "scst" / ENTRY
    detached.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / "scst" / ENTRY, detached)
    error = run(detached, tmp_path, "plan", "--goal", "质控", check=False)
    assert error.returncode == 2
    assert "create_analysis_plan.py" in error.stderr and "重新联接" in error.stderr
    assert not (tmp_path / "docs").exists()
