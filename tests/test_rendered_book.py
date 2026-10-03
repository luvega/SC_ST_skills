import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("rendered_book", Path(__file__).resolve().parents[1] / "scripts/book/validate_rendered_book.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_encoded_links_downloads_and_anchors(tmp_path):
    (tmp_path / "index.html").write_text('<a href="other.html#%E7%BB%93%E6%9E%9C">结果</a><a href="my%20script.R">代码</a><a href="https://example.org/missing">官方</a>', encoding="utf-8")
    (tmp_path / "other.html").write_text('<h2 id="结果">结果</h2>', encoding="utf-8")
    (tmp_path / "my script.R").write_text("x <- 1", encoding="utf-8")
    result = module.inspect_render(tmp_path)
    assert result["failures"] == []
    assert result["local_links_checked"] == 2


def test_missing_files_anchors_and_escaped_render(tmp_path):
    (tmp_path / "index.html").write_text('<a href="missing.R">代码</a><a href="#missing">节</a><a href="../raw.pdf">源</a>', encoding="utf-8")
    assert {row["error"] for row in module.inspect_render(tmp_path)["failures"]} == {"missing-file", "missing-anchor", "outside-render"}


def test_title_and_section_numbers_preserve_nested_text():
    page = module.PageLinks()
    page.feed('<h1><span class="chapter-number">10</span>&nbsp;Pseudobulk</h1><h2>10.1 <em>设计</em></h2>')
    assert page.headings == [{"level": 1, "text": "10 Pseudobulk"}, {"level": 2, "text": "10.1 设计"}]
