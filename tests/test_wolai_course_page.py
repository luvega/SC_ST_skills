from __future__ import annotations

import gzip
import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "ingest" / "wolai_course_page.py"


def load_module():
    spec = importlib.util.spec_from_file_location("wolai_course_page", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def block(block_id: str, block_type: str, title=None, sub_nodes=None, parent_id: str = "root", **attrs):
    attributes = dict(attrs)
    if title is not None:
        attributes["title"] = title
    return {
        "role": "read",
        "value": {
            "id": block_id,
            "type": block_type,
            "parent_id": parent_id,
            "sub_nodes": sub_nodes or [],
            "attributes": attributes,
            "setting": {},
        },
    }


def envelope(blocks: dict, position=None) -> dict:
    return {
        "code": 1000,
        "data": {
            "block": blocks,
            "position": position or {"stack": []},
            "database_views": {},
            "database_tables": {},
        },
        "message": "",
    }


def sample_blocks() -> dict:
    return {
        "root": block(
            "root",
            "page",
            [["改版课程内容"]],
            ["h1", "text1", "list1", "enum1", "quote1", "code1", "img1", "child"],
            parent_id="workspace",
        ),
        "h1": block("h1", "midHeader", [["课程一 QC"]]),
        "text1": block(
            "text1",
            "text",
            [
                ["使用 Seurat 对象检查 "],
                ["NormalizeData", [["Link", "https://satijalab.org/seurat/reference/normalizedata"]]],
                ["。"],
            ],
        ),
        "list1": block("list1", "bullList", [["保留 raw counts"]]),
        "enum1": block("enum1", "enumList", [["记录 sample metadata"]]),
        "quote1": block("quote1", "quote", [["课程文本是解释锚点，不是本地验证证据。"]]),
        "code1": block(
            "code1",
            "code",
            [["obj <- NormalizeData(obj)"]],
            language=[["r"]],
        ),
        "img1": block(
            "img1",
            "image",
            [["QC screenshot"]],
            source=[["https://cdn.wostatic.cn/demo/qc.png"]],
            width=[[640]],
            height=[[480]],
        ),
        "child": block("child", "page", [["课程二注释"]], [], parent_id="root"),
    }


def test_gzip_json_decode_and_api_envelope_parsing():
    ingest = load_module()
    payload = envelope({"root": sample_blocks()["root"]}, position={"stack": [{"id": "cursor"}]})
    raw = gzip.compress(json.dumps(payload).encode("utf-8"))

    decoded = ingest.decode_json_response(raw, {"Content-Encoding": "gzip"})
    chunk = ingest.parse_page_chunks_payload(decoded)

    assert chunk["blocks"]["root"]["value"]["type"] == "page"
    assert chunk["position"] == {"stack": [{"id": "cursor"}]}
    assert chunk["has_more"] is True


def test_position_pagination_merge_dedupes_blocks():
    ingest = load_module()
    first = envelope(
        {
            "root": sample_blocks()["root"],
            "text1": sample_blocks()["text1"],
        },
        position={"stack": [{"id": "next"}]},
    )
    second = envelope(
        {
            "text1": sample_blocks()["text1"],
            "child": sample_blocks()["child"],
        },
        position={"stack": []},
    )

    merged = ingest.merge_chunk_payloads([first, second])

    assert list(merged["blocks"]) == ["root", "text1", "child"]
    assert merged["page_count"] == 1
    assert merged["block_count"] == 3
    assert merged["type_counts"] == {"page": 2, "text": 1}


def test_page_bfs_recursion_ignores_parent_and_self_cycles():
    ingest = load_module()
    child_page = block("child", "page", [["课程二注释"]], ["child_text", "root"], parent_id="root")
    fixtures = {
        "root": envelope({"root": sample_blocks()["root"], "child": child_page}),
        "child": envelope(
            {
                "child": child_page,
                "child_text": block("child_text", "text", [["SingleR marker 注释"]], parent_id="child"),
                "parent": block("parent", "page", [["旧父页"]], [], parent_id="workspace"),
            }
        ),
    }
    calls: list[str] = []

    def fetch_page(page_id: str, position=None):
        calls.append(page_id)
        return fixtures[page_id]

    tree = ingest.fetch_page_tree("root", fetch_page)

    assert calls == ["root", "child"]
    assert set(tree["pages"]) == {"root", "child"}
    assert "parent" not in tree["pages"]


def test_markdown_conversion_covers_rich_text_blocks_and_image_metadata():
    ingest = load_module()
    markdown, images = ingest.page_markdown(
        "root",
        sample_blocks(),
        page_paths={"child": "pages/child.md"},
    )

    assert markdown.startswith("# 改版课程内容")
    assert "## 课程一 QC" in markdown
    assert "[NormalizeData](https://satijalab.org/seurat/reference/normalizedata)" in markdown
    assert "- 保留 raw counts" in markdown
    assert "1. 记录 sample metadata" in markdown
    assert "> 课程文本是解释锚点，不是本地验证证据。" in markdown
    assert "```r\nobj <- NormalizeData(obj)\n```" in markdown
    assert "[课程二注释](pages/child.md)" in markdown
    assert "Image metadata" in markdown
    assert images == [
        {
            "block_id": "img1",
            "page_id": "root",
            "source": "https://cdn.wostatic.cn/demo/qc.png",
            "caption": "QC screenshot",
            "width": "640",
            "height": "480",
            "mirror_status": "not_mirrored",
        }
    ]


def test_course_title_to_scio_module_mapping():
    ingest = load_module()

    assert ingest.classify_course_module("预备课｜构建可复现分析环境") == {
        "course_module": "reproducible-environment",
        "course_coverage": "directly_covered",
    }
    assert ingest.classify_course_module("课程五 Pathways/Programs")["course_module"] == "gene-set-scoring"
    assert ingest.classify_course_module("Seurat/Scanpy 自查表")["course_module"] == "post-count-qc"
    assert ingest.module_coverage_rows()["fastq-to-count"]["course_coverage"] == "not_directly_covered"
    assert ingest.module_coverage_rows()["spatial-niche-domain"]["course_coverage"] == "not_directly_covered"


def test_catalog_generation_writes_expected_layers_and_links(tmp_path):
    ingest = load_module()
    project = tmp_path / "project"
    for rel in [
        "materials/markdown/_index.md",
        "knowledge/sources/_index.md",
        "knowledge/methods/_index.md",
        "patterns/_index.md",
        "flashcards/_index.md",
        "references/_index.md",
        "log.md",
    ]:
        target = project / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "# Index\n\n| File | Type | One-line Description | Source Files | External References |\n|:---|:---|:---|:---|:---|\n",
            encoding="utf-8",
        )

    tree = {
        "root_page_id": "root",
        "source_url": "https://www.wolai.com/jarning/root",
        "pages": {"root": sample_blocks()},
        "page_order": ["root"],
        "page_stats": {
            "root": {
                "page_count": 1,
                "block_count": len(sample_blocks()),
                "type_counts": {"page": 2, "text": 1},
            }
        },
    }

    result = ingest.write_catalog(
        tree,
        project_root=project,
        source_url="https://www.wolai.com/jarning/root",
        page_id="root",
        html_metadata={"title": "改版课程内容", "description": "预备课"},
        today_value="2026-06-22",
    )

    assert result["page_count"] == 1
    assert (project / "materials/raw/wolai_course/root/page_tree.json").exists()
    assert (project / "materials/markdown/wolai_course/root/pages/root.md").exists()
    assert (project / "references/wolai_course_manifest.csv").exists()
    summary = (project / "knowledge/sources/Wolai_revised_SC00_course.md").read_text(encoding="utf-8")
    method_map = (project / "knowledge/methods/wolai_revised_course_method_map.md").read_text(encoding="utf-8")
    patterns = (project / "patterns/bioinform_code_logic_text_enriched_patterns.md").read_text(encoding="utf-8")
    cards = (project / "flashcards/wolai_course_seed_cards.tsv").read_text(encoding="utf-8")
    markdown_index = (project / "materials/markdown/wolai_course/root/_index.md").read_text(encoding="utf-8")

    assert "title: Wolai 改版 SC00 课程来源层" in summary
    assert "网页课程文本只作为解释层" in summary
    assert "course_coverage: `not_directly_covered`" in method_map
    assert "课程解释锚点" in patterns
    assert "wolai-course" in cards
    assert "[pages/root.md](pages/root.md)" in markdown_index
    assert "wolai_course/root/_index.md" in (project / "materials/markdown/_index.md").read_text(encoding="utf-8")
