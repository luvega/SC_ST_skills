"""Protect source-only examples and provenance decisions from false promotion."""
import hashlib
import pytest
from scripts.book.build_calibration_coverage import build_rows
from scripts.validation.run_calibration_page_code import selected_blocks


def test_source_topic_blocks_are_not_executed_as_fixed_input():
    text = ("```r\n# validation_status: source-backed-not-run\nstop('not run')\n```\n"
            "```r\n# validation_status: smoke-tested-fixed-input\na <- 1\n```\n"
            "```python\n# validation_status: smoke-tested-fixed-input\na = 2\n```\n"
            "```r\n# validation_status: smoke-tested-fixed-input\nb <- a+1\n```\n")
    blocks = selected_blocks(text, "r")
    assert len(blocks) == 2 and "a <- 1" in blocks[0] and "b <- a+1" in blocks[1]
    assert all("stop(" not in block for block in blocks)


def test_no_fixed_input_block_cannot_be_reported_as_executed():
    with pytest.raises(ValueError, match="No fixed-input"):
        selected_blocks("```python\n# validation_status: source-backed\na = 1\n```\n", "python")


def test_language_routes_preserve_their_own_log_evidence(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from scripts.validation import run_calibration_page_code as runner

    def simulated_run(command, **kwargs):
        kwargs["stdout"].write(command[0]+" output\n")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(runner.subprocess, "run", simulated_run)
    records=[]
    for language, suffix in [("r", "R"), ("python", "py")]:
        records.append(runner.execute({"chapter":"10", "language":language, "blocks":1,
            "script":tmp_path/f"displayed_route.{suffix}", "command":[language]}))
    assert records[0]["log"] != records[1]["log"]
    assert records[0]["log"].read_text(encoding="utf-8") == "r output\n"
    assert records[1]["log"].read_text(encoding="utf-8") == "python output\n"


def definition(tmp_path):
    (tmp_path/"source.md").write_text("first\nsecond\n", encoding="utf-8")
    return {"chapter_id":"17", "body_path":"body.md", "source_aliases":{
        "checked-note":{"markdown_path":"source.md", "source_role":"authored-official-check",
                        "source_version":"checked 2026-10-03"}},
        "points":[{"source":"checked-note", "lines":[2,2], "point":"geometry",
                   "question":"which coordinate", "anchor":"geometry",
                   "action":"正文展开", "reason":"explicit units"}]}


def test_compiler_checks_source_span_and_keeps_secondary_identity(tmp_path):
    d = definition(tmp_path)
    row = build_rows(d, {}, tmp_path)[0]
    assert row["source_fragment"]["sha256_utf8_lf"] == hashlib.sha256(b"second\n").hexdigest()
    assert row["primary_evidence"] is False
    d["points"][0]["lines"] = [2,3]
    with pytest.raises(ValueError, match="Invalid source range"):
        build_rows(d, {}, tmp_path)


def test_material_merge_must_point_to_a_different_actual_record(tmp_path):
    d = definition(tmp_path)
    d["points"][0].update(action="重复合并", merged_into=["ch17-999"])
    with pytest.raises(ValueError, match="merge destination"):
        build_rows(d, {}, tmp_path)

    d["points"][0]["merged_into"] = ["ch17-001"]
    with pytest.raises(ValueError, match="merge destination"):
        build_rows(d, {}, tmp_path)


def test_rendered_download_cannot_hide_a_changed_zip_or_run_record(tmp_path, monkeypatch):
    import zipfile
    from scripts.book import validate_rendered_book as rendered
    monkeypatch.setattr(rendered, "ROOT", tmp_path)
    source=tmp_path/"examples/chapter17/visium.py"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"original code\n")
    maintained=tmp_path/"book/assets/code/ch17"
    maintained.mkdir(parents=True)
    (maintained/"validation-record.json").write_bytes(b'{"status":"passed"}\n')
    destination=tmp_path/"render/assets/code/ch17"
    destination.mkdir(parents=True)
    (destination/"visium.py").write_bytes(source.read_bytes())
    (destination/"validation-record.json").write_bytes((maintained/"validation-record.json").read_bytes())
    selected={"files":[{"source":"examples/chapter17/visium.py","target_name":"visium.py"}]}
    with zipfile.ZipFile(destination/"ch17_scripts.zip","w") as archive:
        archive.writestr("visium.py",b"changed code\n")
        archive.writestr("validation-record.json",b'{"status":"changed"}\n')
    issues=rendered.inspect_selected_downloads(tmp_path/"render","17",selected)
    assert any(x["error"].endswith("bundle-source-mismatch") for x in issues)
    assert any(x["error"].endswith("run-record-mismatch") for x in issues)
