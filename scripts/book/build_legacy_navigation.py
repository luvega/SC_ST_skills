"""Add old chapter URL navigation after rendering, using the migration map."""
from __future__ import annotations
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def build() -> list[str]:
    chapters = json.loads((ROOT / "references/scst_chapters.json").read_text(encoding="utf-8"))
    grouped = {}
    for chapter in chapters:
        for old in chapter.get("old_chapters", []):
            grouped.setdefault(old, []).append(chapter)
    rendered = ROOT / "book/_book"
    if not (rendered / "index.html").is_file():
        raise RuntimeError("Render the Quarto book before creating legacy navigation")
    paths = []
    for old, targets in sorted(grouped.items()):
        links = "\n".join(f'<li><a href="../{html.escape(item["slug"])}/index.html">{html.escape(item["id"] + " " + item["title"])}</a></li>' for item in targets)
        text = '<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SCST 旧章迁移导航</title><body><h1>旧章内容已按研究任务重组</h1><p>请选择相应的新章节。旧稿保留在本地来源层。</p><ul>' + links + '</ul><p><a href="../../index.html">全书首页</a></p></body></html>'
        output = rendered / "chapters" / old / "index.html"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
        paths.append(str(output.relative_to(rendered)))
    return paths

if __name__ == "__main__":
    print(json.dumps({"legacy_pages": build()}, ensure_ascii=False))
