from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "ingest" / "training_2025_materials.py"


def load_module():
    spec = importlib.util.spec_from_file_location("training_2025_materials", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def touch(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_inventory_counts_expected_training_file_types(tmp_path):
    training = tmp_path / "materials" / "2025年单细胞空间培训"
    touch(training / "空间分析内容.pdf")
    touch(training / "第一课" / "第一课.mp4")
    touch(training / "第一课" / "scanpy_multi.py")
    touch(training / "第一课" / "RCTD.r")
    touch(training / "参考文献" / "demo.ipynb", "{}")
    touch(training / "参考文献" / "table.csv", "a,b\n1,2\n")
    touch(training / "第三课" / "slides.pptx", "ppt")
    touch(training / "参考文献" / "run.sh", "echo ok\n")

    ingest = load_module()
    inventory = ingest.scan_inventory(training, tmp_path)

    assert inventory["counts"] == {
        ".csv": 1,
        ".ipynb": 1,
        ".mp4": 1,
        ".pdf": 1,
        ".pptx": 1,
        ".py": 1,
        ".r": 1,
        ".sh": 1,
    }
    assert inventory["pdf_count"] == 1
    assert inventory["video_count"] == 1
    assert inventory["code_count"] == 6


def test_video_move_plan_preserves_course_subdirectories(tmp_path):
    training = tmp_path / "materials" / "2025年单细胞空间培训"
    video = training / "第一课：基础分析" / "第一课：基础分析.mp4"
    touch(video, "video")

    ingest = load_module()
    plan = ingest.build_video_plan(training, tmp_path / "media" / "videos" / "2025年单细胞空间培训", tmp_path)

    assert len(plan) == 1
    assert plan[0]["course"] == "第一课：基础分析"
    assert plan[0]["new_path"].endswith("media/videos/2025年单细胞空间培训/第一课：基础分析/第一课：基础分析.mp4")


def test_mineru_run_record_never_contains_token_value(tmp_path):
    ingest = load_module()
    pdf = tmp_path / "demo.pdf"
    out = tmp_path / "out"
    secret = "SECRET_MINERU_TOKEN_SHOULD_NOT_APPEAR"

    record = ingest.make_mineru_run_record(
        pdf_path=pdf,
        output_dir=out,
        status="failed",
        token_value=secret,
        returncode=1,
        error="network timeout",
    )

    encoded = json.dumps(record, ensure_ascii=False)
    assert secret not in encoded
    assert record["token_present"] is True
    assert record["status"] == "failed"


def test_extract_markdown_info_identifies_methods_tasks_and_data_types():
    ingest = load_module()
    markdown = """# 空间注释与细胞通讯

## RCTD and cell2location

使用 Visium 数据、AnnData 对象和 SingleCellExperiment 参考数据运行 RCTD、
cell2location、Scanpy、Seurat，并通过 UMAP、QC、CNV 和 cell-cell communication
解释空间 niche。

![figure](images/a.png)

| method | purpose |
| --- | --- |
| RCTD | deconvolution |
"""

    info = ingest.extract_markdown_info(markdown, "lesson.md")

    assert info["title"] == "空间注释与细胞通讯"
    assert {"RCTD", "cell2location", "Scanpy", "Seurat"}.issubset(set(info["methods"]))
    assert {"spatial-transcriptomics", "single-cell"}.issubset(set(info["data_types"]))
    assert {"annotation", "communication", "cnv", "qc", "visualization"}.issubset(set(info["tasks"]))
    assert info["figure_count"] == 1
    assert info["table_count"] == 1


def test_classify_code_file_from_name_and_extension(tmp_path):
    ingest = load_module()
    path = tmp_path / "第八课" / "spatial.cnv.py"
    touch(path, "import scanpy as sc\n")

    record = ingest.classify_code_file(path, tmp_path)

    assert record["language"] == "python"
    assert record["purpose"] == "cnv"
    assert record["framework"] == "scanpy"


def test_failure_reason_classifier_detects_quota_and_invalid_request():
    ingest = load_module()

    assert ingest.classify_mineru_failure_text("quota exceeded for today") == "quota_or_limit"
    assert ingest.classify_mineru_failure_text("Invalid request parameters") == "invalid_request_parameters"
    assert ingest.classify_mineru_failure_text("Unsupported file type") == "unsupported_file_type"
    assert ingest.classify_mineru_failure_text("[WinError 3] 系统找不到指定的路径") == "windows_path_error"


def test_build_retry_plan_keeps_only_failed_items_and_no_token(tmp_path):
    ingest = load_module()
    pdf_manifest = {
        "items": [
            {"source_path": "a.pdf", "source_relative_path": "a.pdf", "status": "converted", "size_bytes": 1},
            {
                "source_path": "b.pdf",
                "source_relative_path": "b.pdf",
                "status": "failed",
                "size_bytes": 10,
                "reason": "Invalid request parameters",
            },
        ]
    }
    runs = [
        {
            "pdf_path": "b.pdf",
            "status": "failed",
            "stderr_tail": "Invalid request parameters SECRET_TOKEN",
        }
    ]

    plan = ingest.build_retry_plan(pdf_manifest, runs, token_value="SECRET_TOKEN")
    encoded = json.dumps(plan, ensure_ascii=False)

    assert plan["failed_count"] == 1
    assert plan["items"][0]["source_path"] == "b.pdf"
    assert plan["items"][0]["failure_class"] == "invalid_request_parameters"
    assert "SECRET_TOKEN" not in encoded


def test_select_pdf_records_can_filter_failed_items_by_size():
    ingest = load_module()
    records = [
        {"source_path": "converted.pdf", "source_relative_path": "converted.pdf", "title_hint": "", "status": "converted", "size_bytes": 1},
        {"source_path": "small.pdf", "source_relative_path": "small.pdf", "title_hint": "", "status": "failed", "size_bytes": 5 * 1024 * 1024},
        {"source_path": "large.pdf", "source_relative_path": "large.pdf", "title_hint": "", "status": "failed", "size_bytes": 15 * 1024 * 1024},
    ]

    selected = ingest.select_pdf_records(records, [], None, failed_only=True, max_mb=10)

    assert [record["source_path"] for record in selected] == ["small.pdf"]


def test_staged_pdf_input_always_uses_short_ascii_copy(tmp_path):
    ingest = load_module()
    ingest.STAGING_ROOT = tmp_path / "staging"
    pdf = tmp_path / "材料" / "很长的中文论文标题.pdf"
    touch(pdf, "%PDF")
    record = {"index": 7, "source_relative_path": "材料/很长的中文论文标题.pdf"}

    staged = ingest.staged_pdf_input(pdf, record)

    assert staged.parent == ingest.STAGING_ROOT
    assert staged.name.startswith("007_")
    assert staged.suffix == ".pdf"
    assert staged.read_text(encoding="utf-8") == "%PDF"
