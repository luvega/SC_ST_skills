"""Ingest wolai SP00 spatial transcriptomics course materials.

The wolai pages are public API-backed pages. This script preserves the raw API
payloads, converts page blocks to Markdown, records attachments and external
links, and writes SCST managed catalog artifacts. Large downloaded files stay
local-only by default.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import html
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from pathlib import Path
from typing import Iterable


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = ROOT / "materials" / "raw" / "wolai_sp00"
MARKDOWN_ROOT = ROOT / "materials" / "markdown" / "wolai_sp00"
OUTPUT_ROOT = ROOT / "outputs" / "wolai_sp00"
REFERENCES_DIR = ROOT / "references"
PAGES_RAW_ROOT = RAW_ROOT / "pages"
HTML_RAW_ROOT = RAW_ROOT / "html"
ATTACHMENT_ROOT = RAW_ROOT / "attachments"
BAIDU_RAW_ROOT = RAW_ROOT / "baidu"
PAGES_MD_ROOT = MARKDOWN_ROOT / "pages"
CONVERTED_ROOT = MARKDOWN_ROOT / "converted"

MAIN_URL = "https://www.wolai.com/gzdlab/bSNqzWoAHAcm3Loo4dRyhy"
DOC_URL = "https://www.wolai.com/jarning/a6ZSRbXeNdSLM46kjAPCzx"
MAIN_PAGE_ID = "bSNqzWoAHAcm3Loo4dRyhy"
DOC_PAGE_ID = "a6ZSRbXeNdSLM46kjAPCzx"
BAIDU_SHARE_URL = "https://pan.baidu.com/s/15a2a9SMsOggqXTz3B87skw?pwd=GZNH"
BAIDU_ACCESS_CODE = "GZNH"

PAGES_JSON = MARKDOWN_ROOT / "wolai_pages.json"
ATTACHMENTS_JSON = MARKDOWN_ROOT / "attachments.json"
LINKS_JSON = MARKDOWN_ROOT / "external_links.json"
SOURCE_MANIFEST_JSON = MARKDOWN_ROOT / "source_manifest.json"
SOURCE_MANIFEST_CSV = REFERENCES_DIR / "wolai_sp00_source_manifest.csv"
CONVERSION_MANIFEST = MARKDOWN_ROOT / "conversion_manifest.json"
BAIDU_MANIFEST = OUTPUT_ROOT / "baidu_download_manifest.json"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125 Safari/537.36"

METHOD_RULES = {
    "Seurat": ("seurat",),
    "Scanpy": ("scanpy", "anndata"),
    "AnnData": ("anndata", "h5ad"),
    "SpatialData": ("spatialdata",),
    "SpatialExperiment": ("spatialexperiment",),
    "Visium": ("visium",),
    "Visium HD": ("visium hd", "10x hd"),
    "Stereo-seq": ("stereo-seq", "stereoseq"),
    "Xenium": ("xenium",),
    "CosMx": ("cosmx",),
    "CODEX": ("codex",),
    "RCTD": ("rctd",),
    "cell2location": ("cell2location",),
    "iStar": ("istar",),
    "Spotiphy": ("spotiphy",),
    "CellChat": ("cellchat",),
    "COMMOT": ("commot",),
    "NicheNet": ("nichenet",),
    "Squidpy": ("squidpy",),
    "Sopa": ("sopa",),
    "Semla": ("semla",),
    "CNV": ("cnv", "copy number"),
    "LR": ("ligand", "receptor", "lr"),
}

TASK_RULES = {
    "qc": ("qc", "quality control", "质控", "这个数据能用吗"),
    "visualization": ("visualization", "plot", "可视化"),
    "niche": ("niche", "生态位", "邻域"),
    "integration": ("integration", "整合", "多切片"),
    "annotation": ("annotation", "注释", "cell type", "细胞类型"),
    "communication": ("communication", "通讯", "ligand", "receptor", "lr"),
    "cnv": ("cnv", "copy number", "拷贝数"),
    "data-resource": ("geo", "数据资源", "公共数据"),
    "platform-selection": ("平台", "technology", "visium", "xenium", "stereo"),
    "data-structure": ("seurat", "spatialexperiment", "anndata", "spatialdata"),
    "upstream": ("上游", "下机数据", "count"),
}

CODE_EXTENSIONS = {".py", ".r", ".rmd", ".ipynb", ".sh", ".qmd"}
CONVERTIBLE_EXTENSIONS = {".pdf", ".html", ".htm", ".docx", ".pptx", ".xlsx", ".xls", ".csv", ".json", ".txt", ".md"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def ensure_dirs() -> None:
    for path in (
        RAW_ROOT,
        MARKDOWN_ROOT,
        OUTPUT_ROOT,
        REFERENCES_DIR,
        PAGES_RAW_ROOT,
        HTML_RAW_ROOT,
        ATTACHMENT_ROOT,
        BAIDU_RAW_ROOT,
        PAGES_MD_ROOT,
        CONVERTED_ROOT,
    ):
        path.mkdir(parents=True, exist_ok=True)


def rel(path: Path, project_root: Path = ROOT) -> str:
    try:
        return path.resolve().relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def safe_slug(value: str, max_len: int = 80) -> str:
    value = re.sub(r"\.[A-Za-z0-9]+$", "", value or "")
    value = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff._-]+", "-", value.strip())
    value = re.sub(r"-+", "-", value).strip("-._")
    return (value or "item")[:max_len].strip("-._") or "item"


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def decode_http_bytes(raw: bytes, content_encoding: str | None) -> bytes:
    encoding = (content_encoding or "").lower()
    if "gzip" in encoding:
        return gzip.decompress(raw)
    if "br" in encoding:
        try:
            import brotli  # type: ignore
        except Exception:
            return raw
        return brotli.decompress(raw)
    return raw


def decode_http_body(raw: bytes, content_encoding: str | None) -> str:
    return decode_http_bytes(raw, content_encoding).decode("utf-8", errors="replace")


def call_with_retries(func, attempts: int = 3, delay_seconds: float = 1.0):
    last_exc: Exception | None = None
    for index in range(attempts):
        try:
            return func()
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            last_exc = exc
            if index + 1 >= attempts:
                break
            time.sleep(delay_seconds * (index + 1))
    assert last_exc is not None
    raise last_exc


def first_scalar(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (str, int, float)):
        return str(value)
    if isinstance(value, list):
        if not value:
            return ""
        return first_scalar(value[0])
    return ""


def rich_text_annotations(segment: object) -> list:
    if isinstance(segment, list) and len(segment) > 1 and isinstance(segment[1], list):
        return segment[1]
    return []


def link_from_annotations(segment: object) -> str:
    for annotation in rich_text_annotations(segment):
        if isinstance(annotation, list) and len(annotation) >= 2 and annotation[0] == "Link":
            return str(annotation[1])
    return ""


def rich_text_to_plain(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        parts: list[str] = []
        for segment in value:
            if isinstance(segment, list) and segment and isinstance(segment[0], (str, int, float)):
                parts.append(str(segment[0]))
            else:
                parts.append(rich_text_to_plain(segment))
        return "".join(parts)
    return ""


def rich_text_to_markdown(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return str(value)
    if not isinstance(value, list):
        return ""
    parts: list[str] = []
    for segment in value:
        if isinstance(segment, list) and segment and isinstance(segment[0], (str, int, float)):
            text = str(segment[0])
            href = link_from_annotations(segment)
            if href:
                parts.append(f"[{text}]({href})")
            else:
                parts.append(text)
        else:
            parts.append(rich_text_to_markdown(segment))
    return "".join(parts)


def links_from_rich_text(value: object) -> list[dict[str, str]]:
    links: list[dict[str, str]] = []
    if not isinstance(value, list):
        return links
    for segment in value:
        if isinstance(segment, list) and segment:
            href = link_from_annotations(segment)
            if href:
                links.append({"text": str(segment[0]), "href": href})
            links.extend(links_from_rich_text(segment[1:]))
    return links


def block_values(payload: dict) -> dict[str, dict]:
    raw_blocks = payload.get("data", {}).get("block", {})
    values: dict[str, dict] = {}
    for block_id, wrapper in raw_blocks.items():
        value = wrapper.get("value", wrapper)
        if isinstance(value, dict):
            values[block_id] = value
    return values


def block_title(block: dict) -> str:
    return rich_text_to_plain(block.get("attributes", {}).get("title")).strip()


def page_url_for(page_id: str, parent_url: str) -> str:
    parsed = urllib.parse.urlparse(parent_url)
    parts = [part for part in parsed.path.split("/") if part]
    space = parts[0] if parts else "gzdlab"
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, f"/{space}/{page_id}", "", "", ""))


def file_block_to_attachment(block: dict) -> dict[str, object]:
    attrs = block.get("attributes", {})
    return {
        "block_id": block.get("id", ""),
        "bucket": first_scalar(attrs.get("bucket")),
        "object_path": first_scalar(attrs.get("file")),
        "alias": first_scalar(attrs.get("alias")) or first_scalar(attrs.get("title")) or block.get("id", "attachment"),
        "size_bytes": int(first_scalar(attrs.get("size")) or 0),
        "page_id": block.get("page_id", ""),
        "download_status": "pending",
        "local_raw_path": "",
        "sha256": "",
    }


def dedupe_links(links: Iterable[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, str]] = set()
    deduped: list[dict[str, str]] = []
    for link in links:
        href = str(link.get("href", "")).strip()
        text = str(link.get("text", "")).strip() or href
        key = (text, href)
        if href and key not in seen:
            seen.add(key)
            deduped.append({"text": text, "href": href})
    return deduped


def page_snapshot_from_chunk(page_id: str, source_url: str, payload: dict) -> dict:
    values = block_values(payload)
    if page_id not in values:
        raise KeyError(f"Page id not found in wolai payload: {page_id}")
    page = values[page_id]
    ordered_ids = list(page.get("sub_nodes", []))
    markdown_blocks: list[dict[str, object]] = []
    child_pages: list[dict[str, str]] = []
    attachments: list[dict[str, object]] = []
    links: list[dict[str, str]] = []

    for child_id in ordered_ids:
        child = values.get(child_id)
        if not child:
            continue
        child_type = child.get("type", "unknown")
        attrs = child.get("attributes", {})
        if child_type == "page":
            title = block_title(child) or child_id
            child_url = page_url_for(child_id, source_url)
            child_pages.append({"id": child_id, "title": title, "url": child_url})
            markdown_blocks.append({"type": "child_page", "id": child_id, "title": title, "url": child_url})
        elif child_type == "text":
            text = rich_text_to_markdown(attrs.get("title")).strip()
            links.extend(links_from_rich_text(attrs.get("title")))
            if text:
                markdown_blocks.append({"type": "text", "id": child_id, "text": text})
        elif child_type == "file":
            attachment = file_block_to_attachment(child)
            attachment["page_id"] = page_id
            attachments.append(attachment)
            markdown_blocks.append({"type": "file", "id": child_id, "attachment": attachment})
        elif child_type == "bookmark":
            source = str(attrs.get("source", "")).strip()
            media = attrs.get("rich_media") or []
            title = ""
            if isinstance(media, list) and media and isinstance(media[0], dict):
                title = str(media[0].get("title") or media[0].get("description") or "")
            title = title or rich_text_to_plain(attrs.get("title")) or source
            if source:
                links.append({"text": title, "href": source})
                markdown_blocks.append({"type": "bookmark", "id": child_id, "text": title, "href": source})
        else:
            text = rich_text_to_markdown(attrs.get("title")).strip()
            if text:
                markdown_blocks.append({"type": child_type, "id": child_id, "text": text})

    return {
        "page_id": page_id,
        "source_id": page_id,
        "source_kind": "wolai-page",
        "source_url": source_url,
        "title": block_title(page) or page_id,
        "parent_id": page.get("parent_id", ""),
        "child_page_ids": [item["id"] for item in child_pages],
        "child_pages": child_pages,
        "attachments": attachments,
        "links": dedupe_links(links),
        "markdown_blocks": markdown_blocks,
        "local_raw_path": rel(PAGES_RAW_ROOT / f"{page_id}.json"),
        "local_markdown_path": rel(page_markdown_path({"page_id": page_id, "title": block_title(page) or page_id})),
        "download_status": "fetched",
        "conversion_status": "converted",
        "size_bytes": 0,
        "sha256": "",
        "claims": [],
        "relations": [{"type": "derived_from", "target": source_url}],
    }


def page_markdown_path(snapshot: dict) -> Path:
    return PAGES_MD_ROOT / f"{safe_slug(snapshot.get('title', 'page'))}_{snapshot['page_id']}.md"


def page_markdown(snapshot: dict, child_markdown_paths: dict[str, str] | None = None) -> str:
    child_markdown_paths = child_markdown_paths or {}
    lines = [
        f"# {snapshot.get('title') or snapshot['page_id']}",
        "",
        f"- Source URL: {snapshot.get('source_url', '')}",
        f"- Page ID: `{snapshot['page_id']}`",
        "- Boundary: wolai API derived Markdown; source blocks remain raw provenance.",
        "",
    ]
    for block in snapshot.get("markdown_blocks", []):
        kind = block.get("type")
        if kind == "text":
            lines.extend([str(block.get("text", "")).strip(), ""])
        elif kind == "child_page":
            child_id = str(block["id"])
            title = str(block.get("title") or child_id)
            target = child_markdown_paths.get(child_id, str(block.get("url", "")))
            lines.append(f"- [{title}]({target})")
        elif kind == "file":
            attachment = block.get("attachment", {})
            if isinstance(attachment, dict):
                alias = attachment.get("alias", "attachment")
                size = attachment.get("size_bytes", 0)
                local_path = attachment.get("local_raw_path", "")
                suffix = f" -> `{local_path}`" if local_path else ""
                lines.append(f"- Attachment: `{alias}` ({size} bytes){suffix}")
        elif kind == "bookmark":
            lines.append(f"- [{block.get('text', block.get('href'))}]({block.get('href')})")
        elif block.get("text"):
            lines.extend([str(block["text"]).strip(), ""])
    return "\n".join(lines).rstrip() + "\n"


def signed_display_form_fields(attachment: dict) -> dict[str, str]:
    return {
        "filename": str(attachment.get("object_path", "")),
        "bucket": str(attachment.get("bucket", "")),
        "blockId": str(attachment.get("block_id", "")),
    }


def json_request(url: str, payload: dict, headers: dict[str, str] | None = None, timeout: int = 60) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/plain, */*",
            "User-Agent": UA,
            **(headers or {}),
        },
    )
    def run() -> dict:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(decode_http_body(response.read(), response.headers.get("Content-Encoding")))

    return call_with_retries(run)


def http_get_bytes(url: str, headers: dict[str, str] | None = None, timeout: int = 120) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    def run() -> bytes:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return decode_http_bytes(response.read(), response.headers.get("Content-Encoding"))

    return call_with_retries(run)


def fetch_wolai_chunk(page_id: str, limit: int = 100) -> dict:
    return json_request(
        "https://api.wolai.com/v1/pages/getPageChunks",
        {"pageId": page_id, "limit": limit, "position": {"stack": []}, "chunkNumber": 0},
    )


def fetch_wolai_html(url: str) -> str:
    return http_get_bytes(url).decode("utf-8", errors="replace")


def collect_wolai_pages(start_pages: list[tuple[str, str]], max_pages: int = 200) -> list[dict]:
    ensure_dirs()
    snapshots: list[dict] = []
    queue = list(start_pages)
    seen: set[str] = set()
    while queue:
        page_id, url = queue.pop(0)
        if page_id in seen:
            continue
        if len(seen) >= max_pages:
            break
        seen.add(page_id)
        payload = fetch_wolai_chunk(page_id)
        write_json(PAGES_RAW_ROOT / f"{page_id}.json", payload)
        try:
            html_text = fetch_wolai_html(url)
            (HTML_RAW_ROOT / f"{page_id}.html").write_text(html_text, encoding="utf-8")
        except Exception as exc:  # noqa: BLE001 - raw HTML is helpful but not required.
            (HTML_RAW_ROOT / f"{page_id}.error.txt").write_text(str(exc), encoding="utf-8")
        snapshot = page_snapshot_from_chunk(page_id, url, payload)
        snapshots.append(snapshot)
        for child in snapshot.get("child_pages", []):
            queue.append((child["id"], child["url"]))
    return snapshots


def write_page_markdowns(snapshots: list[dict]) -> None:
    path_by_id = {snapshot["page_id"]: rel(page_markdown_path(snapshot), PAGES_MD_ROOT) for snapshot in snapshots}
    for snapshot in snapshots:
        path = page_markdown_path(snapshot)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page_markdown(snapshot, path_by_id), encoding="utf-8")
        snapshot["local_markdown_path"] = rel(path)


def write_fetch_artifacts(snapshots: list[dict]) -> dict:
    ensure_dirs()
    write_page_markdowns(snapshots)
    attachments: list[dict] = []
    links: list[dict] = []
    for snapshot in snapshots:
        attachments.extend(snapshot.get("attachments", []))
        for link in snapshot.get("links", []):
            links.append({"page_id": snapshot["page_id"], "page_title": snapshot["title"], **link})
    links = dedupe_links(links)
    write_json(PAGES_JSON, {"generated_at": utc_now(), "count": len(snapshots), "pages": snapshots})
    write_json(ATTACHMENTS_JSON, {"generated_at": utc_now(), "count": len(attachments), "items": attachments})
    write_json(LINKS_JSON, {"generated_at": utc_now(), "count": len(links), "items": links})
    rows = build_source_manifest_rows(snapshots, attachments, [])
    write_source_manifest(rows)
    return {"page_count": len(snapshots), "attachment_count": len(attachments), "link_count": len(links)}


def load_snapshots_or_fetch() -> list[dict]:
    if PAGES_JSON.exists():
        payload = read_json(PAGES_JSON)
        assert isinstance(payload, dict)
        return list(payload.get("pages", []))
    snapshots = collect_wolai_pages([(MAIN_PAGE_ID, MAIN_URL), (DOC_PAGE_ID, DOC_URL)])
    write_fetch_artifacts(snapshots)
    return snapshots


def multipart_form_body(fields: dict[str, str]) -> tuple[bytes, str]:
    boundary = f"----SCSTWolai{int(time.time() * 1000)}"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        chunks.append(str(value).encode("utf-8"))
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), boundary


def get_signed_display_url(attachment: dict) -> str:
    body, boundary = multipart_form_body(signed_display_form_fields(attachment))
    request = urllib.request.Request(
        "https://api.wolai.com/v1/file/getSignedDisplayUrl",
        data=body,
        method="POST",
        headers={
            "User-Agent": UA,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Accept": "application/json, text/plain, */*",
        },
    )
    def run() -> dict:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(decode_http_body(response.read(), response.headers.get("Content-Encoding")))

    payload = call_with_retries(run)
    data = payload.get("data")
    if isinstance(data, str):
        return data
    if isinstance(data, dict):
        for key in ("url", "signedUrl", "signed_url", "downloadUrl", "download_url"):
            if data.get(key):
                return str(data[key])
    raise RuntimeError(f"Unable to find signed URL for attachment {attachment.get('block_id')}")


def local_attachment_path(attachment: dict) -> Path:
    name = safe_slug(str(attachment.get("alias") or attachment.get("block_id") or "attachment"), 120)
    suffix = Path(str(attachment.get("alias", ""))).suffix
    if suffix and not name.lower().endswith(suffix.lower()):
        name += suffix
    return ATTACHMENT_ROOT / name


def download_wolai_attachments() -> dict:
    ensure_dirs()
    snapshots = load_snapshots_or_fetch()
    attachments = [item for snapshot in snapshots for item in snapshot.get("attachments", [])]
    updated: list[dict] = []
    for attachment in attachments:
        current = dict(attachment)
        target = local_attachment_path(current)
        try:
            if target.exists() and target.stat().st_size == int(current.get("size_bytes") or 0):
                current["download_status"] = "cached"
            else:
                signed_url = get_signed_display_url(current)
                data = http_get_bytes(signed_url, timeout=600)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                current["download_status"] = "downloaded"
            current["local_raw_path"] = rel(target)
            current["size_bytes"] = target.stat().st_size
            current["sha256"] = sha256_file(target)
        except Exception as exc:  # noqa: BLE001 - keep going for remaining attachments.
            current["download_status"] = "failed"
            current["reason"] = str(exc)
        updated.append(current)
    write_json(ATTACHMENTS_JSON, {"generated_at": utc_now(), "count": len(updated), "items": updated})
    return {"attachment_count": len(updated), "status_counts": status_counts(updated, "download_status")}


def parse_baidu_share_metadata(html_text: str, share_url: str) -> dict:
    parsed = urllib.parse.urlparse(share_url)
    query = urllib.parse.parse_qs(parsed.query)
    access_code = first_scalar(query.get("pwd")) or BAIDU_ACCESS_CODE
    title_match = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.I | re.S)
    title = html.unescape(title_match.group(1).strip()) if title_match else ""
    json_match = re.search(r"locals\.mset\((\{.*?\})\)", html_text, re.S)
    local_data: dict = {}
    if json_match:
        try:
            local_data = json.loads(json_match.group(1))
        except json.JSONDecodeError:
            local_data = {}
    shareid = str(local_data.get("shareid") or "")
    share_uk = str(local_data.get("share_uk") or local_data.get("uk") or "")
    csrf = str(local_data.get("csrf") or "")
    if not shareid:
        match = re.search(r"shareid[\"']?\s*[:=]\s*[\"']?(\d+)", html_text)
        shareid = match.group(1) if match else ""
    if not share_uk:
        match = re.search(r"share_uk[\"']?\s*[:=]\s*[\"']?(\d+)", html_text)
        share_uk = match.group(1) if match else ""
    return {
        "share_url": share_url,
        "access_code": access_code,
        "title": title,
        "share_uk": share_uk,
        "shareid": shareid,
        "csrf_present": bool(csrf),
        "requires_login": "请输入提取码" in html_text or int(local_data.get("loginstate", 0) or 0) == 0,
        "download_status": "pending",
    }


def cookie_header_from_args(args: argparse.Namespace) -> str:
    if args.cookie_env:
        value = os.environ.get(args.cookie_env, "")
        if value:
            return value
    if args.cookie_file:
        path = Path(args.cookie_file)
        if path.exists():
            return path.read_text(encoding="utf-8").strip()
    if args.browser_profile:
        # Browser profiles store encrypted cookies; this script avoids extracting
        # browser secrets directly. Export cookies to BAIDU_COOKIE or a file.
        return ""
    return ""


def baidu_surl(share_url: str) -> str:
    match = re.search(r"/s/1?([A-Za-z0-9_-]+)", share_url)
    return match.group(1) if match else ""


def open_with_cookies(cookie_header: str) -> urllib.request.OpenerDirector:
    cookie_jar = CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))
    opener.addheaders = [("User-Agent", UA), ("Cookie", cookie_header)]
    return opener


def baidu_request_json(opener: urllib.request.OpenerDirector, url: str, data: dict | None = None) -> dict:
    encoded = None
    method = "GET"
    headers = {"User-Agent": UA, "Accept": "application/json, text/plain, */*"}
    if data is not None:
        encoded = urllib.parse.urlencode(data).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        method = "POST"
    request = urllib.request.Request(url, data=encoded, method=method, headers=headers)
    with opener.open(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def baidu_list_files(opener: urllib.request.OpenerDirector, meta: dict, path: str = "/") -> list[dict]:
    params = {
        "uk": meta.get("share_uk", ""),
        "shareid": meta.get("shareid", ""),
        "order": "other",
        "desc": "1",
        "showempty": "0",
        "web": "1",
        "page": "1",
        "num": "100",
        "dir": path,
    }
    url = "https://pan.baidu.com/share/list?" + urllib.parse.urlencode(params)
    payload = baidu_request_json(opener, url)
    records = payload.get("list", []) if isinstance(payload, dict) else []
    items: list[dict] = []
    for record in records:
        is_dir = int(record.get("isdir", 0) or 0) == 1
        item = {
            "server_filename": record.get("server_filename", ""),
            "path": record.get("path", ""),
            "size_bytes": int(record.get("size", 0) or 0),
            "is_dir": is_dir,
            "fs_id": str(record.get("fs_id", "")),
            "md5": record.get("md5", ""),
            "dlink": record.get("dlink", ""),
            "download_status": "pending",
            "local_raw_path": "",
            "sha256": "",
        }
        items.append(item)
        if is_dir:
            items.extend(baidu_list_files(opener, meta, str(record.get("path", ""))))
    return items


def download_baidu_share(args: argparse.Namespace) -> dict:
    ensure_dirs()
    html_text = http_get_bytes(BAIDU_SHARE_URL, timeout=60).decode("utf-8", errors="replace")
    (BAIDU_RAW_ROOT / "share_landing.html").write_text(html_text, encoding="utf-8")
    meta = parse_baidu_share_metadata(html_text, BAIDU_SHARE_URL)
    cookie_header = cookie_header_from_args(args)
    if not cookie_header:
        manifest = {
            "generated_at": utc_now(),
            "share": {**meta, "download_status": "blocked-missing-cookie"},
            "items": [],
            "notes": [
                f"Provide a logged-in Baidu cookie through {args.cookie_env} or --cookie-file, then rerun download-baidu.",
                "No cookie, BDUSS, or signed URL is written to this manifest.",
            ],
        }
        write_json(BAIDU_MANIFEST, manifest)
        return {"status": "blocked-missing-cookie", "item_count": 0, "manifest": rel(BAIDU_MANIFEST)}

    opener = open_with_cookies(cookie_header)
    surl = baidu_surl(BAIDU_SHARE_URL)
    verify_url = (
        "https://pan.baidu.com/share/verify?"
        + urllib.parse.urlencode(
            {
                "surl": surl,
                "t": str(int(time.time() * 1000)),
                "channel": "chunlei",
                "web": "1",
                "app_id": "250528",
                "bdstoken": "",
                "clienttype": "0",
            }
        )
    )
    verify = baidu_request_json(opener, verify_url, {"pwd": meta["access_code"], "vcode": "", "vcode_str": ""})
    meta["verify_errno"] = verify.get("errno") if isinstance(verify, dict) else "unknown"
    items = baidu_list_files(opener, meta) if str(meta["verify_errno"]) in {"0", "-9", "None"} else []
    file_root = OUTPUT_ROOT / "baidu_files"
    downloaded: list[dict] = []
    for item in items:
        current = dict(item)
        if current["is_dir"]:
            current["download_status"] = "directory"
            downloaded.append(current)
            continue
        dlink = current.get("dlink")
        if not dlink:
            current["download_status"] = "blocked-no-direct-link"
            downloaded.append(current)
            continue
        target = file_root / safe_slug(str(current.get("server_filename") or current.get("fs_id")), 160)
        try:
            request = urllib.request.Request(dlink, headers={"User-Agent": UA, "Cookie": cookie_header})
            with urllib.request.urlopen(request, timeout=900) as response:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(response.read())
            current["download_status"] = "downloaded"
            current["local_raw_path"] = rel(target)
            current["size_bytes"] = target.stat().st_size
            current["sha256"] = sha256_file(target)
        except Exception as exc:  # noqa: BLE001
            current["download_status"] = "failed"
            current["reason"] = str(exc)
        downloaded.append(current)
    manifest = {"generated_at": utc_now(), "share": {**meta, "download_status": "fetched"}, "items": downloaded}
    write_json(BAIDU_MANIFEST, manifest)
    return {"status": "fetched", "item_count": len(downloaded), "manifest": rel(BAIDU_MANIFEST)}


def status_counts(rows: Iterable[dict], field: str = "status") -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        status = str(row.get(field, "unknown"))
        counts[status] = counts.get(status, 0) + 1
    return dict(sorted(counts.items()))


def find_mineru_script() -> Path | None:
    candidates = [
        Path.home() / ".codex" / "skills" / "mineru" / "skills" / "mineru" / "scripts" / "mineru.py",
        Path.home() / ".codex" / "skills" / "mineru" / "scripts" / "mineru.py",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def run_mineru_pdf(path: Path, output_dir: Path, timeout: int = 1800) -> dict:
    mineru = find_mineru_script()
    if not mineru:
        return {"status": "skipped", "reason": "MinerU script not found"}
    if not os.environ.get("MINERU_TOKEN"):
        return {"status": "skipped", "reason": "MINERU_TOKEN is not present"}
    output_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        str(mineru),
        str(path),
        "--output",
        str(output_dir),
        "--api",
        "standard",
        "--engine",
        "cloud",
        "--workers",
        "2",
        "--split",
        "--chunk",
        "--resume",
        "--json",
    ]
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    completed = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    markdown_outputs = sorted(output_dir.rglob("*.md"))
    if markdown_outputs:
        return {"status": "converted", "markdown_outputs": [rel(item) for item in markdown_outputs], "returncode": completed.returncode}
    return {"status": "failed", "returncode": completed.returncode, "stderr_tail": completed.stderr[-1200:]}


def run_command_with_timeout(cmd: list[str], timeout_seconds: float = 120) -> dict:
    try:
        completed = subprocess.run(
            cmd,
            cwd=str(ROOT),
            capture_output=True,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return {"status": "failed-timeout", "stdout": stdout, "stderr": stderr}
    stdout = completed.stdout.decode("utf-8", errors="replace") if isinstance(completed.stdout, bytes) else completed.stdout
    stderr = completed.stderr.decode("utf-8", errors="replace") if isinstance(completed.stderr, bytes) else completed.stderr
    return {"status": "completed", "returncode": completed.returncode, "stdout": stdout, "stderr": stderr}


def markitdown_convert(path: Path, timeout_seconds: float = 120) -> tuple[str, str]:
    code = (
        "import sys\n"
        "try:\n"
        "    from markitdown import MarkItDown\n"
        "except Exception as exc:\n"
        "    print(f'blocked-missing-markitdown: {exc}', file=sys.stderr)\n"
        "    raise SystemExit(2)\n"
        "try:\n"
        "    result = MarkItDown().convert(sys.argv[1])\n"
        "    sys.stdout.buffer.write((result.text_content or '').encode('utf-8'))\n"
        "except Exception as exc:\n"
        "    print(f'failed: {exc}', file=sys.stderr)\n"
        "    raise SystemExit(1)\n"
    )
    completed = run_command_with_timeout([sys.executable, "-c", code, str(path)], timeout_seconds=timeout_seconds)
    if completed["status"] == "failed-timeout":
        return "", "failed-timeout"
    if completed.get("returncode") == 0:
        return str(completed.get("stdout", "")), "converted"
    stderr = str(completed.get("stderr", "")).strip()
    return "", stderr.splitlines()[-1] if stderr else f"failed-returncode-{completed.get('returncode')}"


MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[([^\]\n]+)\]\(([^)\n]+)\)")


def normalize_markdown_links(markdown: str, base_url: str) -> str:
    def replace(match: re.Match) -> str:
        label = match.group(1)
        target = match.group(2).strip()
        if target.startswith(("http://", "https://", "mailto:", "#")) or not base_url:
            return match.group(0)
        if target.startswith("//"):
            target = "https:" + target
        elif target.startswith("/"):
            target = urllib.parse.urljoin(base_url, target)
        return f"[{label}]({target})"

    return MARKDOWN_LINK_RE.sub(replace, markdown)


def source_base_url(path: Path) -> str:
    parts = set(path.parts)
    if "baidu" in parts or path.name == "share_landing.html":
        return "https://pan.baidu.com"
    if "wolai_sp00" in parts and "html" in parts:
        return "https://www.wolai.com"
    return ""


def conversion_candidates() -> list[Path]:
    candidates: list[Path] = []
    for root in (ATTACHMENT_ROOT, OUTPUT_ROOT / "baidu_files", RAW_ROOT):
        if root.exists():
            for path in root.rglob("*"):
                if path.is_file() and path.suffix.lower() in CONVERTIBLE_EXTENSIONS:
                    candidates.append(path)
    return sorted(set(candidates))


def convert_one_material(path: Path, output_root: Path, pdf_markitdown: bool = False) -> dict:
    rel_source = rel(path)
    out = output_root / f"{safe_slug(path.stem, 120)}_{hashlib.sha1(rel_source.encode('utf-8')).hexdigest()[:8]}.md"
    record = {
        "source_path": rel_source,
        "local_markdown_path": rel(out),
        "converter": "",
        "conversion_status": "pending",
        "sha256": sha256_file(path),
        "size_bytes": path.stat().st_size,
    }
    if path.suffix.lower() == ".json":
        text = path.read_text(encoding="utf-8", errors="replace")
        try:
            parsed = json.loads(text)
            text = json.dumps(parsed, ensure_ascii=False, indent=2)
        except json.JSONDecodeError:
            pass
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f"# {path.name}\n\n```json\n{text.rstrip()}\n```\n", encoding="utf-8")
        record["converter"] = "json-direct"
        record["conversion_status"] = "converted"
        return record
    if path.suffix.lower() == ".pdf":
        mineru_result = run_mineru_pdf(path, output_root / f"{safe_slug(path.stem, 80)}_mineru")
        record["converter"] = "MinerU"
        if mineru_result.get("status") == "converted":
            record["conversion_status"] = "converted"
            record["markdown_outputs"] = mineru_result.get("markdown_outputs", [])
            return record
        record["mineru_status"] = mineru_result
        if not pdf_markitdown:
            record["conversion_status"] = "blocked-pdf-fallback-disabled"
            return record
    markdown, status = markitdown_convert(path, timeout_seconds=45)
    record["converter"] = "MarkItDown"
    record["conversion_status"] = status
    if markdown:
        markdown = normalize_markdown_links(markdown, source_base_url(path))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(markdown.rstrip() + "\n", encoding="utf-8")
    return record


def convert_materials(pdf_markitdown: bool = False) -> dict:
    ensure_dirs()
    snapshots = load_snapshots_or_fetch()
    write_page_markdowns(snapshots)
    records: list[dict] = []
    for path in conversion_candidates():
        if MARKDOWN_ROOT in path.parents:
            continue
        record = convert_one_material(path, CONVERTED_ROOT, pdf_markitdown=pdf_markitdown)
        records.append(record)
    write_json(CONVERSION_MANIFEST, {"generated_at": utc_now(), "count": len(records), "items": records})
    return {"converted_count": sum(1 for item in records if item["conversion_status"] == "converted"), "total_count": len(records)}


def keyword_counts(snapshots: list[dict], rules: dict[str, tuple[str, ...]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    text = "\n".join(page_markdown(snapshot) for snapshot in snapshots).lower()
    for label, keywords in rules.items():
        count = sum(text.count(keyword.lower()) for keyword in keywords)
        if count:
            counts[label] = count
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def code_records_from_downloads() -> list[dict]:
    records: list[dict] = []
    roots = [OUTPUT_ROOT / "baidu_files", ATTACHMENT_ROOT]
    for root in roots:
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.suffix.lower() in CODE_EXTENSIONS:
                lower = path.name.lower()
                language = "python" if path.suffix.lower() in {".py", ".ipynb"} else "r" if path.suffix.lower() in {".r", ".rmd"} else "shell"
                framework = "scanpy" if "scanpy" in lower or path.suffix.lower() == ".py" else "seurat" if "seurat" in lower or path.suffix.lower() in {".r", ".rmd"} else "unknown"
                records.append(
                    {
                        "path": rel(path),
                        "language": language,
                        "framework": framework,
                        "purpose": classify_task(path.name),
                        "validation_status": "needs_review",
                    }
                )
    return records


def classify_task(text: str) -> str:
    lowered = text.lower()
    for task, keywords in TASK_RULES.items():
        if any(keyword.lower() in lowered for keyword in keywords):
            return task
    return "source-snippet"


def build_source_manifest_rows(snapshots: list[dict], attachments: list[dict], baidu_items: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for snapshot in snapshots:
        rows.append(
            {
                "source_id": snapshot["source_id"],
                "source_url": snapshot["source_url"],
                "source_kind": snapshot["source_kind"],
                "title": snapshot["title"],
                "parent_id": snapshot.get("parent_id", ""),
                "local_raw_path": snapshot.get("local_raw_path", ""),
                "local_markdown_path": snapshot.get("local_markdown_path", ""),
                "download_status": snapshot.get("download_status", "fetched"),
                "conversion_status": snapshot.get("conversion_status", "converted"),
                "size_bytes": snapshot.get("size_bytes", 0),
                "sha256": snapshot.get("sha256", ""),
                "claims": json.dumps(snapshot.get("claims", []), ensure_ascii=False),
                "relations": json.dumps(snapshot.get("relations", []), ensure_ascii=False),
            }
        )
    for attachment in attachments:
        rows.append(
            {
                "source_id": str(attachment.get("block_id", "")),
                "source_url": str(attachment.get("object_path", "")),
                "source_kind": "wolai-attachment",
                "title": str(attachment.get("alias", "")),
                "parent_id": str(attachment.get("page_id", "")),
                "local_raw_path": str(attachment.get("local_raw_path", "")),
                "local_markdown_path": "",
                "download_status": str(attachment.get("download_status", "pending")),
                "conversion_status": "pending",
                "size_bytes": str(attachment.get("size_bytes", 0)),
                "sha256": str(attachment.get("sha256", "")),
                "claims": "[]",
                "relations": json.dumps([{"type": "derived_from", "target": str(attachment.get("page_id", ""))}], ensure_ascii=False),
            }
        )
    for item in baidu_items:
        rows.append(
            {
                "source_id": str(item.get("fs_id", item.get("path", ""))),
                "source_url": BAIDU_SHARE_URL,
                "source_kind": "baidu-netdisk-item",
                "title": str(item.get("server_filename", item.get("path", ""))),
                "parent_id": "baidu-share",
                "local_raw_path": str(item.get("local_raw_path", "")),
                "local_markdown_path": "",
                "download_status": str(item.get("download_status", "pending")),
                "conversion_status": "pending",
                "size_bytes": str(item.get("size_bytes", 0)),
                "sha256": str(item.get("sha256", "")),
                "claims": "[]",
                "relations": json.dumps([{"type": "derived_from", "target": BAIDU_SHARE_URL}], ensure_ascii=False),
            }
        )
    return rows


def write_source_manifest(rows: list[dict]) -> None:
    write_json(SOURCE_MANIFEST_JSON, {"generated_at": utc_now(), "count": len(rows), "items": rows})
    SOURCE_MANIFEST_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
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
    with SOURCE_MANIFEST_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_source_summary_markdown(
    *,
    snapshots: list[dict],
    source_count: int,
    attachment_count: int,
    baidu_status: str,
    today_value: str | None = None,
) -> str:
    today_value = today_value or today()
    return "\n".join(
        [
            "---",
            "title: wolai SP00 空间转录组课程",
            f"created: {today_value}",
            "type: source-summary",
            "status: generated",
            "topics: [spatial-transcriptomics, wolai, training, SP00]",
            "source_files:",
            "  - materials/raw/wolai_sp00",
            "  - materials/markdown/wolai_sp00/source_manifest.json",
            "related:",
            "  - ../../materials/markdown/wolai_sp00/_index.md",
            "wiki_role: source-summary",
            f"source_count: {source_count}",
            f"last_reviewed: {today_value}",
            "claims: []",
            "relations:",
            "  - type: derived_from",
            f"    target: {MAIN_URL}",
            "  - type: derived_from",
            f"    target: {DOC_URL}",
            "---",
            "",
            "# wolai SP00 空间转录组课程",
            "",
            "## 定位",
            "",
            "这批资料是果子学生信 SP00 空间转录组课程的 wolai 公告、课程大纲、课次页面、附件和百度网盘配套资料的来源层。它用于 SCST 后续构建空间转录组在线教材与代码素材库。",
            "",
            "## 入库状态",
            "",
            f"- wolai 页面数量：{len(snapshots)}",
            f"- source manifest 记录：{source_count}",
            f"- wolai 附件数量：{attachment_count}",
            f"- 百度网盘状态：`{baidu_status}`",
            "",
            "## 主要课程入口",
            "",
            *[f"- [{snapshot['title']}](../../{snapshot['local_markdown_path']})" for snapshot in snapshots[:12]],
            "",
            "## 使用边界",
            "",
            "- wolai API JSON 与 HTML 快照是 provenance 层，不进行人工改写。",
            "- Markdown 是解析层，不等同于人工审校教材。",
            "- 网盘下载内容、大附件和运行输出默认 local-only。",
            "- 课程代码和文档只作为 source snippet 或 pattern seed；尚未作为本地可复现实例运行。",
            "",
        ]
    )


def build_method_map_markdown(snapshots: list[dict], today_value: str | None = None) -> str:
    today_value = today_value or today()
    method_counts = keyword_counts(snapshots, METHOD_RULES)
    task_counts = keyword_counts(snapshots, TASK_RULES)
    lines = [
        "---",
        "title: wolai SP00 空间转录组方法图谱",
        f"created: {today_value}",
        "type: method-note",
        "status: generated",
        "topics: [spatial-transcriptomics, method-map, wolai-sp00]",
        "source_files: [materials/markdown/wolai_sp00/wolai_pages.json]",
        "related:",
        "  - ../sources/Wolai_SP00_Spatial.md",
        "wiki_role: method",
        f"source_count: {len(snapshots)}",
        f"last_reviewed: {today_value}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../../materials/markdown/wolai_sp00/wolai_pages.json",
        "---",
        "",
        "# wolai SP00 空间转录组方法图谱",
        "",
        "## 方法与平台关键词",
        "",
        "| Method | Count |",
        "|:---|---:|",
    ]
    lines.extend(f"| `{label}` | {count} |" for label, count in method_counts.items())
    lines.extend(["", "## 任务关键词", "", "| Task | Count |", "|:---|---:|"])
    lines.extend(f"| `{label}` | {count} |" for label, count in task_counts.items())
    lines.extend(["", "## 三行模型定位", "", "- FASTQ-to-count：课程大纲提到平台相关上游流程，但当前抓取层不包含本地 runner。", "- Post-count QC/annotation/UMAP：涉及 Seurat、Scanpy、AnnData、SpatialExperiment、SpatialData 等对象与生态。", "- Downstream statistics：重点包括 niche、空间可视化、LR/communication、多切片整合、GEO 数据可用性判断。", ""])
    return "\n".join(lines)


def build_case_catalog_markdown(snapshots: list[dict], today_value: str | None = None) -> str:
    today_value = today_value or today()
    lesson_pages = [snapshot for snapshot in snapshots if "第" in snapshot.get("title", "") or "课程" in snapshot.get("title", "")]
    lines = [
        "---",
        "title: wolai SP00 空间转录组候选案例目录",
        f"created: {today_value}",
        "type: example-case",
        "status: generated",
        "topics: [spatial-transcriptomics, examples, wolai-sp00]",
        "source_files: [materials/markdown/wolai_sp00/wolai_pages.json]",
        "related:",
        "  - ../knowledge/sources/Wolai_SP00_Spatial.md",
        "wiki_role: example",
        f"source_count: {len(lesson_pages)}",
        f"last_reviewed: {today_value}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../materials/markdown/wolai_sp00/wolai_pages.json",
        "---",
        "",
        "# wolai SP00 空间转录组候选案例目录",
        "",
        "本页只列候选案例，不表示代码或数据已经本地跑通。",
        "",
    ]
    for snapshot in lesson_pages:
        lines.append(f"- [{snapshot['title']}](../{snapshot['local_markdown_path']})：候选课程案例，需补充公开数据、环境、runner 和 smoke test 后才能升级为 runnable example。")
    lines.append("")
    return "\n".join(lines)


def build_code_patterns_markdown(code_records: list[dict], snapshots: list[dict], today_value: str | None = None) -> str:
    today_value = today_value or today()
    lines = [
        "---",
        "title: wolai SP00 空间转录组代码模式种子",
        f"created: {today_value}",
        "type: code-pattern",
        "status: generated",
        "topics: [spatial-transcriptomics, code-patterns, wolai-sp00]",
        "source_files: [materials/markdown/wolai_sp00/source_manifest.json]",
        "related:",
        "  - ../knowledge/methods/wolai_sp00_method_map.md",
        "wiki_role: code",
        f"source_count: {len(code_records)}",
        f"last_reviewed: {today_value}",
        "claims: []",
        "relations:",
        "  - type: derived_from",
        "    target: ../materials/markdown/wolai_sp00/source_manifest.json",
        "---",
        "",
        "# wolai SP00 空间转录组代码模式种子",
        "",
        "当前代码材料只作为 pattern seed；没有 runner 与 smoke test 时保持 `needs_review`。",
        "",
        "## 候选代码文件",
        "",
        "| Path | Language | Framework | Purpose | Validation |",
        "|:---|:---|:---|:---|:---|",
    ]
    if code_records:
        for record in code_records:
            lines.append(f"| `{record['path']}` | `{record['language']}` | `{record['framework']}` | `{record['purpose']}` | `{record['validation_status']}` |")
    else:
        lines.append("| - | - | - | - | no downloaded code files yet |")
    lines.extend(["", "## 优先提炼方向", ""])
    for label, count in list(keyword_counts(snapshots, TASK_RULES).items())[:12]:
        lines.append(f"- `{label}`：来自 wolai 课程页面关键词，出现 {count} 次；后续从网盘代码或课件中提炼最小模式。")
    lines.append("")
    return "\n".join(lines)


def write_flashcards(snapshots: list[dict]) -> int:
    target = ROOT / "flashcards" / "wolai_sp00_seed_cards.tsv"
    rows = [("id", "front", "back", "tags", "source")]
    idx = 1
    for label, count in list(keyword_counts(snapshots, METHOD_RULES).items())[:30]:
        rows.append((f"wolai-sp00-method-{idx:03d}", f"{label} 在 SP00 空间转录组课程中关联什么？", f"出现 {count} 次；回到 wolai_sp00_method_map.md 查看对应平台、任务和来源页面。", "wolai-sp00;method", "materials/markdown/wolai_sp00/wolai_pages.json"))
        idx += 1
    for label, count in list(keyword_counts(snapshots, TASK_RULES).items())[:30]:
        rows.append((f"wolai-sp00-task-{idx:03d}", f"{label} 进入可复用案例前需要什么证据？", f"出现 {count} 次；需要公开数据、环境、runner 和 smoke test，不能直接视为已验证。", "wolai-sp00;task", "materials/markdown/wolai_sp00/wolai_pages.json"))
        idx += 1
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerows(rows)
    return len(rows) - 1


def replace_or_append_table_row(path: Path, link: str, type_name: str, desc: str, source: str, external: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    row = f"| {link} | {type_name} | {desc} | {source} | {external} |"
    lines = [line for line in text.splitlines() if link not in line]
    lines.append(row)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def update_indexes() -> None:
    replace_or_append_table_row(
        ROOT / "materials" / "markdown" / "_index.md",
        "[wolai_sp00/_index.md](wolai_sp00/_index.md)",
        "source-index",
        "wolai SP00 空间转录组课程页面、附件、网盘 manifest 与派生 Markdown。",
        "`materials/raw/wolai_sp00/`",
        "wolai + Baidu Netdisk",
    )
    replace_or_append_table_row(
        ROOT / "knowledge" / "sources" / "_index.md",
        "[Wolai_SP00_Spatial.md](Wolai_SP00_Spatial.md)",
        "source-summary",
        "wolai SP00 空间转录组课程来源、入库状态和使用边界。",
        "`materials/raw/wolai_sp00/`",
        MAIN_URL,
    )
    replace_or_append_table_row(
        ROOT / "knowledge" / "methods" / "_index.md",
        "[wolai_sp00_method_map.md](wolai_sp00_method_map.md)",
        "method-note",
        "从 wolai SP00 空间转录组课程页面抽取的平台、任务和方法图谱。",
        "`materials/markdown/wolai_sp00/wolai_pages.json`",
        "wolai",
    )
    replace_or_append_table_row(
        ROOT / "examples" / "_index.md",
        "[wolai_sp00_case_catalog.md](wolai_sp00_case_catalog.md)",
        "example-case",
        "wolai SP00 空间转录组课程候选案例目录，未声明本地跑通。",
        "`materials/markdown/wolai_sp00/wolai_pages.json`",
        "wolai",
    )
    replace_or_append_table_row(
        ROOT / "patterns" / "_index.md",
        "[wolai_sp00_code_patterns.md](wolai_sp00_code_patterns.md)",
        "code-pattern",
        "wolai SP00 网盘与页面材料的代码模式种子。",
        "`materials/markdown/wolai_sp00/source_manifest.json`",
        "wolai + Baidu Netdisk",
    )
    replace_or_append_table_row(
        ROOT / "flashcards" / "_index.md",
        "[wolai_sp00_seed_cards.tsv](wolai_sp00_seed_cards.tsv)",
        "flashcard-index",
        "wolai SP00 空间转录组方法与任务检索卡。",
        "`materials/markdown/wolai_sp00/wolai_pages.json`",
        "wolai",
    )


def write_materials_index(snapshots: list[dict], attachments: list[dict], baidu_status: str) -> None:
    lines = [
        "# wolai SP00 空间转录组素材索引",
        "",
        f"- Generated at: {utc_now()}",
        f"- wolai pages: {len(snapshots)}",
        f"- wolai attachments: {len(attachments)}",
        f"- Baidu Netdisk status: `{baidu_status}`",
        "",
        "## Pages",
        "",
    ]
    for snapshot in snapshots:
        lines.append(f"- [{snapshot['title']}](pages/{page_markdown_path(snapshot).name})")
    lines.extend(["", "## Core manifests", "", "- [source_manifest.json](source_manifest.json)", "- [wolai_pages.json](wolai_pages.json)", "- [attachments.json](attachments.json)", "- [external_links.json](external_links.json)", ""])
    (MARKDOWN_ROOT / "_index.md").write_text("\n".join(lines), encoding="utf-8")


def append_log(summary: dict) -> None:
    path = ROOT / "log.md"
    marker = f"## [{today()}] ingest | wolai SP00 空间转录组课程素材入库"
    text = path.read_text(encoding="utf-8") if path.exists() else "# Log\n"
    if marker in text:
        text = text.split(marker, 1)[0].rstrip() + "\n"
    lines = [
        "",
        marker,
        "",
        f"- wolai 页面：{summary.get('page_count', 0)} 个，原始 API 位于 `materials/raw/wolai_sp00/pages/`。",
        f"- 附件：{summary.get('attachment_count', 0)} 个，下载状态 {summary.get('attachment_status_counts', {})}。",
        f"- 百度网盘：{summary.get('baidu_status', 'unknown')}，manifest 为 `outputs/wolai_sp00/baidu_download_manifest.json`。",
        f"- 派生层：`materials/markdown/wolai_sp00/`、`knowledge/sources/Wolai_SP00_Spatial.md`、`knowledge/methods/wolai_sp00_method_map.md`。",
        "- 边界：网盘下载内容、大附件和课程代码仍为 local-only/source snippet，未声明本地可复现。",
        "",
    ]
    path.write_text(text.rstrip() + "\n" + "\n".join(lines), encoding="utf-8")


def load_baidu_items() -> tuple[str, list[dict]]:
    if not BAIDU_MANIFEST.exists():
        return "not-run", []
    payload = read_json(BAIDU_MANIFEST)
    assert isinstance(payload, dict)
    share = payload.get("share", {})
    status = share.get("download_status", "unknown") if isinstance(share, dict) else "unknown"
    return str(status), list(payload.get("items", []))


def load_attachments() -> list[dict]:
    if not ATTACHMENTS_JSON.exists():
        return []
    payload = read_json(ATTACHMENTS_JSON)
    assert isinstance(payload, dict)
    return list(payload.get("items", []))


def write_catalogs() -> dict:
    ensure_dirs()
    snapshots = load_snapshots_or_fetch()
    attachments = load_attachments() or [item for snapshot in snapshots for item in snapshot.get("attachments", [])]
    baidu_status, baidu_items = load_baidu_items()
    rows = build_source_manifest_rows(snapshots, attachments, baidu_items)
    write_source_manifest(rows)
    write_materials_index(snapshots, attachments, baidu_status)
    (ROOT / "knowledge" / "sources" / "Wolai_SP00_Spatial.md").write_text(
        build_source_summary_markdown(
            snapshots=snapshots,
            source_count=len(rows),
            attachment_count=len(attachments),
            baidu_status=baidu_status,
        ),
        encoding="utf-8",
    )
    (ROOT / "knowledge" / "methods" / "wolai_sp00_method_map.md").write_text(build_method_map_markdown(snapshots), encoding="utf-8")
    (ROOT / "examples" / "wolai_sp00_case_catalog.md").write_text(build_case_catalog_markdown(snapshots), encoding="utf-8")
    code_records = code_records_from_downloads()
    (ROOT / "patterns" / "wolai_sp00_code_patterns.md").write_text(build_code_patterns_markdown(code_records, snapshots), encoding="utf-8")
    flashcard_count = write_flashcards(snapshots)
    update_indexes()
    summary = {
        "page_count": len(snapshots),
        "attachment_count": len(attachments),
        "attachment_status_counts": status_counts(attachments, "download_status"),
        "baidu_status": baidu_status,
        "source_manifest_rows": len(rows),
        "flashcard_count": flashcard_count,
    }
    append_log(summary)
    return summary


def inventory(write_manifest: bool = False) -> dict:
    snapshots = collect_wolai_pages([(MAIN_PAGE_ID, MAIN_URL), (DOC_PAGE_ID, DOC_URL)])
    summary = write_fetch_artifacts(snapshots)
    baidu_html = http_get_bytes(BAIDU_SHARE_URL, timeout=60).decode("utf-8", errors="replace")
    baidu_meta = parse_baidu_share_metadata(baidu_html, BAIDU_SHARE_URL)
    inventory_payload = {
        "generated_at": utc_now(),
        **summary,
        "baidu_share": baidu_meta,
        "entry_urls": [MAIN_URL, DOC_URL],
    }
    if write_manifest:
        write_json(MARKDOWN_ROOT / "inventory_manifest.json", inventory_payload)
    return inventory_payload


def command_inventory(args: argparse.Namespace) -> None:
    print(json.dumps(inventory(args.write_manifest), ensure_ascii=False, indent=2))


def command_fetch_wolai(args: argparse.Namespace) -> None:
    snapshots = collect_wolai_pages([(MAIN_PAGE_ID, MAIN_URL), (DOC_PAGE_ID, DOC_URL)], max_pages=args.max_pages)
    print(json.dumps(write_fetch_artifacts(snapshots), ensure_ascii=False, indent=2))


def command_download_attachments(args: argparse.Namespace) -> None:
    print(json.dumps(download_wolai_attachments(), ensure_ascii=False, indent=2))


def command_download_baidu(args: argparse.Namespace) -> None:
    print(json.dumps(download_baidu_share(args), ensure_ascii=False, indent=2))


def command_convert(args: argparse.Namespace) -> None:
    print(json.dumps(convert_materials(pdf_markitdown=args.pdf_markitdown), ensure_ascii=False, indent=2))


def command_catalog(args: argparse.Namespace) -> None:
    print(json.dumps(write_catalogs(), ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory_parser = subparsers.add_parser("inventory", help="Fetch wolai page tree and write source inventory.")
    inventory_parser.add_argument("--write-manifest", action="store_true")
    inventory_parser.set_defaults(func=command_inventory)

    fetch_parser = subparsers.add_parser("fetch-wolai", help="Fetch wolai API JSON, HTML snapshots, Markdown pages, links, and attachment manifest.")
    fetch_parser.add_argument("--max-pages", type=int, default=200)
    fetch_parser.set_defaults(func=command_fetch_wolai)

    attachments_parser = subparsers.add_parser("download-attachments", help="Download signed wolai attachment files.")
    attachments_parser.set_defaults(func=command_download_attachments)

    baidu_parser = subparsers.add_parser("download-baidu", help="Download or record Baidu Netdisk share contents with an authorized login cookie.")
    baidu_parser.add_argument("--cookie-env", default="BAIDU_COOKIE")
    baidu_parser.add_argument("--cookie-file", default="")
    baidu_parser.add_argument("--browser-profile", default="")
    baidu_parser.set_defaults(func=command_download_baidu)

    convert_parser = subparsers.add_parser("convert", help="Convert fetched/downloaded materials to Markdown where supported.")
    convert_parser.add_argument("--pdf-markitdown", action="store_true", help="Allow MarkItDown fallback for PDFs when MinerU is unavailable.")
    convert_parser.set_defaults(func=command_convert)

    catalog_parser = subparsers.add_parser("catalog", help="Write source summary, method map, examples, patterns, flashcards, indexes, and log.")
    catalog_parser.set_defaults(func=command_catalog)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
