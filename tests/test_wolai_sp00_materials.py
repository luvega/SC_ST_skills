from __future__ import annotations

import importlib.util
import gzip
import json
import sys
import urllib.error
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "ingest" / "wolai_sp00_materials.py"


def load_module():
    spec = importlib.util.spec_from_file_location("wolai_sp00_materials", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def sample_chunk_payload() -> dict:
    return {
        "code": 1000,
        "data": {
            "block": {
                "root": {
                    "role": "read",
                    "value": {
                        "id": "root",
                        "type": "page",
                        "parent_id": "workspace",
                        "sub_nodes": ["lesson1", "intro", "file1", "bookmark1"],
                        "attributes": {"title": [["课程公告"]]},
                        "setting": {},
                    },
                },
                "lesson1": {
                    "role": "read",
                    "active": True,
                    "value": {
                        "id": "lesson1",
                        "type": "page",
                        "parent_id": "root",
                        "sub_nodes": ["lesson_text"],
                        "attributes": {"title": [["果子SP00空间转录组-第1次课-空间生态位的鉴定"]]},
                        "setting": {},
                    },
                },
                "intro": {
                    "role": "read",
                    "value": {
                        "id": "intro",
                        "type": "text",
                        "parent_id": "root",
                        "sub_nodes": [],
                        "attributes": {
                            "title": [
                                ["这里是课程配套的数据和代码，学习起来。\n链接: "],
                                [
                                    "https://pan.baidu.com/s/abc?pwd=GZNH",
                                    [["Link", "https://pan.baidu.com/s/abc?pwd=GZNH"]],
                                ],
                                [" 提取码: GZNH"],
                            ]
                        },
                        "setting": {},
                    },
                },
                "file1": {
                    "role": "read",
                    "value": {
                        "id": "file1",
                        "type": "file",
                        "parent_id": "root",
                        "sub_nodes": [],
                        "attributes": {
                            "bucket": [["wolai-secure-bigfile"]],
                            "alias": [["paper.pdf"]],
                            "file": [["static/demo/paper.pdf"]],
                            "size": [[123]],
                            "title": [[""]],
                        },
                        "setting": {},
                    },
                },
                "bookmark1": {
                    "role": "read",
                    "value": {
                        "id": "bookmark1",
                        "type": "bookmark",
                        "parent_id": "root",
                        "sub_nodes": [],
                        "attributes": {
                            "source": "https://example.org/paper",
                            "rich_media": [{"title": "Example paper"}],
                            "title": [[""]],
                        },
                        "setting": {},
                    },
                },
            },
            "position": {"stack": []},
            "database_views": {},
            "database_tables": {},
        },
        "message": "",
    }


def test_rich_text_to_markdown_preserves_links_and_text():
    ingest = load_module()
    title = [
        ["这里是课程配套的数据和代码，学习起来。\n链接: "],
        ["https://pan.baidu.com/s/abc?pwd=GZNH", [["Link", "https://pan.baidu.com/s/abc?pwd=GZNH"]]],
        [" 提取码: GZNH"],
    ]

    markdown = ingest.rich_text_to_markdown(title)

    assert "这里是课程配套的数据和代码" in markdown
    assert "[https://pan.baidu.com/s/abc?pwd=GZNH](https://pan.baidu.com/s/abc?pwd=GZNH)" in markdown
    assert "提取码: GZNH" in markdown


def test_page_snapshot_preserves_subpage_order_attachments_and_links():
    ingest = load_module()

    snapshot = ingest.page_snapshot_from_chunk(
        "root",
        "https://www.wolai.com/gzdlab/root",
        sample_chunk_payload(),
    )

    assert snapshot["title"] == "课程公告"
    assert snapshot["child_page_ids"] == ["lesson1"]
    assert snapshot["child_pages"][0]["title"] == "果子SP00空间转录组-第1次课-空间生态位的鉴定"
    assert snapshot["attachments"] == [
        {
            "block_id": "file1",
            "bucket": "wolai-secure-bigfile",
            "object_path": "static/demo/paper.pdf",
            "alias": "paper.pdf",
            "size_bytes": 123,
            "page_id": "root",
            "download_status": "pending",
            "local_raw_path": "",
            "sha256": "",
        }
    ]
    assert {"text": "https://pan.baidu.com/s/abc?pwd=GZNH", "href": "https://pan.baidu.com/s/abc?pwd=GZNH"} in snapshot["links"]
    assert {"text": "Example paper", "href": "https://example.org/paper"} in snapshot["links"]


def test_page_markdown_includes_child_page_links_and_attachment_reference():
    ingest = load_module()
    snapshot = ingest.page_snapshot_from_chunk("root", "https://www.wolai.com/gzdlab/root", sample_chunk_payload())

    markdown = ingest.page_markdown(snapshot, {"lesson1": "pages/lesson1.md"})

    assert markdown.startswith("# 课程公告")
    assert "[果子SP00空间转录组-第1次课-空间生态位的鉴定](pages/lesson1.md)" in markdown
    assert "paper.pdf" in markdown
    assert "https://example.org/paper" in markdown


def test_signed_display_form_fields_do_not_include_temporary_urls_or_secrets():
    ingest = load_module()
    attachment = {
        "block_id": "file1",
        "bucket": "wolai-secure-bigfile",
        "object_path": "static/demo/paper.pdf",
        "alias": "paper.pdf",
    }

    fields = ingest.signed_display_form_fields(attachment)
    encoded = json.dumps(fields, ensure_ascii=False)

    assert fields == {
        "filename": "static/demo/paper.pdf",
        "bucket": "wolai-secure-bigfile",
        "blockId": "file1",
    }
    assert "auth_key" not in encoded
    assert "BDUSS" not in encoded


def test_parse_baidu_share_metadata_extracts_share_identity_and_code():
    ingest = load_module()
    html = """
    <html><head><title>百度网盘 请输入提取码</title></head>
    <script>
    locals.mset({"csrf":"csrf-token","share_uk":"772625660","shareid":17789261148,"loginstate":0});
    </script></html>
    """

    meta = ingest.parse_baidu_share_metadata(
        html,
        "https://pan.baidu.com/s/15a2a9SMsOggqXTz3B87skw?pwd=GZNH",
    )

    assert meta["share_url"].endswith("?pwd=GZNH")
    assert meta["access_code"] == "GZNH"
    assert meta["share_uk"] == "772625660"
    assert meta["shareid"] == "17789261148"
    assert meta["requires_login"] is True


def test_decode_http_body_handles_gzip_payloads():
    ingest = load_module()
    raw = gzip.compress('{"code":1000,"message":""}'.encode("utf-8"))

    decoded = ingest.decode_http_body(raw, "gzip")

    assert decoded == '{"code":1000,"message":""}'


def test_call_with_retries_retries_transient_url_errors():
    ingest = load_module()
    attempts = {"count": 0}

    def flaky():
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise urllib.error.URLError("transient")
        return "ok"

    assert ingest.call_with_retries(flaky, attempts=2, delay_seconds=0) == "ok"
    assert attempts["count"] == 2


def test_run_command_with_timeout_reports_timeout():
    ingest = load_module()

    result = ingest.run_command_with_timeout(
        [sys.executable, "-c", "import time; time.sleep(2)"],
        timeout_seconds=0.2,
    )

    assert result["status"] == "failed-timeout"


def test_convert_one_material_skips_pdf_markitdown_by_default(tmp_path):
    ingest = load_module()
    pdf = tmp_path / "paper.pdf"
    pdf.write_bytes(b"%PDF")
    ingest.run_mineru_pdf = lambda path, output_dir: {"status": "skipped", "reason": "test"}

    record = ingest.convert_one_material(pdf, tmp_path / "converted", pdf_markitdown=False)

    assert record["conversion_status"] == "blocked-pdf-fallback-disabled"
    assert record["converter"] == "MinerU"
    assert record["mineru_status"]["reason"] == "test"


def test_convert_one_material_handles_json_without_markitdown(tmp_path):
    ingest = load_module()
    source = tmp_path / "页面.json"
    source.write_text('{"title":"空间转录组","items":["中文"]}', encoding="utf-8")

    record = ingest.convert_one_material(source, tmp_path / "converted")

    assert record["conversion_status"] == "converted"
    assert record["converter"] == "json-direct"
    assert Path(record["local_markdown_path"]).exists()


def test_normalize_markdown_links_makes_root_and_protocol_relative_links_external():
    ingest = load_module()
    markdown = "[duty](/disk/duty/) [privacy](//yun.baidu.com/disk/privacy)"

    normalized = ingest.normalize_markdown_links(markdown, "https://pan.baidu.com/s/demo")

    assert "[duty](https://pan.baidu.com/disk/duty/)" in normalized
    assert "[privacy](https://yun.baidu.com/disk/privacy)" in normalized


def test_source_manifest_rows_and_summary_have_required_frontmatter():
    ingest = load_module()
    snapshot = ingest.page_snapshot_from_chunk("root", "https://www.wolai.com/gzdlab/root", sample_chunk_payload())
    manifest_rows = ingest.build_source_manifest_rows([snapshot], snapshot["attachments"], [])

    assert manifest_rows[0]["source_id"] == "root"
    assert set(
        [
            "source_id",
            "source_url",
            "source_kind",
            "title",
            "parent_id",
            "local_raw_path",
            "local_markdown_path",
            "download_status",
            "conversion_status",
            "size_bytes",
            "sha256",
            "claims",
            "relations",
        ]
    ).issubset(manifest_rows[0])

    summary = ingest.build_source_summary_markdown(
        snapshots=[snapshot],
        source_count=1,
        attachment_count=1,
        baidu_status="blocked-missing-cookie",
        today_value="2026-06-22",
    )

    for field in [
        "title:",
        "created:",
        "type:",
        "status:",
        "topics:",
        "source_files:",
        "related:",
        "wiki_role:",
        "source_count:",
        "last_reviewed:",
        "claims:",
        "relations:",
    ]:
        assert field in summary
    assert "尚未作为本地可复现实例运行" in summary
