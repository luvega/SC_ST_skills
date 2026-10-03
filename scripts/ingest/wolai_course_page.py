"""Ingest the final Wolai revised SC00 course page into the SCIO wiki.

The Wolai page is a source/explanation layer. Generated Markdown and method
maps can explain local G:/Bioinform code logic, but they do not validate that
any local code has been executed successfully.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import html
import json
import re
import sys
import urllib.error
import urllib.request
from collections import Counter, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Mapping


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_URL = "https://www.wolai.com/jarning/orKswgbfNbH4deAxcn43KW"
DEFAULT_PAGE_ID = "orKswgbfNbH4deAxcn43KW"
API_URL = "https://api.wolai.com/v1/pages/getPageChunks"
DEFAULT_LIMIT = 100

DIRECT_COVERAGE_MODULES = {
    "reproducible-environment",
    "post-count-qc",
    "annotation-integration",
    "grn-regulon",
    "gene-set-scoring",
    "spatial-communication",
    "trajectory-velocity",
    "visualization",
}
NOT_DIRECTLY_COVERED_MODULES = {
    "fastq-to-count",
    "spatial-deconvolution",
    "spatial-niche-domain",
    "downstream-statistics",
}
MODULE_ORDER = [
    "reproducible-environment",
    "fastq-to-count",
    "post-count-qc",
    "annotation-integration",
    "grn-regulon",
    "gene-set-scoring",
    "spatial-communication",
    "trajectory-velocity",
    "visualization",
    "spatial-deconvolution",
    "spatial-niche-domain",
    "downstream-statistics",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def rel(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def block_value(block_record: Mapping | None) -> dict:
    if not isinstance(block_record, Mapping):
        return {}
    value = block_record.get("value", block_record)
    return value if isinstance(value, dict) else {}


def block_type(block_record: Mapping | None) -> str:
    return str(block_value(block_record).get("type", ""))


def block_attrs(block_record: Mapping | None) -> dict:
    attrs = block_value(block_record).get("attributes", {})
    return attrs if isinstance(attrs, dict) else {}


def attr_scalar(attrs: Mapping, name: str, default: str = "") -> str:
    value = attrs.get(name, default)
    if isinstance(value, list):
        current = value
        while isinstance(current, list) and current:
            current = current[0]
        return "" if current is None else str(current)
    if value is None:
        return default
    return str(value)


def rich_text_to_markdown(rich_text: object) -> str:
    if rich_text is None:
        return ""
    if isinstance(rich_text, str):
        return rich_text
    if not isinstance(rich_text, list):
        return str(rich_text)

    pieces: list[str] = []
    for segment in rich_text:
        if not isinstance(segment, list):
            pieces.append(str(segment))
            continue
        text = "" if not segment else str(segment[0])
        marks = segment[1] if len(segment) > 1 and isinstance(segment[1], list) else []
        href = ""
        for mark in marks:
            if isinstance(mark, list) and mark and mark[0] == "Link" and len(mark) > 1:
                href_value = mark[1]
                if isinstance(href_value, dict):
                    href = str(href_value.get("url") or href_value.get("href") or "")
                else:
                    href = str(href_value)
                break
        if href and text:
            pieces.append(f"[{text}]({href})")
        else:
            pieces.append(text)
    return "".join(pieces).strip()


def block_title(block_record: Mapping | None) -> str:
    return rich_text_to_markdown(block_attrs(block_record).get("title", ""))


def decode_json_response(raw: bytes, headers: Mapping[str, str]) -> dict:
    encoding = ""
    for key, value in headers.items():
        if key.lower() == "content-encoding":
            encoding = str(value).lower()
            break
    if "gzip" in encoding:
        try:
            raw = gzip.decompress(raw)
        except OSError:
            pass
    return json.loads(raw.decode("utf-8"))


def parse_page_chunks_payload(payload: Mapping) -> dict:
    code = payload.get("code")
    if code not in (None, 1000):
        message = payload.get("message") or payload.get("error") or "Wolai API request failed"
        raise RuntimeError(f"blocked: Wolai API returned code={code}: {message}")
    data = payload.get("data", payload)
    if not isinstance(data, Mapping):
        raise RuntimeError("blocked: Wolai API response has no data object")
    blocks = data.get("block") or data.get("blocks") or {}
    if not isinstance(blocks, Mapping):
        raise RuntimeError("blocked: Wolai API response has no block map")
    position = data.get("position") or {"stack": []}
    has_more = bool(isinstance(position, Mapping) and position.get("stack"))
    return {"blocks": dict(blocks), "position": position, "has_more": has_more}


def merge_chunk_payloads(payloads: Iterable[Mapping]) -> dict:
    merged_blocks: dict[str, dict] = {}
    last_position: object = {"stack": []}
    has_more = False
    for payload in payloads:
        chunk = parse_page_chunks_payload(payload)
        for block_id, block_record in chunk["blocks"].items():
            if block_id not in merged_blocks:
                merged_blocks[str(block_id)] = block_record
        last_position = chunk["position"]
        has_more = chunk["has_more"]
    type_counts = Counter(block_type(block) for block in merged_blocks.values() if block_type(block))
    return {
        "blocks": merged_blocks,
        "position": last_position,
        "has_more": has_more,
        "page_count": 1,
        "block_count": len(merged_blocks),
        "type_counts": dict(sorted(type_counts.items())),
    }


def wolai_headers(source_url: str) -> dict[str, str]:
    return {
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip",
        "Content-Type": "application/json",
        "Origin": "https://www.wolai.com",
        "Referer": source_url,
        "User-Agent": "Mozilla/5.0 (compatible; SCIO-Wolai-Ingest/1.0)",
    }


def post_wolai_page_chunks(
    page_id: str,
    source_url: str,
    position: Mapping | None = None,
    chunk_number: int = 0,
    limit: int = DEFAULT_LIMIT,
    timeout: int = 30,
) -> dict:
    body = json.dumps(
        {
            "pageId": page_id,
            "limit": limit,
            "position": position or {"stack": []},
            "chunkNumber": chunk_number,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    request = urllib.request.Request(API_URL, data=body, headers=wolai_headers(source_url), method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            return decode_json_response(raw, response.headers)
    except urllib.error.URLError as exc:
        raise RuntimeError(f"blocked: Wolai public API is not reachable: {exc}") from exc


def fetch_page_chunks(page_id: str, source_url: str = DEFAULT_URL, max_chunks: int = 50) -> dict:
    payloads: list[dict] = []
    position: Mapping | None = {"stack": []}
    for chunk_number in range(max_chunks):
        payload = post_wolai_page_chunks(page_id, source_url, position=position, chunk_number=chunk_number)
        payloads.append(payload)
        parsed = parse_page_chunks_payload(payload)
        if not parsed["has_more"]:
            return merge_chunk_payloads(payloads)
        position = parsed["position"]
    raise RuntimeError(f"blocked: Wolai pagination exceeded max_chunks={max_chunks} for page {page_id}")


def page_child_ids(page_id: str, blocks: Mapping[str, Mapping]) -> list[str]:
    page = block_value(blocks.get(page_id))
    children = page.get("sub_nodes", [])
    return [str(child_id) for child_id in children if isinstance(child_id, str)]


def fetch_page_tree(
    root_page_id: str,
    fetch_page: Callable[[str, Mapping | None], Mapping],
    source_url: str = DEFAULT_URL,
) -> dict:
    pages: dict[str, dict] = {}
    page_stats: dict[str, dict] = {}
    page_order: list[str] = []
    visited: set[str] = set()
    queue: deque[str] = deque([root_page_id])

    while queue:
        page_id = queue.popleft()
        if page_id in visited:
            continue
        visited.add(page_id)
        fetched = fetch_page(page_id, {"stack": []})
        merged = fetched if "blocks" in fetched and "data" not in fetched else merge_chunk_payloads([fetched])
        blocks = dict(merged["blocks"])
        pages[page_id] = blocks
        page_stats[page_id] = {
            "page_count": merged.get("page_count", 1),
            "block_count": merged.get("block_count", len(blocks)),
            "type_counts": merged.get("type_counts", {}),
        }
        page_order.append(page_id)

        for child_id in page_child_ids(page_id, blocks):
            child = blocks.get(child_id)
            value = block_value(child)
            if value.get("type") != "page":
                continue
            if child_id == page_id or child_id in visited:
                continue
            if value.get("parent_id") not in (page_id, None, ""):
                continue
            queue.append(child_id)

    return {
        "root_page_id": root_page_id,
        "source_url": source_url,
        "generated_at": utc_now(),
        "pages": pages,
        "page_order": page_order,
        "page_stats": page_stats,
    }


def fetch_live_page_tree(page_id: str, source_url: str) -> dict:
    def fetcher(current_page_id: str, position: Mapping | None = None) -> Mapping:
        return fetch_page_chunks(current_page_id, source_url=source_url)

    return fetch_page_tree(page_id, fetcher, source_url=source_url)


def heading_prefix(block_kind: str) -> str:
    return {
        "header": "##",
        "midHeader": "##",
        "subHeader": "###",
        "tinyHeader": "####",
    }.get(block_kind, "##")


def image_metadata(page_id: str, block_id: str, block_record: Mapping) -> dict:
    attrs = block_attrs(block_record)
    return {
        "block_id": block_id,
        "page_id": page_id,
        "source": attr_scalar(attrs, "source") or attr_scalar(attrs, "file"),
        "caption": block_title(block_record),
        "width": attr_scalar(attrs, "width"),
        "height": attr_scalar(attrs, "height"),
        "mirror_status": "not_mirrored",
    }


def render_block(
    block_id: str,
    page_id: str,
    blocks: Mapping[str, Mapping],
    page_paths: Mapping[str, str],
    images: list[dict],
) -> list[str]:
    block_record = blocks.get(block_id)
    value = block_value(block_record)
    kind = str(value.get("type", ""))
    text = block_title(block_record)
    lines: list[str] = []

    if kind == "page":
        if block_id != page_id:
            label = text or block_id
            href = page_paths.get(block_id, f"{block_id}.md")
            lines.append(f"- [{label}]({href})")
        return lines
    if kind in {"header", "midHeader", "subHeader", "tinyHeader"}:
        if text:
            lines.append(f"{heading_prefix(kind)} {text}")
    elif kind == "text":
        if text:
            lines.append(text)
    elif kind == "bullList":
        if text:
            lines.append(f"- {text}")
    elif kind == "enumList":
        if text:
            lines.append(f"1. {text}")
    elif kind == "quote":
        if text:
            quoted = "\n".join(f"> {line}" if line else ">" for line in text.splitlines())
            lines.append(quoted)
    elif kind == "code":
        language = attr_scalar(block_attrs(block_record), "language").lower()
        lines.append(f"```{language}\n{text}\n```")
    elif kind == "image":
        meta = image_metadata(page_id, block_id, block_record)
        images.append(meta)
        caption = meta["caption"] or block_id
        lines.append(f"> Image block `{block_id}`: {caption} (not mirrored; see metadata table).")
    elif text:
        lines.append(text)

    for child_id in value.get("sub_nodes", []) or []:
        if child_id in blocks and block_type(blocks[child_id]) != "page":
            lines.extend(render_block(str(child_id), page_id, blocks, page_paths, images))
    return lines


def page_markdown(
    page_id: str,
    blocks: Mapping[str, Mapping],
    page_paths: Mapping[str, str] | None = None,
) -> tuple[str, list[dict]]:
    page_paths = page_paths or {}
    page_record = blocks.get(page_id)
    title = block_title(page_record) or page_id
    lines = [f"# {title}", ""]
    images: list[dict] = []
    for child_id in page_child_ids(page_id, blocks):
        lines.extend(render_block(child_id, page_id, blocks, page_paths, images))
        if lines and lines[-1] != "":
            lines.append("")

    if images:
        lines.extend(
            [
                "## Image metadata",
                "",
                "| Block | Caption | Source | Width | Height | Mirror Status |",
                "|:---|:---|:---|---:|---:|:---|",
            ]
        )
        for meta in images:
            lines.append(
                f"| `{meta['block_id']}` | {meta['caption']} | {meta['source']} | {meta['width']} | {meta['height']} | {meta['mirror_status']} |"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n", images


def classify_course_module(title: str) -> dict[str, str]:
    normalized = title.lower()
    module = "needs_review"
    if "预备课" in title:
        module = "reproducible-environment"
    elif "课程一" in title or "qc" in normalized or "preprocessing" in normalized:
        module = "post-count-qc"
    elif "课程二" in title or "课程三" in title or "注释" in title or "整合" in title or "integration" in normalized:
        module = "annotation-integration"
    elif "课程四" in title or "grn" in normalized or "regulon" in normalized:
        module = "grn-regulon"
    elif "课程五" in title or "pathways" in normalized or "programs" in normalized:
        module = "gene-set-scoring"
    elif "课程六" in title or "communication" in normalized or "通讯" in title or "配体" in title:
        module = "spatial-communication"
    elif "课程七" in title or "trajectory" in normalized or "lineage" in normalized or "轨迹" in title:
        module = "trajectory-velocity"
    elif "seurat" in normalized or "scanpy" in normalized or "自查表" in title:
        module = "post-count-qc"
    coverage = "directly_covered" if module in DIRECT_COVERAGE_MODULES else "needs_review"
    return {"course_module": module, "course_coverage": coverage}


def module_coverage_rows(anchor_titles: Mapping[str, list[str]] | None = None) -> dict[str, dict]:
    anchor_titles = anchor_titles or {}
    rows: dict[str, dict] = {}
    for module in MODULE_ORDER:
        if module in NOT_DIRECTLY_COVERED_MODULES:
            coverage = "not_directly_covered"
        elif module in DIRECT_COVERAGE_MODULES:
            coverage = "directly_covered"
        else:
            coverage = "needs_review"
        rows[module] = {
            "module_id": module,
            "course_coverage": coverage,
            "course_anchor_titles": anchor_titles.get(module, []),
        }
    return rows


def collect_page_titles(tree: Mapping) -> dict[str, str]:
    titles: dict[str, str] = {}
    pages = tree.get("pages", {})
    for page_id, blocks in pages.items():
        if isinstance(blocks, Mapping):
            titles[str(page_id)] = block_title(blocks.get(page_id)) or str(page_id)
    return titles


def collect_course_anchors(tree: Mapping) -> dict[str, list[str]]:
    anchors: dict[str, list[str]] = {}
    for title in collect_page_titles(tree).values():
        classification = classify_course_module(title)
        module = classification["course_module"]
        if classification["course_coverage"] == "directly_covered":
            anchors.setdefault(module, [])
            if title not in anchors[module]:
                anchors[module].append(title)
    if "post-count-qc" in anchors:
        anchors.setdefault("visualization", [])
        for title in anchors["post-count-qc"]:
            if "Seurat" in title or "scanpy" in title or "自查表" in title:
                anchors["visualization"].append(title)
    return anchors


def fetch_html_metadata(url: str, timeout: int = 30) -> dict[str, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read().decode("utf-8", errors="replace")
    title = ""
    description = ""
    title_match = re.search(r"<title[^>]*>(.*?)</title>", body, flags=re.I | re.S)
    if title_match:
        title = html.unescape(re.sub(r"\s+", " ", title_match.group(1)).strip())
    desc_match = re.search(r'<meta\s+name=["\']description["\']\s+content=["\'](.*?)["\']', body, flags=re.I | re.S)
    if desc_match:
        description = html.unescape(desc_match.group(1).strip())
    return {"title": title, "description": description, "url": url}


def replace_or_append_table_row(path: Path, link: str, type_name: str, desc: str, source: str, external: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    row = f"| {link} | {type_name} | {desc} | {source} | {external} |"
    if row in text:
        return
    lines = [line for line in text.splitlines() if link not in line]
    if not lines:
        lines = [
            "# Index",
            "",
            "| File | Type | One-line Description | Source Files | External References |",
            "|:---|:---|:---|:---|:---|",
        ]
    lines.append(row)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def output_paths(project_root: Path, page_id: str) -> dict[str, Path]:
    raw_root = project_root / "materials" / "raw" / "wolai_course" / page_id
    markdown_root = project_root / "materials" / "markdown" / "wolai_course" / page_id
    return {
        "raw_root": raw_root,
        "page_tree": raw_root / "page_tree.json",
        "markdown_root": markdown_root,
        "markdown_index": markdown_root / "_index.md",
        "pages_dir": markdown_root / "pages",
        "manifest": project_root / "references" / "wolai_course_manifest.csv",
        "source_summary": project_root / "knowledge" / "sources" / "Wolai_revised_SC00_course.md",
        "course_method_map": project_root / "knowledge" / "methods" / "wolai_revised_course_method_map.md",
        "bioinform_text_map": project_root / "knowledge" / "methods" / "bioinform_code_logic_text_enriched_map.md",
        "patterns": project_root / "patterns" / "bioinform_code_logic_text_enriched_patterns.md",
        "flashcards": project_root / "flashcards" / "wolai_course_seed_cards.tsv",
    }


def write_manifest(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "source_id",
        "source_url",
        "source_kind",
        "title",
        "parent_id",
        "block_type",
        "course_module",
        "course_coverage",
        "local_raw_path",
        "local_markdown_path",
        "conversion_status",
        "claims",
        "relations",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in columns})


def build_manifest_rows(
    tree: Mapping,
    project_root: Path,
    page_id: str,
    source_url: str,
    page_paths: Mapping[str, Path],
) -> list[dict]:
    rows: list[dict] = []
    raw_path = output_paths(project_root, page_id)["page_tree"]
    for current_page_id in tree.get("page_order", []):
        blocks = tree["pages"][current_page_id]
        title = block_title(blocks.get(current_page_id)) or current_page_id
        classification = classify_course_module(title)
        rows.append(
            {
                "source_id": current_page_id,
                "source_url": source_url,
                "source_kind": "wolai-page",
                "title": title,
                "parent_id": block_value(blocks.get(current_page_id)).get("parent_id", ""),
                "block_type": "page",
                "course_module": classification["course_module"],
                "course_coverage": classification["course_coverage"],
                "local_raw_path": rel(raw_path, project_root),
                "local_markdown_path": rel(page_paths[current_page_id], project_root),
                "conversion_status": "generated",
                "claims": "explanation-anchor-only",
                "relations": "derived_from:wolai-public-api",
            }
        )
    return rows


def build_markdown_index(tree: Mapping, page_paths: Mapping[str, Path], project_root: Path, today_value: str) -> str:
    lines = [
        "---",
        "title: Wolai 改版 SC00 课程 Markdown 索引",
        f"created: {today_value}",
        "type: source-summary",
        "status: generated",
        "topics: [wolai-course, sc00, single-cell, spatial-transcriptomics]",
        "source_files: [../../../raw/wolai_course/page_tree.json]",
        "related: []",
        "wiki_role: source-summary",
        f"source_count: {len(tree.get('page_order', []))}",
        f"last_reviewed: {today_value}",
        "claims: []",
        "relations: []",
        "---",
        "",
        "# Wolai 改版 SC00 课程 Markdown 索引",
        "",
        "| Page | Module | Coverage | Local Markdown |",
        "|:---|:---|:---|:---|",
    ]
    for current_page_id in tree.get("page_order", []):
        blocks = tree["pages"][current_page_id]
        title = block_title(blocks.get(current_page_id)) or current_page_id
        classification = classify_course_module(title)
        local_path = page_paths[current_page_id].relative_to(page_paths[current_page_id].parents[1]).as_posix()
        lines.append(
            f"| {title} | `{classification['course_module']}` | `{classification['course_coverage']}` | [{local_path}]({local_path}) |"
        )
    return "\n".join(lines).rstrip() + "\n"


def build_source_summary(
    tree: Mapping,
    page_id: str,
    source_url: str,
    html_metadata: Mapping[str, str],
    today_value: str,
) -> str:
    return "\n".join(
        [
            "---",
            "title: Wolai 改版 SC00 课程来源层",
            f"created: {today_value}",
            "type: source-summary",
            "status: generated",
            "topics: [wolai-course, sc00, course-materials, explanation-anchor]",
            f"source_files: [materials/raw/wolai_course/{page_id}/page_tree.json, references/wolai_course_manifest.csv]",
            "related: [../methods/wolai_revised_course_method_map.md, ../methods/bioinform_code_logic_text_enriched_map.md, ../../patterns/bioinform_code_logic_text_enriched_patterns.md]",
            "wiki_role: source-summary",
            f"source_count: {len(tree.get('page_order', []))}",
            f"last_reviewed: {today_value}",
            "claims: []",
            "relations:",
            "  - type: derived_from",
            f"    target: {source_url}",
            "---",
            "",
            "# Wolai 改版 SC00 课程来源层",
            "",
            f"- source_url: <{source_url}>",
            f"- html_title: {html_metadata.get('title', '')}",
            f"- html_description: {html_metadata.get('description', '')}",
            f"- root_page_id: `{page_id}`",
            f"- captured_pages: {len(tree.get('page_order', []))}",
            "",
            "## 边界",
            "",
            "- 只以该最终 Wolai 页面作为课程来源；早先 URL 不作为主入口。",
            "- 原始 API JSON 是 source layer；Markdown 与方法说明是可重建派生层。",
            "- 网页课程文本只作为解释层和课程解释锚点，不代表任何 `G:/Bioinform` 代码已经本地跑通。",
            "- v1 不抓取图片二进制，只保留 image block provenance 和尺寸信息。",
        ]
    ).rstrip() + "\n"


def build_course_method_map(tree: Mapping, today_value: str) -> str:
    anchors = collect_course_anchors(tree)
    coverage = module_coverage_rows(anchors)
    lines = [
        "---",
        "title: Wolai 改版课程到 SCIO 模块方法图谱",
        f"created: {today_value}",
        "type: method-note",
        "status: generated",
        "topics: [wolai-course, method-map, scio-modules]",
        "source_files: [references/wolai_course_manifest.csv]",
        "related: [../sources/Wolai_revised_SC00_course.md, bioinform_code_logic_text_enriched_map.md]",
        "wiki_role: method",
        f"source_count: {len(coverage)}",
        f"last_reviewed: {today_value}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../../references/wolai_course_manifest.csv",
        "---",
        "",
        "# Wolai 改版课程到 SCIO 模块方法图谱",
        "",
        "此页固定课程到模块的解释锚点，不补写课程未直接覆盖的模块。",
        "",
        "| SCIO Module | Course Coverage | Course Anchors | Boundary |",
        "|:---|:---|:---|:---|",
    ]
    for module in MODULE_ORDER:
        row = coverage[module]
        anchors_text = "<br>".join(row["course_anchor_titles"]) if row["course_anchor_titles"] else "-"
        boundary = "课程解释锚点" if row["course_coverage"] == "directly_covered" else "course_coverage: `not_directly_covered`"
        lines.append(f"| `{module}` | `{row['course_coverage']}` | {anchors_text} | {boundary} |")
    return "\n".join(lines).rstrip() + "\n"


def build_bioinform_text_map(tree: Mapping, today_value: str) -> str:
    anchors = collect_course_anchors(tree)
    lines = [
        "---",
        "title: G Bioinform 代码逻辑课程解释锚点图谱",
        f"created: {today_value}",
        "type: method-note",
        "status: generated",
        "topics: [bioinform-code, wolai-course, explanation-anchor]",
        "source_files: [references/wolai_course_manifest.csv, materials/markdown/bioinform_code_logic/logic_units.jsonl]",
        "related: [wolai_revised_course_method_map.md, ../../patterns/bioinform_code_logic_text_enriched_patterns.md]",
        "wiki_role: method",
        f"source_count: {len(module_coverage_rows())}",
        f"last_reviewed: {today_value}",
        "claims: []",
        "relations:",
        "  - type: extends",
        "    target: bioinform_code_logic_method_map.md",
        "---",
        "",
        "# G Bioinform 代码逻辑课程解释锚点图谱",
        "",
        "保留 `G:/Bioinform` 代码扫描结果；新增课程解释锚点和模块化说明。课程文本不作为本地验证证据。",
        "",
        "| Code Logic Module | Course Explanation Anchor | Validation Boundary |",
        "|:---|:---|:---|",
    ]
    coverage = module_coverage_rows(anchors)
    for module in MODULE_ORDER:
        anchor_text = "<br>".join(coverage[module]["course_anchor_titles"]) if coverage[module]["course_anchor_titles"] else "-"
        if coverage[module]["course_coverage"] == "not_directly_covered":
            boundary = "课程未直接覆盖；不补写虚假解释。"
        else:
            boundary = "解释锚点；仍需 runner 或 smoke test 才能声明本地验证。"
        lines.append(f"| `{module}` | {anchor_text} | {boundary} |")
    return "\n".join(lines).rstrip() + "\n"


def build_patterns(tree: Mapping, today_value: str) -> str:
    anchors = collect_course_anchors(tree)
    coverage = module_coverage_rows(anchors)
    lines = [
        "---",
        "title: G Bioinform 代码逻辑课程解释增强模式种子",
        f"created: {today_value}",
        "type: code-pattern",
        "status: generated",
        "topics: [bioinform-code, wolai-course, code-patterns, explanation-anchor]",
        "source_files: [materials/markdown/bioinform_code_logic/logic_units.jsonl, references/wolai_course_manifest.csv]",
        "related: [../knowledge/methods/bioinform_code_logic_text_enriched_map.md]",
        "wiki_role: code",
        f"source_count: {len(coverage)}",
        f"last_reviewed: {today_value}",
        "claims: []",
        "relations:",
        "  - type: extends",
        "    target: bioinform_code_logic_patterns.md",
        "---",
        "",
        "# G Bioinform 代码逻辑课程解释增强模式种子",
        "",
        "这些条目只新增课程解释锚点。原始代码扫描、canonical_source 和 validation_status 仍以 `bioinform_code_logic_patterns.md` 为准。",
        "",
    ]
    for module in MODULE_ORDER:
        row = coverage[module]
        lines.extend([f"## `{module}`", ""])
        lines.append(f"- course_coverage: `{row['course_coverage']}`")
        if row["course_anchor_titles"]:
            lines.append(f"- 课程解释锚点: {'; '.join(row['course_anchor_titles'])}")
        else:
            lines.append("- 课程解释锚点: 无直接覆盖，不补写虚假解释。")
        lines.append("- validation_boundary: 课程文本不是本地运行或 smoke test 证据。")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_flashcards(path: Path, tree: Mapping) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [("id", "front", "back", "tags", "source")]
    anchors = collect_course_anchors(tree)
    index = 1
    for module in MODULE_ORDER:
        anchor_text = "；".join(anchors.get(module, [])) or "课程未直接覆盖"
        coverage = "not_directly_covered" if module in NOT_DIRECTLY_COVERED_MODULES else "directly_covered"
        rows.append(
            (
                f"wolai-course-{index:03d}",
                f"`{module}` 在 Wolai 改版课程中如何覆盖？",
                f"{coverage}；课程解释锚点：{anchor_text}；不代表本地代码已验证。",
                f"wolai-course;{module}",
                "references/wolai_course_manifest.csv",
            )
        )
        index += 1
    with path.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle, delimiter="\t", lineterminator="\n").writerows(rows)


def update_indexes(project_root: Path, page_id: str) -> None:
    replace_or_append_table_row(
        project_root / "materials" / "markdown" / "_index.md",
        f"[wolai_course/{page_id}/_index.md](wolai_course/{page_id}/_index.md)",
        "source-index",
        "Wolai 改版 SC00 课程递归 Markdown 转换结果。",
        f"`materials/raw/wolai_course/{page_id}/page_tree.json`",
        DEFAULT_URL,
    )
    replace_or_append_table_row(
        project_root / "knowledge" / "sources" / "_index.md",
        "[Wolai_revised_SC00_course.md](Wolai_revised_SC00_course.md)",
        "source-summary",
        "Wolai 改版 SC00 课程来源层、转换状态和使用边界。",
        f"`materials/raw/wolai_course/{page_id}/page_tree.json`",
        DEFAULT_URL,
    )
    replace_or_append_table_row(
        project_root / "knowledge" / "methods" / "_index.md",
        "[wolai_revised_course_method_map.md](wolai_revised_course_method_map.md)",
        "method-note",
        "Wolai 改版课程到 SCIO 模块的固定映射。",
        "`references/wolai_course_manifest.csv`",
        DEFAULT_URL,
    )
    replace_or_append_table_row(
        project_root / "knowledge" / "methods" / "_index.md",
        "[bioinform_code_logic_text_enriched_map.md](bioinform_code_logic_text_enriched_map.md)",
        "method-note",
        "`G:/Bioinform` 代码逻辑的课程解释锚点图谱。",
        "`references/wolai_course_manifest.csv`",
        "local-only",
    )
    replace_or_append_table_row(
        project_root / "patterns" / "_index.md",
        "[bioinform_code_logic_text_enriched_patterns.md](bioinform_code_logic_text_enriched_patterns.md)",
        "code-pattern",
        "`G:/Bioinform` 代码逻辑课程解释增强模式种子。",
        "`materials/markdown/bioinform_code_logic/logic_units.jsonl`",
        "local-only",
    )
    replace_or_append_table_row(
        project_root / "flashcards" / "_index.md",
        "[wolai_course_seed_cards.tsv](wolai_course_seed_cards.tsv)",
        "flashcard-index",
        "Wolai 改版课程模块覆盖检索卡。",
        "`references/wolai_course_manifest.csv`",
        DEFAULT_URL,
    )
    replace_or_append_table_row(
        project_root / "references" / "_index.md",
        "[wolai_course_manifest.csv](wolai_course_manifest.csv)",
        "source-reference",
        "Wolai 改版课程 page/block/module 转换清单。",
        f"`materials/raw/wolai_course/{page_id}/page_tree.json`",
        DEFAULT_URL,
    )


def append_log(project_root: Path, page_id: str, result: Mapping, today_value: str) -> None:
    path = project_root / "log.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    marker = f"## {today_value} - Wolai revised course ingest"
    if marker in text:
        return
    lines = [
        "",
        marker,
        "",
        f"- Ingested final Wolai page `{page_id}` as the SC00 revised course source.",
        f"- Generated {result['page_count']} page Markdown files and {result['block_count']} unique blocks in raw page tree JSON.",
        "- Added course explanation anchors for `G:/Bioinform` code logic without changing local validation status.",
        "- Images were not mirrored; image provenance remains metadata-only.",
    ]
    path.write_text(text.rstrip() + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


def write_catalog(
    tree: Mapping,
    project_root: Path = ROOT,
    source_url: str = DEFAULT_URL,
    page_id: str = DEFAULT_PAGE_ID,
    html_metadata: Mapping[str, str] | None = None,
    today_value: str | None = None,
) -> dict:
    project_root = Path(project_root)
    html_metadata = html_metadata or {}
    today_value = today_value or today()
    paths = output_paths(project_root, page_id)
    paths["raw_root"].mkdir(parents=True, exist_ok=True)
    paths["pages_dir"].mkdir(parents=True, exist_ok=True)

    tree_for_json = json.loads(json.dumps(tree, ensure_ascii=False))
    paths["page_tree"].write_text(json.dumps(tree_for_json, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    page_paths = {
        current_page_id: paths["pages_dir"] / f"{current_page_id}.md"
        for current_page_id in tree.get("page_order", [])
    }
    all_images: list[dict] = []
    for current_page_id in tree.get("page_order", []):
        page_relative_links = {
            linked_page_id: f"{linked_page_id}.md"
            for linked_page_id in tree.get("page_order", [])
            if linked_page_id != current_page_id
        }
        markdown, images = page_markdown(current_page_id, tree["pages"][current_page_id], page_paths=page_relative_links)
        page_paths[current_page_id].write_text(markdown, encoding="utf-8")
        all_images.extend(images)

    paths["markdown_index"].write_text(build_markdown_index(tree, page_paths, project_root, today_value), encoding="utf-8")
    manifest_rows = build_manifest_rows(tree, project_root, page_id, source_url, page_paths)
    write_manifest(paths["manifest"], manifest_rows)
    paths["source_summary"].write_text(build_source_summary(tree, page_id, source_url, html_metadata, today_value), encoding="utf-8")
    paths["course_method_map"].write_text(build_course_method_map(tree, today_value), encoding="utf-8")
    paths["bioinform_text_map"].write_text(build_bioinform_text_map(tree, today_value), encoding="utf-8")
    paths["patterns"].write_text(build_patterns(tree, today_value), encoding="utf-8")
    write_flashcards(paths["flashcards"], tree)
    update_indexes(project_root, page_id)

    unique_blocks = {
        block_id
        for blocks in tree.get("pages", {}).values()
        for block_id in blocks.keys()
    }
    result = {
        "page_count": len(tree.get("page_order", [])),
        "block_count": len(unique_blocks),
        "image_count": len(all_images),
        "manifest_rows": len(manifest_rows),
    }
    append_log(project_root, page_id, result, today_value)
    return result


def build_summary(tree: Mapping, html_metadata: Mapping[str, str]) -> dict:
    unique_blocks: dict[str, Mapping] = {}
    for blocks in tree.get("pages", {}).values():
        unique_blocks.update(blocks)
    type_counts = Counter(block_type(block) for block in unique_blocks.values() if block_type(block))
    anchors = collect_course_anchors(tree)
    coverage = module_coverage_rows(anchors)
    return {
        "source_url": tree.get("source_url", ""),
        "root_page_id": tree.get("root_page_id", ""),
        "html_metadata": html_metadata,
        "page_count": len(tree.get("page_order", [])),
        "block_count": len(unique_blocks),
        "type_counts": dict(sorted(type_counts.items())),
        "module_coverage": {module: row["course_coverage"] for module, row in coverage.items()},
        "course_anchor_counts": {module: len(row["course_anchor_titles"]) for module, row in coverage.items()},
    }


def print_summary(summary: Mapping) -> None:
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    scan_parser = subparsers.add_parser("scan", help="Fetch and summarize the Wolai page tree without writing files.")
    scan_parser.add_argument("--url", default=DEFAULT_URL)
    scan_parser.add_argument("--page-id", default=DEFAULT_PAGE_ID)
    scan_parser.add_argument("--dry-run", action="store_true")
    catalog_parser = subparsers.add_parser("catalog", help="Write raw JSON, Markdown, manifest, notes, patterns, and flashcards.")
    catalog_parser.add_argument("--url", default=DEFAULT_URL)
    catalog_parser.add_argument("--page-id", default=DEFAULT_PAGE_ID)
    catalog_parser.add_argument("--project-root", default=str(ROOT))
    args = parser.parse_args(argv)

    try:
        html_metadata = fetch_html_metadata(args.url)
        tree = fetch_live_page_tree(args.page_id, args.url)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    summary = build_summary(tree, html_metadata)
    if args.command == "scan":
        print_summary(summary)
        return 0

    result = write_catalog(
        tree,
        project_root=Path(args.project_root),
        source_url=args.url,
        page_id=args.page_id,
        html_metadata=html_metadata,
    )
    print_summary({**summary, "write_result": result})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
