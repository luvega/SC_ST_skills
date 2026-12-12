"""Check rendered local pages, anchors, assets and maintained download hashes."""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[2]


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.headings = []
        self._heading = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in {"h1", "h2"}:
            self._heading = {"level": int(tag[1]), "text": ""}
        if values.get("id"):
            self.ids.add(values["id"])
        if tag == "a" and values.get("name"):
            self.ids.add(values["name"])
        for attribute in ("href", "src", "poster"):
            if values.get(attribute):
                self.links.append(values[attribute])

    def handle_data(self, data):
        if self._heading is not None:
            self._heading["text"] += data

    def handle_endtag(self, tag):
        if self._heading is not None and tag == f"h{self._heading['level']}":
            self._heading["text"] = " ".join(self._heading["text"].split())
            self.headings.append(self._heading)
            self._heading = None


def inspect_render(render_root: Path) -> dict:
    render_root = render_root.resolve()
    pages = {}
    for path in render_root.rglob("*.html"):
        parser = PageLinks()
        parser.feed(path.read_text(encoding="utf-8"))
        pages[path.resolve()] = parser
    failures = []
    checked = 0
    for path, parser in pages.items():
        for link in parser.links:
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc:
                continue
            target_path = unquote(parsed.path)
            target = ((render_root / target_path.lstrip("/")) if target_path.startswith("/")
                      else (path.parent / target_path) if target_path else path).resolve()
            if target.is_dir():
                target = target / "index.html"
            checked += 1
            if not target.is_relative_to(render_root):
                failures.append({"page": str(path.relative_to(render_root)), "link": link, "error": "outside-render"})
            elif not target.exists():
                failures.append({"page": str(path.relative_to(render_root)), "link": link, "error": "missing-file"})
            elif parsed.fragment and target in pages and unquote(parsed.fragment) not in pages[target].ids:
                failures.append({"page": str(path.relative_to(render_root)), "link": link, "error": "missing-anchor"})
    return {"pages": len(pages), "local_links_checked": checked, "failures": failures}


def inspect_selected_downloads(render_root, chapter, selected):
    """Check maintained bytes and ZIP contents, including the small run record."""
    destination = render_root / f"assets/code/ch{chapter}"
    issues = []
    for item in selected["files"]:
        source = ROOT / item["source"]
        target = destination / item["target_name"]
        if (not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest()
                != hashlib.sha256(source.read_bytes()).hexdigest()):
            issues.append({"page": str(target), "error": f"chapter{chapter}-download-hash-mismatch"})
    bundle = destination / f"ch{chapter}_scripts.zip"
    if not bundle.is_file():
        issues.append({"page": str(bundle), "error": f"missing-chapter{chapter}-bundle"})
    else:
        with zipfile.ZipFile(bundle) as archive:
            for item in selected["files"]:
                source = ROOT / item["source"]
                if (item["target_name"] not in archive.namelist()
                    or hashlib.sha256(archive.read(item["target_name"])).hexdigest()
                        != hashlib.sha256(source.read_bytes()).hexdigest()):
                    issues.append({"page": str(bundle), "error": f"chapter{chapter}-bundle-source-mismatch",
                                   "file": item["target_name"]})
            record = destination / "validation-record.json"
            maintained_record = ROOT / f"book/assets/code/ch{chapter}/validation-record.json"
            if (not record.is_file() or record.read_bytes() != maintained_record.read_bytes()
                or "validation-record.json" not in archive.namelist()
                or archive.read("validation-record.json") != maintained_record.read_bytes()):
                issues.append({"page": str(bundle), "error": f"chapter{chapter}-run-record-mismatch"})
    return issues


def validate(render_root: Path = ROOT / "book/_book") -> dict:
    result = inspect_render(render_root)
    catalog = json.loads((ROOT / "references/scst_chapters.json").read_text(encoding="utf-8"))
    chapters = catalog["chapters"] if isinstance(catalog, dict) else catalog
    for chapter in chapters:
        path = render_root / "chapters" / chapter["slug"] / "index.html"
        if not path.is_file():
            result["failures"].append({"page": str(path), "error": "missing-active-chapter"})
        else:
            page = PageLinks()
            page.feed(path.read_text(encoding="utf-8"))
            top = [heading["text"] for heading in page.headings if heading["level"] == 1]
            expected = int(chapter["id"])
            if len(top) != 1 or not re.match(rf"^{expected}\s", top[0]):
                result["failures"].append({"page": str(path), "error": "chapter-title-number-or-duplication", "titles": top, "expected": expected})
            for heading in page.headings:
                match = re.match(r"^(\d+)\.\d+\s", heading["text"])
                if heading["level"] == 2 and match and int(match[1]) != expected:
                    result["failures"].append({"page": str(path), "error": "section-number-mismatch", "heading": heading["text"], "expected": expected})
    definition = json.loads((ROOT / "examples/core/publication_manifest.json").read_text(encoding="utf-8"))
    for item in definition["files"]:
        value = item if isinstance(item, str) else item["path"]
        source = ROOT / value
        target = render_root / "assets/code/core" / source.name
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != hashlib.sha256(source.read_bytes()).hexdigest():
            result["failures"].append({"page": str(target), "error": "download-hash-mismatch"})
    bundle = render_root / "assets/code/core/core_scripts.zip"
    if not bundle.is_file():
        result["failures"].append({"page": str(bundle), "error": "missing-download-bundle"})
    else:
        with zipfile.ZipFile(bundle) as archive:
            for item in definition["files"]:
                source = ROOT / (item if isinstance(item, str) else item["path"])
                if source.name not in archive.namelist() or hashlib.sha256(archive.read(source.name)).hexdigest() != hashlib.sha256(source.read_bytes()).hexdigest():
                    result["failures"].append({"page": str(bundle), "error": "bundle-source-mismatch", "file": source.name})
    result["active_chapters"] = len(chapters)
    result["downloads_checked"] = len(definition["files"])
    for chapter in ["06", "10", "17"]:
        manifest = ROOT / f"examples/chapter{chapter}/publication_manifest.json"
        if manifest.is_file():
            selected = json.loads(manifest.read_text(encoding="utf-8"))
            result["failures"].extend(inspect_selected_downloads(render_root, chapter, selected))
            result[f"chapter{chapter}_downloads_checked"] = len(selected["files"])
    source = ROOT / "examples/spatial"
    target = render_root / "assets/code/ch17"
    visium_hd_downloads = (
        "visium_hd_nuclei.py", "visium_hd_bin_to_cell.py", "visium-hd-chain-guide.md",
        "visium_hd_tile_sensitivity.py", "visium-hd-tiles-guide.md", "visium-hd-tiles.json",
        "visium_hd_segment_tiles.py", "visium_hd_stitch.py", "visium_hd_audit.py", "visium-hd-whole-guide.md",
    )
    for name in visium_hd_downloads:
        if not (target / name).is_file() or (target / name).read_bytes() != (source / name).read_bytes():
            result["failures"].append({"page": str(target / name), "error": "visium-hd-download-mismatch"})
    records = json.loads((source / "validation-record.json").read_text(encoding="utf-8"))["cases"]
    for name, case in (("visium-hd-chain-record.json", "bin-to-cell"),
                       ("visium-hd-tiles-record.json", "tile-sensitivity"),
                       ("visium-hd-whole-record.json", "whole-stitch")):
        expected = next(row for row in records if row["case_id"] == f"scst-spatial-visium-hd-{case}-python")
        record_path = target / name
        if not record_path.is_file() or json.loads(record_path.read_bytes()) != expected:
            result["failures"].append({"page": str(record_path), "error": "visium-hd-record-mismatch"})
    result["chapter17_visium_hd_downloads_checked"] = len(visium_hd_downloads)
    tls_files = ("tls_he_detect.py", "tls_he_classify.py", "tls-he-guide.md", "tls-he-validation.json",
                 "tls_he_scan.py", "tls_he_whole.py", "tls-he-whole.md", "tls-he-whole-validation.json",
                 "tls-he-whole-structures.csv", "tls-he-whole-slide.csv",
                 "tls_maturation_by_section.R", "tls-maturation-validation.json")
    for name in tls_files:
        target = render_root / "assets/code/ch24" / name
        if not target.is_file() or target.read_bytes() != (ROOT / "examples/studies" / name).read_bytes():
            result["failures"].append({"page": str(target), "error": "tls-he-download-mismatch"})
    result["chapter24_tls_downloads_checked"] = len(tls_files)
    result["status"] = "passed" if not result["failures"] else "failed"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render-root", type=Path, default=ROOT / "book/_book")
    args = parser.parse_args()
    result = validate(args.render_root)
    output = ROOT / "outputs/maintenance/rendered_book"
    output.mkdir(parents=True, exist_ok=True)
    (output / "validation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
