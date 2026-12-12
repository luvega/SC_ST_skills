import json
from pathlib import Path
import subprocess
import sys


QUERY = Path(__file__).resolve().parents[1] / "scripts/query_code_library.py"


def test_kang_advice_keeps_cell_types_separate():
    from scripts.query_code_library import search_library

    rows = search_library("Kang 配对 pseudobulk", language="Python")["candidates"]
    fixed = [r for r in rows if r["unit_id"] in {"scst-core-pseudobulk-python", "scst-ch10-pseudobulk-python"}]
    assert len(fixed) == 2
    for row in fixed:
        assert "单一" in row["applicability"] and "n_cells" in row["applicability"]


def test_doublet_detection_requires_an_actual_call(tmp_path):
    index = tmp_path / "materials/markdown/code_library/code_units.jsonl"
    index.parent.mkdir(parents=True)
    with index.open("w", encoding="utf-8") as stream:
        for uid, code in {"reader": "adata.obs['label'] = flags\n# sc.pp.scrublet(adata)",
                          "detector": "sc.pp.scrublet(adata)", "other": "adata.write_h5ad('out.h5ad')"}.items():
            file = tmp_path / (uid + ".py")
            file.write_text(code, encoding="utf-8")
            row = dict(unit_id=uid, local_code_path=file.name, source_path=file.name,
                       language="python", tasks=["qc"], source_title="PBMC")
            stream.write(json.dumps(row) + "\n")
    cmd = [sys.executable, "-X", "utf8", str(QUERY), "--root", str(tmp_path), "--json", "--query"]
    output = json.loads(subprocess.check_output([*cmd, "用 $scst 找 Python PBMC 去双细胞"]))
    assert [r["unit_id"] for r in output["candidates"]] == ["detector"]
    assert output["gap_reason"] == "partial-match"
    ordinary = json.loads(subprocess.check_output([*cmd, "PBMC QC"]))
    assert ordinary["count"] == 3
    excluded = json.loads(subprocess.check_output([*cmd, "PBMC 质控，不做双细胞检测"]))
    assert {r["unit_id"] for r in excluded["candidates"]} == {"reader", "other"}
    assert excluded["excluded_candidates"][0]["unit_id"] == "detector"


def test_query_labels_forms_and_refills_after_bad_extractions(tmp_path):
    index = tmp_path / "materials/markdown/code_library/code_units.jsonl"
    index.parent.mkdir(parents=True)
    files = {
        "code-1": ("source/quality.qmd", "import\n    anndata\n"),
        "code-2": ("source/qc.Rmd", "├── matrix.h5\n└── spatial\n"),
        "code-3": ("source/qc.ipynb", "# %% cell 1\n!ls\n# %% cell 2\nadata.obs\n"),
        "code-4": ("source/qc.py", 'if __name__ == "__main__":\n    print("qc")\n'),
        "code-5": ("source/qc.md", "adata.obs\n"),
    }
    rows = []
    for uid, (source, code) in files.items():
        path = tmp_path / (uid + ".py")
        path.write_text(code, encoding="utf-8")
        rows.append(dict(unit_id=uid, source_path=source, local_code_path=path.name,
                         source_title="quality control", tasks=["qc"], language="python"))
    index.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    def query(text):
        proc = subprocess.run([sys.executable, "-I", "-S", "-X", "utf8", str(QUERY),
                               "--root", str(tmp_path), "--query", text, "--limit", "3", "--json"],
                              cwd=tmp_path, capture_output=True, encoding="utf-8", check=True)
        return json.loads(proc.stdout)

    result = query("qc")
    assert [(row["unit_id"], row["candidate_form"]) for row in result["candidates"]] == [
        ("code-3", "notebook-cell"), ("code-4", "standalone-script"),
        ("code-5", "context-dependent-fragment"),
    ]
    assert {row["unit_id"]: row["code_check"] for row in result["excluded_candidates"]} == {
        "code-1": "syntax-error", "code-2": "non-code",
    }
    assert result["candidates"][0]["code_check"] == "notebook-context"
    exact = query("code-1")
    assert exact["count"] == 0 and exact["excluded_candidates"][0]["unit_id"] == "code-1"
    assert exact["gap_reason"] == "code-needs-review"


def test_query_checks_h5ad_calls_and_r_inputs(tmp_path):
    index = tmp_path / "materials/markdown/code_library/code_units.jsonl"
    index.parent.mkdir(parents=True)
    rows = [
        ("code-1", "py", "python", 'help_text = "Use sc.read_h5ad(...) manually"\n'),
        ("code-2", "py", "python", '"""Files\n├── matrix.mtx\n"""\nadata = sc.read_h5ad(path)\n'),
        ("code-3", "R", "r", 'notes <- "Files\n```\n"\nsce <- zellkonverter::readH5AD(path)\n'),
        ("code-4", "R", "r", "#!/usr/bin/env R\nplot(sce_obj)\n"),
        ("code-5", "R", "r", 'sce <- qs::qread("data/sce.qs")\nplot(sce)\n'),
        ("code-6", "R", "r", "library(Seurat)\nhttps://example.org\n"),
        ("code-7", "R", "r", "%%R -i adata\nprint(adata)\n"),
    ]
    records = []
    for uid, ext, language, code in rows:
        path = tmp_path / f"{uid}.{ext}"
        path.write_text(code, encoding="utf-8")
        records.append(dict(unit_id=uid, source_path=f"source/{path.name}", local_code_path=path.name,
                            source_title="read h5ad data", tasks=["load-data"], language=language))
    index.write_text("".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")

    def query(text):
        result = subprocess.run([sys.executable, "-I", "-S", "-X", "utf8", str(QUERY),
                                 "--root", str(tmp_path), "--query", text, "--json"],
                                cwd=tmp_path, capture_output=True, encoding="utf-8", check=True)
        return json.loads(result.stdout)

    for term in ("read h5ad", "anndata.read_h5ad", "read .h5ad", "如何读取.h5ad"):
        result = query(term)
        assert {row["unit_id"] for row in result["candidates"]} == {"code-2", "code-3"}
        assert {row["unit_id"]: row["code_check"] for row in result["excluded_candidates"]} == {
            "code-1": "input-mismatch", "code-4": "input-mismatch", "code-5": "input-mismatch",
            "code-6": "extraction-damaged", "code-7": "input-mismatch",
        }
    assert query("code-4")["candidates"][0]["candidate_form"] == "context-dependent-fragment"
    assert query("code-5")["candidates"][0]["candidate_form"] == "standalone-script"
    assert query("code-7")["candidates"][0]["candidate_form"] == "notebook-cell"

def test_paired_retrieval_rejects_wrong_kernel_and_non_count_aggregation(tmp_path):
    index = tmp_path / "materials/markdown/code_library/code_units.jsonl"
    index.parent.mkdir(parents=True)
    files = [
        ("r", "aggregateAcrossCells(sce, ids=DataFrame(sample, celltype))"),
        ("r", "aggregateAcrossCells(sce, statistics='mean', ids=DataFrame(sample, celltype))"),
        ("r", "rowSums(seu[['RNA']]@counts > 0) # sample celltype"),
        ("python", "library(Seurat)\nx <- AggregateExpression(sce, group.by=c('sample', 'celltype'))"),
        ("python", "dc.pp.pseudobulk(adata, sample_col='sample', groups_col='cell_type')"),
    ]
    rows = []
    for n, (lang, code) in enumerate(files):
        path = tmp_path / f"unit-{n}"
        path.write_text(code, encoding="utf-8")
        rows.append(dict(unit_id=path.name, language=lang, tasks=["pseudobulk"],
                         local_code_path=path.name, source_path=f"{n}.ipynb"))
    (tmp_path / "bad.py").write_text("df.groupby('condition').sum()", encoding="utf-8")
    rows.insert(0, dict(rows[-1], unit_id="conditions", source_path="bad.py", local_code_path="bad.py"))
    rows.append(dict(rows[-1], unit_id="code-12345678901234", source_path="src/.ipynb_checkpoints/4-checkpoint.ipynb"))
    rows[-2]["source_path"] = "src/4.ipynb"
    index.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    cmd = [sys.executable, "-X", "utf8", str(QUERY), "--root", str(tmp_path), "--json", "--query"]
    result = json.loads(subprocess.check_output([*cmd, "配对 pseudobulk"]))
    assert {r["unit_id"] for r in result["candidates"]} == {"unit-0", "unit-4"}
    assert json.loads(subprocess.check_output([*cmd, rows[-1]["unit_id"]]))["count"] == 1
    blocked = json.loads(subprocess.check_output([*cmd, "配对 pseudobulk，缺少原始计数"]))
    assert blocked["count"] == 0 and blocked["gap_reason"] == "missing-input"


def test_sample_fraction_and_rna_qc_reject_incompatible_inputs(tmp_path):
    index = tmp_path / "materials/markdown/code_library/code_units.jsonl"
    index.parent.mkdir(parents=True)
    rows = []
    for uid, task, code, platform in [
        ("rna", "qc", "sc.pp.calculate_qc_metrics(adata)", []),
        ("atac", "qc", "sc.pp.calculate_qc_metrics(atac)", []),
        ("protein", "qc", "sc.pp.calculate_qc_metrics(mdata['prot'])", []),
        ("cells", "composition", "table(sce$sample, sce$cell_type)", []),
        ("pooled", "composition", "table(sce$condition, sce$cell_type)", []),
        ("spots", "composition", "table(sce$sample, sce$domain)", ["Visium"]),
    ]:
        path = tmp_path / uid
        path.write_text(code, encoding="utf-8")
        rows.append(dict(unit_id=uid, language="python" if task == "qc" else "r", tasks=[task],
                         local_code_path=uid, source_path=uid, code_preview=code, platform=platform))
    index.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    for goal, expected in [("PBMC QC", "rna"), ("同一供体处理前后 T 细胞占比", "cells")]:
        result = subprocess.check_output([sys.executable, "-X", "utf8", str(QUERY), "--root",
                                          str(tmp_path), "--json", "--query", goal])
        assert [r["unit_id"] for r in json.loads(result)["candidates"]] == [expected]


def test_shortlist_collapses_only_repeated_operation_in_same_source(tmp_path):
    from scripts.query_code_library import search_library

    index = tmp_path / "materials/markdown/code_library/code_units.jsonl"
    index.parent.mkdir(parents=True)
    rows = []
    for uid, code in [
        ("code-a", "# intro\r\r\ntable(x$sample, x$celltype)"),
        ("code-b", "# intro\ntable(x$sample, x$celltype) # note\nplot(x)"),
        ("code-c", "table(x$donor, x$celltype)"),
        ("code-d", "group_by(type) %>% summarise(samples = n())"),
        ("code-e", 'print("table(x$sample, x$celltype)")'),
        ("code-f", "table(x$sample, x$celltype)"),
        ("code-g", "table(x$sample, x$celltype, useNA='ifany')"),
    ]:
        (tmp_path / uid).write_bytes(code.encode())
        folder = "other" if uid == "code-f" else "project"
        rows.append(dict(unit_id=uid, language="r", tasks=["composition"], source_family="study",
                         local_code_path=uid, source_path=f"{folder}/{uid}.R"))
    index.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    result = search_library("同一供体 T 细胞占比", root=tmp_path)
    assert [r["unit_id"] for r in result["candidates"]] == ["code-a", "code-c", "code-f", "code-g"]
    match = result["candidates"][0]["match_reason"]
    assert match["operation_line"] == 2 and match["same_call_ids"] == ["code-b"]
    assert search_library("code-b", root=tmp_path)["candidates"][0]["unit_id"] == "code-b"
