"""Source-use ledger failure checks: false links and silently changed sources."""
import hashlib
from scripts.book.validate_teaching_coverage import validate_rows


def entry(tmp_path):
    (tmp_path / "chapter.md").write_text("# Chapter\n## Topic {#topic}\n", encoding="utf-8")
    (tmp_path / "source.md").write_text("original source\n", encoding="utf-8")
    value = hashlib.sha256(b"original source\n").hexdigest()
    return {"coverage_id": "ch06-test", "knowledge_point": "normalization",
        "teaching_question": "why scale", "source_id": "test", "source_role": "original",
        "source_version": "1", "source_path": "source.md", "source_file_sha256":
            hashlib.sha256((tmp_path / "source.md").read_bytes()).hexdigest(),
        "source_fragment": {"line_start": 1, "line_end": 1, "sha256_utf8_lf": value},
        "body_path": "chapter.md", "body_anchor": "topic", "adoption": "正文展开",
        "treatment_reason": "explain", "statement_review": "pending"}


def test_changed_source_cannot_keep_old_coverage_record(tmp_path):
    row = entry(tmp_path)
    assert validate_rows([row], tmp_path, True) == []
    (tmp_path / "source.md").write_text("changed source\n", encoding="utf-8")
    issues = validate_rows([row], tmp_path, True)
    assert any("source file changed" in item for item in issues)
    assert any("source fragment changed" in item for item in issues)


def test_record_cannot_point_to_nonexistent_prose(tmp_path):
    row = entry(tmp_path)
    row["body_anchor"] = "missing"
    assert any("missing body anchor" in item for item in validate_rows([row], tmp_path))


def test_merged_and_omitted_material_requires_trace(tmp_path):
    row = entry(tmp_path)
    row["adoption"] = "重复合并"
    assert any("needs destination" in item for item in validate_rows([row], tmp_path))
    row["adoption"] = "不采用"
    row["treatment_reason"] = ""
    assert any("missing treatment_reason" in item for item in validate_rows([row], tmp_path))


def test_number_and_anchor_preserve_contract_heading():
    from scripts.book.validate_book_structure import missing_required_sections
    text = "## 10. 实例数据与代码 {#code}\n## 结果解释边界 {#limits}\n"
    assert missing_required_sections(text, ["实例数据与代码", "结果解释边界"]) == []
    assert missing_required_sections(text + "## 可晋级素材说明\n", ["可晋级素材"]) == ["可晋级素材"]

