from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "ingest" / "bioconductor_books.py"


def load_module():
    spec = importlib.util.spec_from_file_location("bioconductor_books", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


PACKAGES_FIXTURE = """Package: OSTA
Version: 1.2.0
License: CC BY 4.0
MD5sum: 89ceba272612bd2568b182050118bc5f

Package: OSCA.basic
Version: 1.20.0
License:
MD5sum: abc123
"""


HTML_FIXTURE = """<!doctype html>
<html><body>
<main id="quarto-document-content">
<h1>Quality control for Visium workflows</h1>
<p>This step computes QC metrics before plotting.</p>
<img src="seq-quality-control_files/figure-html/quality-plot-1.png" alt="QC plot">
<h2>Compute metrics</h2>
<p>Use SpatialExperiment objects.</p>
<pre class="sourceCode r"><code>library(scater)
spe <- addPerCellQC(spe)
plotColData(spe, y = "sum")</code></pre>
<p>Python bridge example.</p>
<pre><code class="language-python">import scanpy as sc
adata = sc.read_h5ad("counts.h5ad")</code></pre>
</main>
</body></html>
"""


def test_parse_bioconductor_packages_metadata():
    ingest = load_module()
    records = ingest.parse_packages(PACKAGES_FIXTURE, "https://example.org/src/contrib/")
    assert records["OSTA"].version == "1.2.0"
    assert records["OSTA"].md5 == "89ceba272612bd2568b182050118bc5f"
    assert records["OSTA"].tarball_url == "https://example.org/src/contrib/OSTA_1.2.0.tar.gz"


def test_extract_page_content_images_code_and_context():
    ingest = load_module()
    page = ingest.extract_page_content(
        HTML_FIXTURE,
        "https://bioconductor.org/books/release/OSTA/seq-quality-control.html",
        "OSTA",
    )
    assert page.title == "Quality control for Visium workflows"
    assert page.slug == "seq-quality-control"
    assert page.images[0].original_url.endswith("quality-plot-1.png")
    assert {chunk.language for chunk in page.code_chunks} == {"r", "python"}
    assert page.code_chunks[0].purpose == "qc"
    assert page.code_chunks[0].context_heading == "Compute metrics"
    assert "SpatialExperiment" in page.code_chunks[0].context_text


def test_code_purpose_classification():
    ingest = load_module()
    assert ingest.classify_code_purpose("runUMAP(sce)") == "dimensionality-reduction"
    assert ingest.classify_code_purpose("plotSpatial(spe)") == "spatial"
    assert ingest.classify_code_purpose("findMarkers(sce)") == "differential"


def test_page_slug_preserves_osca_subbook_prefix():
    ingest = load_module()
    slug = ingest.page_slug_from_url("https://bioconductor.org/books/3.23/OSCA.basic/quality-control.html")
    assert slug == "osca.basic-quality-control"
    root_slug = ingest.page_slug_from_url("https://bioconductor.org/books/3.23/OSCA.basic/")
    assert root_slug == "osca.basic"


def test_select_page_title_prefers_chapter_over_book_heading():
    ingest = load_module()
    html = """<main><h1><a>Basics of Single-Cell Analysis with Bioconductor</a></h1>
<h1>Chapter 1 Quality Control</h1></main>"""
    soup = ingest.BeautifulSoup(html, "lxml")
    main = soup.select_one("main")
    assert ingest.select_page_title(main, soup, "fallback") == "Chapter 1 Quality Control"
