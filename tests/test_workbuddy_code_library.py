import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_core_case_limits_do_not_become_supported_tasks_or_platforms():
    builder = load("core_scope_builder", "scripts/ingest/build_code_library.py")
    for language in ("r", "python"):
        unit = builder.CodeUnit(unit_id="scst-core-visium-" + language,
            source_family="scst-core-adaptation", source_path="visium.R", source_title="Visium",
            language=language, purpose="spatial", framework="general", module="spatial",
            local_code_path="visium.R", line_count=1, code_preview="", context="",
            case_id="scst-core-visium-" + language,
            tasks=["spatial", "deconvolution", "niche", "communication"],
            platform=["Visium", "Visium HD", "Xenium", "CosMx"],
            task_evidence={"spatial": ["spatialCoords"], "communication": ["communication"]})
        result = builder.apply_core_contract(unit)
        assert result.platform == ["Visium"]
        assert not set(result.tasks) & {"deconvolution", "niche", "communication", "domain"}
        assert result.input_object == ["count matrix", "spot coordinates", "tissue image", "scalefactors"]
        assert "communication" not in result.task_evidence


def test_quarto_chunk_and_unlabelled_output_are_separate():
    ingest = load("wb_parser", "scripts/ingest/workbuddy_sc00_2026.py")
    text = '''# Spatial QC
```{r setup, echo=FALSE}
#| message: false
library(SpatialExperiment)
spe <- readRDS("example.rds")
## readRDS printed output
```
```
import scanpy as sc
adata = sc.read_h5ad("data.h5ad")
```
```output
library(Seurat)
```
```
## [1] SingleCellExperiment
## class: output
```
'''
    blocks = ingest.parse_blocks(text)
    assert [r["kind"] for r in blocks] == ["code", "code", "output", "output"]
    assert blocks[0]["language"] == "r"
    assert blocks[0]["chunk_options"]["header"] == "{r setup, echo=FALSE}"
    assert blocks[0]["chunk_options"]["lines"] == ["#| message: false"]
    assert "readRDS printed" in blocks[0]["embedded_output"]
    assert blocks[0]["source_context"]["heading"] == "Spatial QC"
    assert blocks[1]["language"] == "python"


def test_real_workbuddy_qmd_and_scraped_python_fixture():
    ingest = load("wb_real", "scripts/ingest/workbuddy_sc00_2026.py")
    qmd = ROOT / "materials/raw/workbuddy_sc00_2026/OSTA_Book/02_Sequencing_based_Platforms/03_Quality_Control.md"
    py = ROOT / "materials/raw/workbuddy_sc00_2026/sc-best-practices_ebook/02_Preprocessing_and_visualization/01_Quality_Control.md"
    assert qmd.is_file() and py.is_file()
    blocks_r = ingest.parse_blocks(qmd.read_text(encoding="utf-8"))
    blocks_py = ingest.parse_blocks(py.read_text(encoding="utf-8"))
    assert any(b["kind"] == "code" and b["language"] == "r" and "{" in b["chunk_options"]["header"] for b in blocks_r)
    assert any(b["kind"] == "code" and b["language"] == "python" for b in blocks_py)
    assert any(b["kind"] != "code" for b in blocks_py)


def test_original_and_translation_deduplicate_but_versions_remain(monkeypatch,tmp_path):
    lib = load("wb_library", "scripts/ingest/build_code_library.py")
    monkeypatch.setattr(lib,"ROOT",tmp_path)
    monkeypatch.setattr(lib,"SNIPPET_ROOT",tmp_path/"snippets")
    dest = tmp_path/"materials/markdown/workbuddy_sc00_2026"
    dest.mkdir(parents=True)
    base = {"language":"r","code":"library(Seurat)\nx <- NormalizeData(x)","source_title":"QC","source_context":{"before":"QC","heading":"QC"},"chunk_options":{"header":"{r}","lines":[]},"source_family":"osca-workbuddy","chunk":"1","source_version":"v1"}
    rows = [dict(base,source_path="zh.md",source_role="translation-unreviewed"),dict(base,source_path="en.md",source_role="original-english"),dict(base,source_path="new.md",source_role="original-english",code=base["code"]+"\nx <- ScaleData(x)",source_version="v2")]
    lib.write_jsonl(dest/"code_blocks.jsonl",rows)
    units = lib.collect_workbuddy_units()
    assert len(units) == 2
    original = next(u for u in units if u.source_path == "en.md")
    assert len(original.source_origins) == 2
    assert original.source_role == "original-english"
    assert "{r}" in original.chunk_options["header"]


def test_link_normalization_preserves_missing_original(tmp_path):
    ingest = load("wb_links", "scripts/ingest/workbuddy_sc00_2026.py")
    raw = tmp_path/"raw"; raw.mkdir()
    src = raw/"chapter.md"; src.write_text("x",encoding="utf-8")
    asset = raw/"image.png"; asset.write_bytes(b"x")
    target = tmp_path/"derived/chapter.md"
    text, links = ingest.normalize_links("[missing](other.md) ![image](image.png)",src,target,{})
    assert "[missing](other.md)" not in text
    assert "other.md" in text
    assert "../raw/image.png" in text
    assert links[0]["status"] == "unresolved-in-mirror"
    assert links[1]["status"] == "resolved"


def test_query_filters_aliases_dedup_and_cross_project_paths(tmp_path):
    query = load("wb_query", "scripts/query_code_library.py")
    index = tmp_path/"materials/markdown/code_library"; index.mkdir(parents=True)
    (tmp_path/"qc.py").write_text("import scanpy as sc",encoding="utf-8")
    rows = [{"unit_id":"a","canonical_unit_id":"a","language":"python","source_title":"QC","source_path":"source.md","local_code_path":"qc.py","tasks":["qc","spatial","spatial-qc"],"platform":["Visium"],"dependencies":["scanpy"],"framework":"scanpy","status":"source-extracted-not-validated","source_origins":[{"source_path":"en.md"}]}, {"unit_id":"b","canonical_unit_id":"a","language":"python","source_path":"zh.md","source_title":"译文","local_code_path":"qc.py","tasks":["qc"],"source_origins":[{"source_path":"zh.md"}]}, {"unit_id":"m","kind":"mention","status":"mentioned-not-code","language":"python","source_path":"source.md","local_code_path":"qc.py","tasks":["qc"]}]
    (index/"code_units.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
    candidates = query.query_library("空间质控",language="python",platform="Visium",root=tmp_path)
    assert len(candidates) == 1
    assert candidates[0]["unit_id"] == "a"
    assert candidates[0]["match_reason"]["inferred_tasks"] == ["qc","spatial","spatial-qc"]
    assert Path(candidates[0]["local_code_path"]).is_absolute()
    assert len(candidates[0]["source_origins"]) == 2
    assert query.query_library("",language="r",root=tmp_path) == []
    assert query.query_library("",task="pseudobulk",root=tmp_path) == []
    rows[0]["kind"] = "commentary"
    (index/"code_units.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
    assert query.query_library("QC",language="python",root=tmp_path) == []


def test_actual_bioinform_resource_summary_is_not_executable():
    lib = load("wb_comments","scripts/ingest/build_code_library.py")
    source = Path("G:/Bioinform/GZ/GZ_differential_analysis/scripts/10_summary_resource.R")
    assert source.is_file()
    text, encoding = lib.read_source_text(source)
    assert lib.classify_code_kind(text) == "commentary"
    assert "\ufffd" not in text
    assert encoding in {"utf-8","utf-8-sig","gb18030"}


def test_strict_chinese_source_decoding_and_binary_rejection(tmp_path):
    lib = load("wb_encoding","scripts/ingest/build_code_library.py")
    path = tmp_path/"gbk.R"
    text = "# 配对设计与供体\nx <- 1\n"
    path.write_bytes(text.encode("gb18030"))
    decoded, encoding = lib.read_source_text(path)
    assert decoded == text and encoding == "gb18030"
    path.write_bytes(b"\x00\xff")
    import pytest
    with pytest.raises(UnicodeError): lib.read_source_text(path)


def test_tested_case_requires_matching_script_and_input_hash(tmp_path,monkeypatch):
    lib = load("wb_validation","scripts/ingest/build_code_library.py")
    monkeypatch.setattr(lib,"ROOT",tmp_path)
    script = tmp_path/"case.py"; script.write_text("print(1)",encoding="utf-8")
    inputs = tmp_path/"source_manifest.json"; inputs.write_text('{"sha256":"fixed-data"}',encoding="utf-8")
    helper = tmp_path/"common.py"; helper.write_text("# supporting helper",encoding="utf-8")
    import hashlib
    data = {"case_id":"test-case","status":"passed","script_sha256":hashlib.sha256(script.read_bytes()).hexdigest(),"source_manifest_path":"source_manifest.json","source_manifest_sha256":hashlib.sha256(inputs.read_bytes()).hexdigest(),"helper_sha256":hashlib.sha256(helper.read_bytes()).hexdigest()}
    manifest = tmp_path/"validation_manifest.json"; manifest.write_text(json.dumps(data),encoding="utf-8")
    assert lib.core_validation_status(script,manifest,"test-case")[0] == "smoke-tested-fixed-input"
    assert lib.core_validation_status(script,manifest,"wrong-case")[0] == "validation-evidence-stale"
    helper.write_text("# changed helper",encoding="utf-8")
    assert lib.core_validation_status(script,manifest,"test-case")[0] == "validation-evidence-stale"
    helper.write_text("# supporting helper",encoding="utf-8")
    script.write_text("print(2)",encoding="utf-8")
    assert lib.core_validation_status(script,manifest)[0] == "validation-evidence-stale"
    data["status"] = "failed"; manifest.write_text(json.dumps(data),encoding="utf-8")
    assert lib.core_validation_status(script,manifest)[0] == "generated-not-validated"


def test_query_distinguishes_historical_run_and_current_files(tmp_path):
    query = load("wb_live_evidence","scripts/query_code_library.py")
    import hashlib
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    index = tmp_path/"materials/markdown/code_library"; index.mkdir(parents=True)
    script = tmp_path/"case.py"; script.write_text("print(1)",encoding="utf-8")
    helper = tmp_path/"common.py"; helper.write_text("# fixed helper",encoding="utf-8")
    data = tmp_path/"input.mtx"; data.write_text("fixed input",encoding="utf-8")
    output = tmp_path/"result.csv"; output.write_text("fixed output",encoding="utf-8")
    source = tmp_path/"inputs.json"
    source.write_text(json.dumps({"files":[{"path":data.name,"sha256":digest(data)}]}),encoding="utf-8")
    manifest = tmp_path/"validation.json"
    evidence = {"status":"passed","case_id":"test-case","script_sha256":digest(script),
                "helper_sha256":digest(helper),"source_manifest_sha256":digest(source),
                "checks":{"completed":True},"artifacts":[{"path":output.name,"sha256":digest(output)}]}
    manifest.write_text(json.dumps(evidence),encoding="utf-8")
    row = {"unit_id":"test-case","case_id":"test-case","language":"python","source_title":"QC","source_path":"case.py","local_code_path":"case.py","tasks":["qc"],"source_version":digest(script),"tested_input_manifest":"inputs.json","tested_input_manifest_sha256":digest(source),"validation_manifest":"validation.json","tested_helper_path":"common.py","tested_helper_sha256":digest(helper),"validation_status":"smoke-tested-fixed-input","status":"smoke-tested-fixed-input"}
    (index/"code_units.jsonl").write_text(json.dumps(row)+"\n",encoding="utf-8")
    normal = query.query_library("QC",root=tmp_path)[0]
    assert normal["validation_status"] == "validation-files-unverified"
    assert normal["historical_validation_status"] == "smoke-tested-fixed-input"
    assert normal["evidence_status"] == "manifests-matched"
    assert query.query_library("QC",root=tmp_path,verify_files=True)[0]["evidence_status"] == "files-verified"

    for file, original in [(data,"fixed input"),(output,"fixed output")]:
        file.unlink()
        assert query.query_library("QC",root=tmp_path)[0]["evidence_status"] == "missing"
        file.write_text("tampered",encoding="utf-8")
        assert query.query_library("QC",root=tmp_path,verify_files=True)[0]["evidence_status"] == "changed"
        file.write_text(original,encoding="utf-8")

    evidence["checks"]["completed"] = False
    manifest.write_text(json.dumps(evidence),encoding="utf-8")
    assert query.query_library("QC",root=tmp_path)[0]["evidence_status"] == "failed-checks"
    evidence["checks"]["completed"] = True
    manifest.write_text(json.dumps(evidence),encoding="utf-8")
    helper.write_text("# changed helper",encoding="utf-8")
    stale = query.query_library("QC",root=tmp_path)[0]
    assert stale["validation_status"] == stale["status"] == "validation-evidence-stale"
    helper.write_text("# fixed helper",encoding="utf-8")
    evidence["status"] = "failed"; manifest.write_text(json.dumps(evidence),encoding="utf-8")
    assert query.query_library("QC",root=tmp_path)[0]["validation_status"] == "validation-evidence-stale"
