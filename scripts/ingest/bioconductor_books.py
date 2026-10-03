"""Ingest Bioconductor OSTA/OSCA books into the SCIO material wiki.

Large raw artifacts stay under ``materials/raw``. Searchable Markdown, extracted
code metadata, pattern seeds, and flashcards are generated into wiki layers.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import http.client
import json
import os
import re
import shutil
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from bs4 import BeautifulSoup
from markdownify import markdownify as html_to_markdown


ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = ROOT / "materials" / "raw" / "bioconductor_books"
MARKDOWN_ROOT = ROOT / "materials" / "markdown" / "bioconductor_books"
ARCHIVES_DIR = RAW_ROOT / "archives"
EXTRACTED_DIR = RAW_ROOT / "extracted"
ASSETS_DIR = RAW_ROOT / "assets"

BIOC_VERSION = "3.23"
PACKAGE_BASE_URL = f"https://bioconductor.org/packages/{BIOC_VERSION}/books/src/contrib/"
PACKAGES_URL = urllib.parse.urljoin(PACKAGE_BASE_URL, "PACKAGES")
OSTA_RELEASE_URL = "https://bioconductor.org/books/release/OSTA/"
OSCA_RELEASE_URL = "https://bioconductor.org/books/release/OSCA/"

SOURCE_CONFIG = {
    "OSTA": {
        "packages": ["OSTA"],
        "roots": [OSTA_RELEASE_URL],
        "description": "Spatial transcriptomics analysis with Bioconductor",
    },
    "OSCA": {
        "packages": [
            "OSCA",
            "OSCA.intro",
            "OSCA.basic",
            "OSCA.advanced",
            "OSCA.multisample",
            "OSCA.workflows",
        ],
        "roots": [
            OSCA_RELEASE_URL,
            f"https://bioconductor.org/books/{BIOC_VERSION}/OSCA.intro/",
            f"https://bioconductor.org/books/{BIOC_VERSION}/OSCA.basic/",
            f"https://bioconductor.org/books/{BIOC_VERSION}/OSCA.advanced/",
            f"https://bioconductor.org/books/{BIOC_VERSION}/OSCA.multisample/",
            f"https://bioconductor.org/books/{BIOC_VERSION}/OSCA.workflows/",
        ],
        "description": "Single-cell analysis with Bioconductor",
    },
}

CODE_PURPOSE_RULES = [
    ("qc", ("quality", "perCellQCMetrics", "isOutlier", "quickPerCellQC", "addPerCellQC")),
    ("differential", ("findMarkers", "pseudoBulkDGE", "edgeR", "DESeq2", "differential")),
    ("load-data", ("read", "load", "TENx", "HDF5", "ExperimentHub", "SpatialExperiment", "SingleCellExperiment")),
    ("normalization", ("normalize", "logNormCounts", "computeSumFactors", "sizeFactors")),
    ("feature-selection", ("modelGeneVar", "getTopHVGs", "highly", "variance")),
    ("dimensionality-reduction", ("PCA", "runPCA", "runUMAP", "runTSNE", "reducedDim")),
    ("clustering", ("cluster", "graph", "buildSNNGraph", "walktrap", "clusterRows")),
    ("annotation", ("SingleR", "label", "marker", "annotat", "cell type")),
    ("spatial", ("spatial", "Visium", "spot", "imgData", "spatialCoords", "BayesSpace")),
    ("visualization", ("plot", "ggplot", "FeaturePlot", "plotSpatial", "plotReducedDim")),
    ("workflow", ("workflow", "pipeline", "BiocParallel", "params", "targets")),
]


@dataclass
class PackageRecord:
    package: str
    version: str
    license: str
    md5: str
    tarball_url: str
    source: str = "bioconductor-packages"


@dataclass
class ImageRecord:
    source: str
    page_slug: str
    alt: str
    src: str
    original_url: str
    local_asset_path: str


@dataclass
class CodeChunk:
    source: str
    page_slug: str
    page_title: str
    page_url: str
    chunk_id: str
    language: str
    purpose: str
    context_heading: str
    context_text: str
    code: str
    local_path: str


@dataclass
class PageContent:
    source: str
    title: str
    slug: str
    url: str
    markdown: str
    images: list[ImageRecord]
    code_chunks: list[CodeChunk]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def ensure_dirs() -> None:
    for path in (ARCHIVES_DIR, EXTRACTED_DIR, ASSETS_DIR, MARKDOWN_ROOT):
        path.mkdir(parents=True, exist_ok=True)


def request_url(url: str, *, method: str = "GET", headers: dict[str, str] | None = None) -> urllib.request.Request:
    final_headers = {"User-Agent": "SCIO-Bioconductor-ingest/0.1"}
    if headers:
        final_headers.update(headers)
    return urllib.request.Request(url, headers=final_headers, method=method)


def fetch_text(url: str, timeout: int = 90, attempts: int = 3) -> str:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request_url(url), timeout=timeout) as response:
                charset = response.headers.get_content_charset() or "utf-8"
                return response.read().decode(charset, errors="replace")
        except urllib.error.HTTPError:
            raise
        except (TimeoutError, urllib.error.URLError, http.client.IncompleteRead) as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(2 * attempt)
                continue
            raise
    if last_error:
        raise last_error
    raise RuntimeError(f"Unable to fetch {url}")


def fetch_head(url: str, timeout: int = 60) -> dict[str, str]:
    try:
        with urllib.request.urlopen(request_url(url, method="HEAD"), timeout=timeout) as response:
            return {key.lower(): value for key, value in response.headers.items()}
    except Exception:
        return {}


def parse_packages(text: str, base_url: str) -> dict[str, PackageRecord]:
    records: dict[str, PackageRecord] = {}
    current: dict[str, str] = {}
    last_key: str | None = None

    def flush() -> None:
        if not current.get("Package") or not current.get("Version"):
            return
        package = current["Package"].strip()
        version = current["Version"].strip()
        records[package] = PackageRecord(
            package=package,
            version=version,
            license=current.get("License", "").strip(),
            md5=current.get("MD5sum", "").strip(),
            tarball_url=urllib.parse.urljoin(base_url, f"{package}_{version}.tar.gz"),
        )

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            flush()
            current = {}
            last_key = None
            continue
        if line.startswith((" ", "\t")) and last_key:
            current[last_key] += " " + line.strip()
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        current[key] = value.strip()
        last_key = key
    flush()
    return records


def slugify(value: str) -> str:
    value = urllib.parse.unquote(value)
    value = re.sub(r"\.html?$", "", value)
    value = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip())
    value = re.sub(r"-+", "-", value).strip("-._").lower()
    return value or "index"


def page_slug_from_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if not parts:
        return "index"
    name = parts[-1]
    parent = parts[-2] if len(parts) > 1 else ""
    if url.endswith("/"):
        return slugify(name)
    if name.lower() in {"index.html", "index.htm"}:
        return slugify(parent)
    if parent.startswith(("OSCA", "OSCA.")):
        return f"{slugify(parent)}-{slugify(name)}"
    return slugify(name)


def normalize_url(url: str) -> str:
    if url.startswith("http://bioconductor.org/"):
        url = "https://" + url[len("http://") :]
    parsed = urllib.parse.urlparse(url)
    return urllib.parse.urlunparse(parsed._replace(fragment=""))


def discover_release_links(root_url: str) -> tuple[list[str], list[dict[str, str]]]:
    links: set[str] = set()
    issues: list[dict[str, str]] = []
    try:
        html = fetch_text(root_url)
    except urllib.error.HTTPError as exc:
        issues.append({"url": root_url, "status": f"http-{exc.code}", "error": str(exc)})
        return [], issues
    except Exception as exc:
        issues.append({"url": root_url, "status": "failed", "error": str(exc)})
        return [], issues

    root_url = normalize_url(root_url)
    links.add(root_url)
    parsed_root = urllib.parse.urlparse(root_url)
    root_prefix = f"{parsed_root.scheme}://{parsed_root.netloc}{parsed_root.path}"
    if not root_prefix.endswith("/"):
        root_prefix += "/"

    soup = BeautifulSoup(html, "lxml")
    for anchor in soup.find_all("a", href=True):
        absolute = normalize_url(urllib.parse.urljoin(root_url, anchor["href"].strip()))
        if not (absolute.endswith(".html") or absolute.endswith("/")):
            continue
        if absolute.startswith(root_prefix) or f"/books/{BIOC_VERSION}/OSCA" in absolute:
            links.add(absolute)
    return sorted(links), issues


def discover_manifest() -> dict:
    packages = parse_packages(fetch_text(PACKAGES_URL), PACKAGE_BASE_URL)
    selected: dict[str, dict] = {}
    missing_packages: list[str] = []
    for config in SOURCE_CONFIG.values():
        for package in config["packages"]:
            if package in selected:
                continue
            if package not in packages:
                missing_packages.append(package)
                continue
            if package.startswith("OSCA") and not packages[package].license:
                packages[package].license = "CC BY 4.0"
            selected[package] = asdict(packages[package])

    sources = {}
    for source, config in SOURCE_CONFIG.items():
        links: set[str] = set()
        issues: list[dict[str, str]] = []
        for root in config["roots"]:
            found, root_issues = discover_release_links(root)
            links.update(found)
            issues.extend(root_issues)
        sources[source] = {
            "description": config["description"],
            "packages": config["packages"],
            "roots": config["roots"],
            "release_links": sorted(links),
            "discovery_issues": issues,
        }

    return {
        "generated_at": utc_now(),
        "bioconductor_version": BIOC_VERSION,
        "package_index_url": PACKAGES_URL,
        "raw_root": RAW_ROOT.relative_to(ROOT).as_posix(),
        "markdown_root": MARKDOWN_ROOT.relative_to(ROOT).as_posix(),
        "packages": selected,
        "missing_packages": sorted(set(missing_packages)),
        "sources": sources,
        "notes": [
            "Raw archives, extracted package sources, and image mirrors are local provenance assets.",
            "Generated Markdown/code metadata are searchable SCIO wiki assets.",
        ],
    }


def write_manifest(manifest: dict) -> None:
    ensure_dirs()
    (MARKDOWN_ROOT / "source_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_manifest() -> dict:
    path = MARKDOWN_ROOT / "source_manifest.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    manifest = discover_manifest()
    write_manifest(manifest)
    return manifest


def md5sum(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_records_for_source(source: str) -> list[PackageRecord]:
    manifest = load_manifest()
    if source == "all":
        names = sorted(manifest.get("packages", {}).keys())
    else:
        names = SOURCE_CONFIG[source]["packages"]
    records = []
    for name in names:
        item = manifest.get("packages", {}).get(name)
        if not item:
            continue
        records.append(
            PackageRecord(
                package=item["package"],
                version=item["version"],
                license=item.get("license", ""),
                md5=item.get("md5", ""),
                tarball_url=item["tarball_url"],
                source=item.get("source", "bioconductor-packages"),
            )
        )
    return records


def copy_valid_cache(record: PackageRecord, target: Path, cache_root: Path | None) -> bool:
    if cache_root is None:
        return False
    candidate = cache_root / target.name
    if not candidate.exists():
        return False
    if record.md5 and md5sum(candidate) != record.md5:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(candidate, target)
    return True


def download_package(record: PackageRecord, *, dry_run: bool, cache_root: Path | None) -> dict:
    ensure_dirs()
    filename = Path(urllib.parse.urlparse(record.tarball_url).path).name
    archive_path = ARCHIVES_DIR / filename
    part_path = archive_path.with_suffix(archive_path.suffix + ".part")
    head = fetch_head(record.tarball_url)
    result = {
        "package": record.package,
        "version": record.version,
        "url": record.tarball_url,
        "archive_path": archive_path.relative_to(ROOT).as_posix(),
        "expected_md5": record.md5,
        "content_length": int(head.get("content-length", "0") or 0),
        "status": "dry-run" if dry_run else "pending",
    }
    if dry_run:
        return result
    if archive_path.exists() and (not record.md5 or md5sum(archive_path) == record.md5):
        result["status"] = "exists-valid"
        result["actual_md5"] = md5sum(archive_path)
        return result
    if copy_valid_cache(record, archive_path, cache_root):
        result["status"] = "copied-from-cache-valid"
        result["actual_md5"] = md5sum(archive_path)
        return result

    resume_at = part_path.stat().st_size if part_path.exists() else 0
    headers = {"Range": f"bytes={resume_at}-"} if resume_at else None
    mode = "ab" if resume_at else "wb"
    with urllib.request.urlopen(request_url(record.tarball_url, headers=headers), timeout=180) as response, part_path.open(mode) as output:
        if resume_at and response.status != 206:
            output.close()
            part_path.unlink(missing_ok=True)
            return download_package(record, dry_run=False, cache_root=cache_root)
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            output.write(chunk)
    part_path.replace(archive_path)
    actual = md5sum(archive_path)
    result["actual_md5"] = actual
    if record.md5 and actual != record.md5:
        result["status"] = "md5-mismatch"
        raise RuntimeError(f"MD5 mismatch for {archive_path}: expected {record.md5}, got {actual}")
    result["status"] = "downloaded-valid"
    return result


def safe_extract_tar(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tar:
        dest = destination.resolve()
        for member in tar.getmembers():
            target = (destination / member.name).resolve()
            try:
                target.relative_to(dest)
            except ValueError as exc:
                raise RuntimeError(f"Unsafe tar member path: {member.name}") from exc
        tar.extractall(destination)


def extract_archives(source: str) -> list[dict]:
    extracted = []
    for record in package_records_for_source(source):
        filename = Path(urllib.parse.urlparse(record.tarball_url).path).name
        archive = ARCHIVES_DIR / filename
        if not archive.exists():
            continue
        destination = EXTRACTED_DIR / f"{record.package}_{record.version}"
        if not destination.exists():
            safe_extract_tar(archive, destination)
        extracted.append(
            {
                "package": record.package,
                "version": record.version,
                "archive": archive.relative_to(ROOT).as_posix(),
                "extracted_to": destination.relative_to(ROOT).as_posix(),
            }
        )
    return extracted


def infer_code_language(code_node) -> str:
    classes: list[str] = []
    for node in (code_node, code_node.parent):
        if node:
            classes.extend(node.get("class", []))
    class_text = " ".join(classes).lower()
    code = code_node.get_text("\n")
    if "python" in class_text or re.search(r"^\s*(import|from)\s+\w+", code, flags=re.MULTILINE):
        return "python"
    if "bash" in class_text or re.search(r"^\s*(wget|curl|nextflow|snakemake)\b", code, flags=re.MULTILINE):
        return "bash"
    if "language-r" in class_text or re.search(r"(<-|library\(|BiocManager::|::)", code):
        return "r"
    return "text"


def classify_code_purpose(code: str, context: str = "") -> str:
    haystack = f"{context}\n{code}"
    for purpose, needles in CODE_PURPOSE_RULES:
        if any(needle.lower() in haystack.lower() for needle in needles):
            return purpose
    return "reference"


def nearest_heading(node) -> str:
    heading = node.find_previous(["h1", "h2", "h3", "h4", "h5", "h6"])
    return heading.get_text(" ", strip=True) if heading else ""


def nearest_context(node, limit: int = 360) -> str:
    pieces: list[str] = []
    for prev in node.find_all_previous(["p", "li"], limit=4):
        text = prev.get_text(" ", strip=True)
        if text:
            pieces.append(text)
    return " ".join(reversed(pieces))[:limit]


def rewrite_relative_links(main, page_url: str) -> None:
    for anchor in main.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href or href.startswith(("#", "http://", "https://", "mailto:", "tel:", "javascript:")):
            continue
        anchor["href"] = urllib.parse.urljoin(page_url, href)


def select_page_title(main, soup, fallback: str) -> str:
    headings = [node.get_text(" ", strip=True) for node in main.find_all(["h1", "h2"]) if node.get_text(" ", strip=True)]
    if len(headings) > 1 and "with bioconductor" in headings[0].lower():
        return headings[1]
    if headings:
        return headings[0]
    title_node = soup.find("title")
    return title_node.get_text(" ", strip=True) if title_node else fallback


def make_image_record(source: str, page_slug: str, page_url: str, img_node) -> ImageRecord:
    src = img_node.get("src", "").strip()
    original_url = urllib.parse.urljoin(page_url, src)
    filename = Path(urllib.parse.urlparse(original_url).path).name or f"{slugify(src)}.png"
    asset_rel = Path("materials") / "raw" / "bioconductor_books" / "assets" / source / page_slug / filename
    return ImageRecord(
        source=source,
        page_slug=page_slug,
        alt=img_node.get("alt", "").strip(),
        src=src,
        original_url=original_url,
        local_asset_path=asset_rel.as_posix(),
    )


def extract_page_content(html: str, page_url: str, source: str) -> PageContent:
    soup = BeautifulSoup(html, "lxml")
    main = soup.select_one("main#quarto-document-content") or soup.select_one("main") or soup.body or soup
    for selector in ("script", "style", "nav", ".sidebar", ".toc-actions", ".margin-sidebar", ".chapter-nav"):
        for node in main.select(selector):
            node.decompose()
    rewrite_relative_links(main, page_url)
    slug = page_slug_from_url(page_url)
    title = select_page_title(main, soup, slug)
    images = [make_image_record(source, slug, page_url, img) for img in main.find_all("img") if img.get("src")]

    code_chunks: list[CodeChunk] = []
    for idx, code_node in enumerate(main.select("pre code"), start=1):
        code = code_node.get_text("\n").strip("\n")
        if not code:
            continue
        heading = nearest_heading(code_node)
        context = nearest_context(code_node)
        language = infer_code_language(code_node)
        ext = {"r": "R", "python": "py", "bash": "sh"}.get(language, "txt")
        chunk_id = f"{slug}-chunk-{idx:03d}"
        local_path = (
            Path("materials")
            / "markdown"
            / "bioconductor_books"
            / source
            / "code"
            / slug
            / f"{chunk_id}.{ext}"
        ).as_posix()
        code_chunks.append(
            CodeChunk(
                source=source,
                page_slug=slug,
                page_title=title,
                page_url=page_url,
                chunk_id=chunk_id,
                language=language,
                purpose=classify_code_purpose(code, f"{heading} {context}"),
                context_heading=heading,
                context_text=context,
                code=code,
                local_path=local_path,
            )
        )
    markdown = html_to_markdown(str(main), heading_style="ATX").strip() + "\n"
    return PageContent(source=source, title=title, slug=slug, url=page_url, markdown=markdown, images=images, code_chunks=code_chunks)


def download_image(image: ImageRecord) -> str:
    target = ROOT / image.local_asset_path
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.stat().st_size > 0:
        return "exists"
    try:
        with urllib.request.urlopen(request_url(image.original_url), timeout=120) as response, target.open("wb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
        return "downloaded"
    except Exception as exc:
        target.with_suffix(target.suffix + ".download_error.txt").write_text(f"{image.original_url}\n{exc}\n", encoding="utf-8")
        return "failed"


def rewrite_images(markdown: str, images: Iterable[ImageRecord], markdown_dir: Path) -> str:
    rewritten = markdown
    for image in images:
        replacement = os.path.relpath(ROOT / image.local_asset_path, markdown_dir).replace("\\", "/")
        candidates = {image.src, image.original_url, urllib.parse.quote(image.src), urllib.parse.quote(image.original_url, safe="/:")}
        for candidate in candidates:
            rewritten = rewritten.replace(f"]({candidate})", f"]({replacement})")
            rewritten = rewritten.replace(f"](<{candidate}>)", f"]({replacement})")
    return rewritten


def get_page_urls(source: str, limit_pages: int | None = None) -> list[str]:
    manifest = load_manifest()
    urls = manifest.get("sources", {}).get(source, {}).get("release_links", [])
    urls = [url for url in urls if url.endswith(".html") or url.endswith("/")]
    seen: set[str] = set()
    seen_slugs: set[str] = set()
    ordered: list[str] = []
    for url in sorted(urls):
        normalized = normalize_url(url)
        if normalized in seen:
            continue
        slug = page_slug_from_url(normalized)
        if slug in seen_slugs:
            continue
        seen.add(normalized)
        seen_slugs.add(slug)
        ordered.append(normalized)
    return ordered[:limit_pages] if limit_pages else ordered


def reset_outputs(sources: Iterable[str]) -> None:
    for path in (MARKDOWN_ROOT / "code_snippets.jsonl", MARKDOWN_ROOT / "image_manifest.csv"):
        path.unlink(missing_ok=True)
    for source in sources:
        source_root = MARKDOWN_ROOT / source
        for child in ("pages", "code"):
            target = source_root / child
            if target.exists():
                shutil.rmtree(target)
        (source_root / "chapter_index.json").unlink(missing_ok=True)


def write_page_outputs(page: PageContent, *, fetch_images: bool) -> tuple[list[dict], list[dict]]:
    page_dir = MARKDOWN_ROOT / page.source / "pages"
    page_dir.mkdir(parents=True, exist_ok=True)

    image_rows: list[dict] = []
    available_images: list[ImageRecord] = []
    for image in page.images:
        status = download_image(image) if fetch_images else "listed"
        if status in {"downloaded", "exists"}:
            available_images.append(image)
        image_rows.append(
            {
                "source": image.source,
                "page_slug": image.page_slug,
                "alt": image.alt,
                "original_url": image.original_url,
                "local_asset_path": image.local_asset_path,
                "download_status": status,
            }
        )

    markdown = rewrite_images(page.markdown, available_images, page_dir)
    header = (
        "---\n"
        f"title: {json.dumps(page.title, ensure_ascii=False)}\n"
        f"created: {today()}\n"
        "type: source-summary\n"
        "status: generated\n"
        f"topics: [{page.source.lower()}, bioconductor]\n"
        f"source_files: [{page.url}]\n"
        "related: []\n"
        "wiki_role: source-summary\n"
        "source_count: 1\n"
        f"last_reviewed: {today()}\n"
        "claims: []\n"
        "relations: []\n"
        "---\n\n"
    )
    (page_dir / f"{page.slug}.md").write_text(header + markdown, encoding="utf-8")

    snippet_rows: list[dict] = []
    for chunk in page.code_chunks:
        target = ROOT / chunk.local_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(chunk.code.rstrip() + "\n", encoding="utf-8")
        row = asdict(chunk)
        row.pop("code")
        row["line_count"] = len(chunk.code.splitlines())
        row["code_preview"] = " ".join(line.strip() for line in chunk.code.splitlines() if line.strip())[:240]
        snippet_rows.append(row)
    return image_rows, snippet_rows


def append_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def append_image_manifest(rows: Iterable[dict]) -> None:
    path = MARKDOWN_ROOT / "image_manifest.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists()
    fieldnames = ["source", "page_slug", "alt", "original_url", "local_asset_path", "download_status"]
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        if not exists:
            writer.writeheader()
        writer.writerows(rows)


def extract_source(source: str, *, limit_pages: int | None, fetch_images: bool) -> dict:
    ensure_dirs()
    archive_records = extract_archives(source)
    pages: list[dict] = []
    image_count = 0
    code_count = 0
    for url in get_page_urls(source, limit_pages):
        try:
            page = extract_page_content(fetch_text(url, timeout=120), url, source)
            image_rows, snippet_rows = write_page_outputs(page, fetch_images=fetch_images)
            append_image_manifest(image_rows)
            append_jsonl(MARKDOWN_ROOT / "code_snippets.jsonl", snippet_rows)
            image_count += len(image_rows)
            code_count += len(snippet_rows)
            pages.append(
                {
                    "source": source,
                    "slug": page.slug,
                    "title": page.title,
                    "url": url,
                    "markdown_path": f"materials/markdown/bioconductor_books/{source}/pages/{page.slug}.md",
                    "image_count": len(image_rows),
                    "code_chunk_count": len(snippet_rows),
                    "status": "ok",
                }
            )
            print(f"{source}: {page.slug} ({len(snippet_rows)} code, {len(image_rows)} images)")
        except Exception as exc:
            pages.append({"source": source, "url": url, "status": "failed", "error": str(exc)})
            print(f"{source}: failed {url}: {exc}")

    index = {
        "generated_at": utc_now(),
        "source": source,
        "page_count": len(pages),
        "image_count": image_count,
        "code_chunk_count": code_count,
        "extracted_archives": archive_records,
        "pages": pages,
    }
    path = MARKDOWN_ROOT / source / "chapter_index.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return index


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def collect_chapters() -> list[dict]:
    chapters: list[dict] = []
    for path in sorted(MARKDOWN_ROOT.glob("*/chapter_index.json")):
        chapters.extend(json.loads(path.read_text(encoding="utf-8")).get("pages", []))
    return chapters


def write_workflow_catalog(chapters: list[dict], snippets: list[dict]) -> dict:
    counts: dict[tuple[str, str], dict[str, int]] = {}
    for row in snippets:
        key = (row["source"], row["page_slug"])
        bucket = counts.setdefault(key, {})
        bucket[row["purpose"]] = bucket.get(row["purpose"], 0) + 1

    candidates = []
    for page in chapters:
        if page.get("status") != "ok":
            continue
        purpose_counts = counts.get((page["source"], page["slug"]), {})
        title_text = f"{page['title']} {page['slug']}".lower()
        if purpose_counts or any(term in title_text for term in ("workflow", "quality", "spatial", "cluster", "normal", "differential")):
            candidates.append({**page, "purpose_counts": purpose_counts})

    lines = [
        "---",
        "title: Bioconductor OSTA/OSCA Workflow Case Catalog",
        f"created: {today()}",
        "type: source-summary",
        "status: generated",
        "topics: [bioconductor, workflow, single-cell, spatial-transcriptomics]",
        "source_files: [materials/markdown/bioconductor_books/code_snippets.jsonl]",
        "related: []",
        "wiki_role: synthesis",
        f"source_count: {len(candidates)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations: []",
        "---",
        "",
        "# Bioconductor OSTA/OSCA Workflow Case Catalog",
        "",
        "This generated catalog lists workflow-like chapters and the extracted code purposes found in each page.",
        "",
        "| Source | Chapter | Code chunks | Purpose counts | URL |",
        "|:---|:---|---:|:---|:---|",
    ]
    for item in candidates:
        purpose_text = ", ".join(f"{key}:{value}" for key, value in sorted(item["purpose_counts"].items())) or "-"
        lines.append(f"| {item['source']} | {item['title']} | {item.get('code_chunk_count', 0)} | {purpose_text} | {item['url']} |")
    (MARKDOWN_ROOT / "workflow_case_catalog.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"workflow_case_count": len(candidates)}


def write_pattern_seeds(snippets: list[dict]) -> dict:
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in snippets:
        if row["language"] not in {"r", "python", "bash"}:
            continue
        groups.setdefault((row["language"], row["purpose"]), []).append(row)

    lines = [
        "---",
        "title: Bioconductor Code Pattern Seeds",
        f"created: {today()}",
        "type: code-pattern",
        "status: generated",
        "topics: [bioconductor, r, python, code-patterns]",
        "source_files: [materials/markdown/bioconductor_books/code_snippets.jsonl]",
        "related: []",
        "wiki_role: code",
        f"source_count: {len(snippets)}",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations: []",
        "---",
        "",
        "# Bioconductor Code Pattern Seeds",
        "",
        "Generated seed groups from OSTA/OSCA code blocks. These are candidates for later manual promotion into stable SCIO patterns.",
        "",
    ]
    for (language, purpose), rows in sorted(groups.items()):
        lines.extend([f"## {language.upper()} · {purpose}", "", "| Source | Page | Context | Code | Preview |", "|:---|:---|:---|:---|:---|"])
        for row in rows[:12]:
            rel_code = Path(row["local_path"]).relative_to("materials/markdown/bioconductor_books").as_posix()
            context = (row.get("context_heading") or row.get("page_title") or "-").replace("|", "\\|")
            preview = row.get("code_preview", "").replace("|", "\\|")
            lines.append(f"| {row['source']} | {row['page_title']} | {context} | [{row['chunk_id']}](../materials/markdown/bioconductor_books/{rel_code}) | `{preview}` |")
        lines.append("")
    (ROOT / "patterns" / "bioconductor_code_patterns.md").write_text("\n".join(lines), encoding="utf-8")
    return {"pattern_group_count": len(groups)}


def write_flashcards(chapters: list[dict], snippets: list[dict]) -> dict:
    path = ROOT / "flashcards" / "bioconductor_osta_osca_seed_cards.tsv"
    rows: list[list[str]] = [["front", "back", "source", "tags"]]
    for page in chapters:
        if page.get("status") == "ok":
            rows.append(
                [
                    f"{page['source']} chapter: {page['title']}",
                    f"Source URL: {page['url']}; local Markdown: {page.get('markdown_path', '')}",
                    page["source"],
                    "bioconductor;chapter;source",
                ]
            )
    seen: set[tuple[str, str, str]] = set()
    for row in snippets:
        key = (row["source"], row["purpose"], row["language"])
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            [
                f"{row['language'].upper()} pattern purpose: {row['purpose']}",
                f"Example from {row['source']} · {row['page_title']} · {row.get('context_heading') or 'source code block'}",
                row["source"],
                f"bioconductor;{row['language']};{row['purpose']}",
            ]
        )
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerows(rows)
    return {"flashcard_count": max(0, len(rows) - 1)}


def write_markdown_index() -> None:
    lines = [
        "---",
        "title: Bioconductor Books Material Index",
        f"created: {today()}",
        "type: source-summary",
        "status: generated",
        "topics: [bioconductor, osta, osca, single-cell, spatial-transcriptomics]",
        "source_files: [materials/markdown/bioconductor_books/source_manifest.json]",
        "related: []",
        "wiki_role: source-summary",
        "source_count: 2",
        f"last_reviewed: {today()}",
        "claims: []",
        "relations: []",
        "---",
        "",
        "# Bioconductor Books Material Index",
        "",
        "Generated searchable material from OSTA and OSCA.",
        "",
        "## Files",
        "",
        "- `source_manifest.json`: Bioconductor package and page discovery metadata.",
        "- `OSTA/pages/`, `OSCA/pages/`: generated Markdown pages from online HTML.",
        "- `OSTA/code/`, `OSCA/code/`: extracted source code blocks.",
        "- `code_snippets.jsonl`: code metadata with language, purpose, heading, and context.",
        "- `image_manifest.csv`: image source and local asset status.",
        "- `workflow_case_catalog.md`: workflow-like chapter catalog.",
        "",
        "## Boundary",
        "",
        "Extracted code is reference material until promoted into `patterns/` or `examples/` with explicit input, dependency, and smoke-test metadata.",
        "",
    ]
    (MARKDOWN_ROOT / "README.md").write_text("\n".join(lines), encoding="utf-8")


def append_log(summary: dict) -> None:
    path = ROOT / "log.md"
    existing = path.read_text(encoding="utf-8") if path.exists() else "# SCIO Project Log\n"
    entry = [
        "",
        f"## [{today()}] ingest | Bioconductor OSTA/OSCA material import",
        "",
        f"- Output: {summary}",
        "- Generated: `materials/markdown/bioconductor_books/`, `patterns/bioconductor_code_patterns.md`, `flashcards/bioconductor_osta_osca_seed_cards.tsv`.",
        "- Boundary: source code is extracted and classified, not yet locally validated as runnable examples.",
        "",
    ]
    path.write_text(existing.rstrip() + "\n" + "\n".join(entry), encoding="utf-8")


def command_discover(args: argparse.Namespace) -> None:
    manifest = discover_manifest()
    if args.write_manifest:
        write_manifest(manifest)
        write_markdown_index()
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


def command_download(args: argparse.Namespace) -> None:
    cache_root = Path(args.cache_root) if args.cache_root else None
    results = [download_package(record, dry_run=args.dry_run, cache_root=cache_root) for record in package_records_for_source(args.source)]
    print(json.dumps({"generated_at": utc_now(), "source": args.source, "results": results}, ensure_ascii=False, indent=2))


def command_extract(args: argparse.Namespace) -> None:
    sources = ["OSTA", "OSCA"] if args.source == "all" else [args.source]
    if args.reset:
        reset_outputs(sources)
    results = [extract_source(source, limit_pages=args.limit_pages, fetch_images=not args.no_images) for source in sources]
    write_markdown_index()
    print(json.dumps({"generated_at": utc_now(), "results": results}, ensure_ascii=False, indent=2))


def command_catalog(args: argparse.Namespace) -> None:
    chapters = collect_chapters()
    snippets = read_jsonl(MARKDOWN_ROOT / "code_snippets.jsonl")
    summary = {}
    summary.update(write_workflow_catalog(chapters, snippets))
    summary.update(write_pattern_seeds(snippets))
    summary.update(write_flashcards(chapters, snippets))
    write_markdown_index()
    if args.append_log:
        append_log(summary)
    print(json.dumps({"generated_at": utc_now(), **summary}, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    discover = sub.add_parser("discover", help="Discover Bioconductor package/page metadata.")
    discover.add_argument("--write-manifest", action="store_true")
    discover.set_defaults(func=command_discover)

    download = sub.add_parser("download", help="Download source tarballs with MD5 validation.")
    download.add_argument("--source", choices=["OSTA", "OSCA", "all"], required=True)
    download.add_argument("--dry-run", action="store_true")
    download.add_argument("--cache-root", help="Optional archive cache directory to reuse before network download.")
    download.set_defaults(func=command_download)

    extract = sub.add_parser("extract", help="Extract archives and convert HTML pages to Markdown/code indexes.")
    extract.add_argument("--source", choices=["OSTA", "OSCA", "all"], required=True)
    extract.add_argument("--limit-pages", type=int)
    extract.add_argument("--no-images", action="store_true")
    extract.add_argument("--reset", action="store_true")
    extract.set_defaults(func=command_extract)

    catalog = sub.add_parser("catalog", help="Generate workflow, pattern, and flashcard seed catalogs.")
    catalog.add_argument("--append-log", action="store_true")
    catalog.set_defaults(func=command_catalog)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
