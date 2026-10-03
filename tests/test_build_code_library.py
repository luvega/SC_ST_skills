import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "ingest" / "build_code_library.py"


def load_module():
    spec = importlib.util.spec_from_file_location("build_code_library", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_extract_fenced_code_blocks_keeps_r_and_python_only():
    lib = load_module()
    markdown = """# Demo

```r
library(Seurat)
obj <- NormalizeData(obj)
```

```python
import scanpy as sc
sc.pp.normalize_total(adata)
```

```text
not code output
```
"""

    blocks = lib.extract_fenced_code_blocks(markdown)

    assert [block["language"] for block in blocks] == ["r", "python"]
    assert "NormalizeData" in blocks[0]["code"]
    assert "scanpy" in blocks[1]["code"]


def test_notebook_to_script_exports_code_cells(tmp_path):
    lib = load_module()
    notebook = {
        "cells": [
            {"cell_type": "markdown", "source": ["# title"]},
            {"cell_type": "code", "source": ["import scanpy as sc\n", "sc.pp.filter_cells(adata, min_genes=200)\n"]},
            {"cell_type": "code", "source": "print(adata)"},
        ]
    }
    path = tmp_path / "demo.ipynb"
    path.write_text(json.dumps(notebook), encoding="utf-8")

    script = lib.notebook_to_script(path)

    assert "# %% cell 2" in script
    assert "filter_cells" in script
    assert "print(adata)" in script


def test_make_unit_writes_normalized_snippet(tmp_path):
    lib = load_module()
    lib.SNIPPET_ROOT = tmp_path / "snippets"
    code = "library(Seurat)\nobj <- FindClusters(obj)\n"

    unit = lib.make_unit(
        source_family="test",
        source_path="source.R",
        source_title="demo",
        language="r",
        code=code,
        context="clustering",
    )

    assert unit is not None
    assert unit.language == "r"
    assert unit.purpose == "clustering"
    written = ROOT / unit.local_code_path if not Path(unit.local_code_path).is_absolute() else Path(unit.local_code_path)
    assert written.exists()
    assert "FindClusters" in written.read_text(encoding="utf-8")
