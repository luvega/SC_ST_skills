"""Index the immutable WorkBuddy snapshot and derive local searchable text.

No source file is edited. Full text, translations, course transcripts, figures,
and copied snippets are a local provenance layer, never a publishing bundle.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "materials/raw/workbuddy_sc00_2026"
DEST = ROOT / "materials/markdown/workbuddy_sc00_2026"
DATE = "2026-10-03"
FENCE = re.compile(r"^[ \t]*(?P<fence>`{3,}|~{3,})(?P<label>[^\n]*)\n", re.M)
LINK = re.compile(r"(?P<prefix>!?\[[^\]\n]*\])\((?P<target>[^)\n]*)\)")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def infer_language(label: str, code: str) -> str:
    label = label.strip().lower()
    token = re.split(r"[\s,]", label.strip("{}"))[0]
    if token in {"r", "rscript"}: return "r"
    if token in {"python", "py", "ipython"}: return "python"
    if token in {"bash", "sh", "shell", "zsh"}: return "shell"
    if re.search(r"(^|\n)\s*(library|require)\s*\(|<-|%>%|\w+::\w+\(", code): return "r"
    if re.search(r"(^|\n)\s*(import |from \w+.*import |[\w.]+\s*=\s*\w+\(|sc\.[pt][pl]\.)", code): return "python"
    if re.search(r"(^|\n)\s*(conda |mamba |pixi |wget |curl |pip |#!/bin/)", code): return "shell"
    # Unlabelled call-only cells in scraped Python notebooks, e.g. adata.copy().
    if re.search(r"^\s*[A-Za-z_]\w*(?:\.\w+)+\s*\(", code, re.M): return "python"
    return "text"


def parse_blocks(text: str) -> list[dict]:
    """Separate fenced code, output and other literals; preserve Quarto options.

    A fence with an explicit output/text label never becomes executable, even
    when printed output contains a function name. Mixed knitr cells retain their
    original body and expose ## output separately for callers.
    """
    rows = []
    cursor = 0
    chunk = 0
    while (match := FENCE.search(text, cursor)) is not None:
        fence = match.group("fence")
        closing = re.compile(r"^[ \t]*" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}[ \t]*$", re.M).search(text, match.end())
        end = closing.start() if closing else len(text)
        cursor = closing.end() if closing else len(text)
        code = text[match.end():end].strip("\n")
        label = match.group("label").strip()
        chunk += 1
        explicit_output = label.lower().strip("{}") in {"text", "output", "stdout", "stderr", "console", "verbatim"}
        lines = [line for line in code.splitlines() if line.strip()]
        output_only = bool(lines) and all(re.match(r"\s*(##|\[\d+\]|Traceback|Warning:|Error:|Out\[)", line) for line in lines)
        language = infer_language(label, code)
        kind = "output" if explicit_output or output_only else ("code" if language in {"r", "python", "shell"} else "literal")
        prior = text[max(0, match.start()-1200):match.start()]
        headings = re.findall(r"^#{1,6}\s+(.+)$", text[:match.start()], re.M)
        options = {"header": label, "lines": [line for line in code.splitlines() if line.lstrip().startswith("#|")]}
        rows.append({"chunk": str(chunk), "kind": kind, "language": language,
                     "code": code, "chunk_options": options,
                     "source_context": {"heading": headings[-1] if headings else "", "before": prior[-800:]},
                     "line_start": text.count("\n", 0, match.start())+1,
                     "line_end": text.count("\n", 0, end)+1,
                     "embedded_output": "\n".join(line for line in code.splitlines() if re.match(r"\s*##", line))})
        if not closing: break
    return rows


def classify_source(relative: Path) -> tuple[str, str, str]:
    parts = relative.parts
    if parts[0] == "OSCA_Book":
        return "osca-workbuddy", "translation-unreviewed" if "zh" in parts else "original-english", "1.22.0 / local 2026 mirror"
    if parts[0] == "OSTA_Book": return "osta-workbuddy", "original-english", "1.3.1 / compiled 2026-07-11"
    if parts[0] == "OSTA_Book_zh": return "osta-workbuddy", "translation-unreviewed", "1.3.1 / translation"
    if parts[0] == "sc-best-practices_ebook":
        return "scbest-workbuddy", "translation-unreviewed" if "_zh" in parts else "original-english", "snapshot 2026-09-08"
    s = relative.as_posix()
    if "智能纪要" in s or "要点摘要" in s: role = "ai-summary-unreviewed"
    elif "精校" in s or "精修" in s or "书面化" in s: role = "edited-transcript-unreviewed"
    elif "转写" in s or "口播" in s: role = "transcript-unreviewed"
    else: role = "course-note-unreviewed"
    return "course-workbuddy", role, "local snapshot 2026-10-03"


def source_paths(raw: Path) -> list[Path]:
    paths = []
    for path in sorted(raw.rglob("*.md")):
        p = path.relative_to(raw)
        if path.name.lower() in {"readme.md", "glossary.md"}: continue
        if p.parts[0] == "OSCA_Book" and p.parts[1] not in {"markdown", "zh"}: continue
        if p.parts[0] == "sc-best-practices_ebook" and any(x.startswith("_") and x != "_zh" for x in p.parts[1:]): continue
        paths.append(path)
    return paths


def normalize_links(text: str, src: Path, target: Path, selected: dict[Path, Path]) -> tuple[str, list[dict]]:
    links = []
    def replace(match):
        original = match.group("target").strip().strip("<>")
        if original.startswith(("http:", "https:", "mailto:", "#", "data:")): return match.group(0)
        base, sep, anchor = original.partition("#")
        resolved = (src.parent / unquote(base)).resolve()
        dest = selected.get(resolved, resolved)
        # Preserve unresolved upstream link literally in provenance instead of
        # manufacturing a working local target or leaving a broken Markdown link.
        exists = dest.exists() or resolved in selected
        links.append({"original": original, "resolved_source": resolved.as_posix(), "status": "resolved" if exists else "unresolved-in-mirror"})
        if not exists: return match.group("prefix").lstrip("!") + " `" + original.replace("`", "'") + "`"
        href = Path(os.path.relpath(dest, target.parent)).as_posix() + (sep + anchor if sep else "")
        return match.group("prefix") + "(" + href + ")"
    return LINK.sub(replace, text), links


def title_for(text: str, path: Path) -> str:
    m = re.search(r'^title:\s*["\']?(.+?)["\']?\s*$', text, re.M)
    if m: return m.group(1).strip('"\'')
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return m.group(1) if m else path.stem


def ingest(root: Path = ROOT) -> dict:
    raw, dest = root / "materials/raw/workbuddy_sc00_2026", root / "materials/markdown/workbuddy_sc00_2026"
    if not raw.is_dir(): raise FileNotFoundError(f"Immutable snapshot unavailable: {raw}")
    paths = source_paths(raw)
    selected = {p.resolve(): dest / "documents" / p.relative_to(raw) for p in paths}
    sources, blocks, mentions = [], [], []
    for src in paths:
        text = src.read_text(encoding="utf-8-sig", errors="replace")
        relative = src.relative_to(raw)
        family, role, version = classify_source(relative)
        sid = "wb-" + hashlib.sha256(relative.as_posix().encode()).hexdigest()[:16]
        target = selected[src.resolve()]
        normalized, links = normalize_links(text, src, target, selected)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(normalized, encoding="utf-8")
        source_url = re.search(r'^(?:source|source_url):\s*["\']?(https?://[^\s"\']+)', text, re.M)
        url = source_url.group(1) if source_url else {"osca-workbuddy":"https://bioconductor.org/books/release/OSCA/", "osta-workbuddy":"https://lmweber.org/OSTA/", "scbest-workbuddy":"https://www.sc-best-practices.org/"}.get(family, "")
        derived = []
        english_rel = relative.as_posix().replace("OSCA_Book/zh/", "OSCA_Book/markdown/").replace("OSTA_Book_zh/", "OSTA_Book/").replace("sc-best-practices_ebook/_zh/", "sc-best-practices_ebook/")
        english_path = raw / english_rel
        if role == "translation-unreviewed" and english_path.exists(): derived = ["materials/raw/workbuddy_sc00_2026/" + english_rel]
        lineage_status = "explicit-version-directory" if derived else "not-established"
        if family == "course-workbuddy" and role != "transcript-unreviewed":
            # Numeric recording IDs resolve exact original transcripts. Generic
            # prose/summary filenames only support a container-level lineage
            # candidate, which remains explicitly unreviewed.
            if len(relative.parts) >= 3:
                course = raw.joinpath(*relative.parts[:3])
                original_folder = course / "全文转写"
                transcripts = sorted(original_folder.glob("*.md")) if original_folder.exists() else []
                matching = [p for p in transcripts if p.stem == src.stem]
                parents = matching or transcripts
                if parents:
                    derived = [p.relative_to(root).as_posix() for p in parents]
                    lineage_status = "recording-id-matched-needs-review" if matching else "container-inferred-needs-review"
        sources.append({"source_id":sid, "source_family":family, "title":title_for(text, src), "raw_path":src.relative_to(root).as_posix(), "markdown_path":target.relative_to(root).as_posix(), "source_role":role, "source_version":version, "source_url":url, "derived_from":derived, "lineage_status":lineage_status, "sha256":hashlib.sha256(src.read_bytes()).hexdigest(), "human_review":"not-systematically-reviewed" if role != "original-english" else "original-source", "publication_status":"local-provenance-only", "license_ref":"references/workbuddy_source_licenses.json", "links":links})
        for b in parse_blocks(text):
            b.update({"source_id":sid, "source_path":target.relative_to(root).as_posix(), "source_title":sources[-1]["title"], "source_family":family, "source_role":role, "source_version":version, "source_url":url, "publication_status":"local-provenance-only"})
            blocks.append(b)
        # Oral/package mentions are a separate layer; strip all fences first.
        prose = text
        for b in parse_blocks(text): prose = prose.replace(b["code"], "")
        for term in sorted(set(re.findall(r"\b(?:Seurat|Scanpy|AnnData|SingleCellExperiment|SpatialExperiment|SpatialData|DESeq2|edgeR|CellChat|scVelo|SCENIC|cell2location|RCTD|Xenium|CosMx|Visium|nnSVG|Banksy)\b", prose, re.I))):
            pos = prose.lower().find(term.lower())
            mentions.append({"source_id":sid, "source_path":target.relative_to(root).as_posix(), "source_title":sources[-1]["title"], "mention":term, "context":prose[max(0,pos-120):pos+len(term)+120], "status":"mentioned-not-code", "source_role":role})
    write_jsonl(dest / "source_manifest.jsonl", sources)
    write_jsonl(dest / "code_blocks.jsonl", [b for b in blocks if b["kind"] == "code"])
    write_jsonl(dest / "output_blocks.jsonl", [b for b in blocks if b["kind"] != "code"])
    write_jsonl(dest / "code_mentions.jsonl", mentions)
    summary = {"source_count":len(sources), "source_roles":dict(Counter(s["source_role"] for s in sources)), "family_counts":dict(Counter(s["source_family"] for s in sources)), "code_count":sum(b["kind"] == "code" for b in blocks), "output_literal_count":sum(b["kind"] != "code" for b in blocks), "mention_count":len(mentions), "unresolved_link_count":sum(l["status"] != "resolved" for s in sources for l in s["links"])}
    (dest / "ingest_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines = ["# WorkBuddy SC00 2026 local searchable provenance", "", "本目录是本地检索层。完整译文、课程转录、代码摘录和图像链接不构成公共教材的版权交付。", "", "- [来源 manifest](source_manifest.jsonl)", "- [代码块](code_blocks.jsonl)", "- [输出及其他围栏](output_blocks.jsonl)", "- [口播与文字提及](code_mentions.jsonl)", "", "| Source | Role | Version | Derived Markdown |", "|:---|:---|:---|:---|"]
    for s in sources: lines.append(f"| {s['title'].replace('|','/')} | {s['source_role']} | {s['source_version']} | [text]({s['markdown_path'].split('workbuddy_sc00_2026/',1)[1]}) |")
    (dest / "_index.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if not args.write: parser.error("Choose --write to create the local derived layer")
    print(json.dumps(ingest(),ensure_ascii=False,indent=2))


if __name__ == "__main__": main()
