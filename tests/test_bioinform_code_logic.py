from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "ingest" / "bioinform_code_logic.py"


def load_module():
    spec = importlib.util.spec_from_file_location("bioinform_code_logic", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def touch(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def touch_notebook(path: Path, code_cells: list[str]) -> None:
    payload = {
        "cells": [
            {"cell_type": "markdown", "source": ["ignored"]},
            *[
                {"cell_type": "code", "source": cell.splitlines(keepends=True), "outputs": [{"text": "ignored"}]}
                for cell in code_cells
            ],
        ],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_scan_code_root_classifies_files_roles_and_notebook_code(tmp_path):
    bio = load_module()
    root = tmp_path / "Bioinform"
    touch(
        root / "SC00" / "01_GZ_scRNA_single_sample" / "scripts" / "01_qc.R",
        'library(Seurat)\nobj <- NormalizeData(obj)\nobj <- RunPCA(obj)\nDimPlot(obj)\n',
    )
    touch_notebook(
        root / "SC00" / "GZ_ST" / "scripts" / "03-visium_scanpy.ipynb",
        ["import scanpy as sc\nadata = sc.read_visium('sample')\nsc.pl.spatial(adata)\n"],
    )
    touch(root / "SC00" / "GZ_ST" / "scripts" / ".ipynb_checkpoints" / "03-checkpoint.R", "DimPlot(obj)\n")
    touch(root / "SC00" / "old" / "legacy.R", "NormalizeData(obj)\n")
    touch(root / "scStroke" / "scripts" / "02_case.R", "FindMarkers(obj)\nCellChatDB <- CellChatDB.human\n")
    touch(root / "SC00" / "resource" / "seurat-wrappers-master" / "R" / "velocity.R", "RunVelocity(obj)\n")

    result = bio.scan_code_root(root)
    by_path = {record["relative_path"]: record for record in result["records"]}

    assert len(result["records"]) == 6
    assert by_path["SC00/01_GZ_scRNA_single_sample/scripts/01_qc.R"]["language"] == "r"
    assert by_path["SC00/01_GZ_scRNA_single_sample/scripts/01_qc.R"]["role"] == "method_training_project"
    assert by_path["SC00/01_GZ_scRNA_single_sample/scripts/01_qc.R"]["eligible_for_pattern"] is True
    assert {"post-count-qc", "visualization"}.issubset(
        set(by_path["SC00/01_GZ_scRNA_single_sample/scripts/01_qc.R"]["logic_tags"])
    )
    assert by_path["SC00/GZ_ST/scripts/03-visium_scanpy.ipynb"]["language"] == "notebook"
    assert "spatial-io-qc" in by_path["SC00/GZ_ST/scripts/03-visium_scanpy.ipynb"]["logic_tags"]
    assert by_path["SC00/GZ_ST/scripts/.ipynb_checkpoints/03-checkpoint.R"]["role"] == "checkpoint_or_cache"
    assert by_path["SC00/old/legacy.R"]["role"] == "old_or_archive"
    assert by_path["scStroke/scripts/02_case.R"]["role"] == "application_case"
    assert by_path["scStroke/scripts/02_case.R"]["eligible_for_pattern"] is False
    assert by_path["SC00/resource/seurat-wrappers-master/R/velocity.R"]["role"] == "third_party_package"


def test_duplicate_groups_merge_exact_and_normalized_duplicates(tmp_path):
    bio = load_module()
    root = tmp_path / "Bioinform"
    code = "library(Seurat)\nobj <- NormalizeData(obj)\nobj <- RunPCA(obj)\n"
    touch(root / "SC00" / "a" / "scripts" / "qc.R", code)
    touch(root / "SC00_TA" / "scripts_01-regular_step" / "qc_copy.R", code)
    touch(root / "SC00" / "b" / "scripts" / "qc_comment_variant.R", "# comment\n" + code.replace(" ", "  "))

    result = bio.scan_code_root(root)

    duplicate_groups = result["duplicate_groups"]
    assert duplicate_groups
    assert any(group["kind"] == "exact" and len(group["source_paths"]) == 2 for group in duplicate_groups)
    assert any(group["kind"] == "normalized" and len(group["source_paths"]) == 3 for group in duplicate_groups)

    logic_units = result["logic_units"]
    assert len([unit for unit in logic_units if unit["module_id"] == "post-count-qc"]) == 1
    unit = next(unit for unit in logic_units if unit["module_id"] == "post-count-qc")
    assert unit["canonical_source"].endswith("qc.R")
    assert len(unit["source_paths"]) == 3


def test_logic_classification_covers_required_modules(tmp_path):
    bio = load_module()
    root = tmp_path / "Bioinform"
    touch(root / "SC00" / "04_GZ_STARsolo" / "scripts" / "solo_io.R", "STARsolo FASTQ whitelist loom velocyto\n")
    touch(root / "SC00_GRN" / "scripts" / "03_after_scenic.R", "SCENIC AUCell regulon specificity TF module\n")
    touch(root / "GZ" / "11_GZ_ST" / "scripts" / "04-deconv_RCTD.R", "RCTD cell2location label transfer Visium\n")
    touch(root / "SP00-CellNiche-2025" / "analysis_cosmx" / "niche.Rmd", "BANKSY BayesSpace niche cooccurrence hotspot CosMx\n")
    touch(root / "SC00" / "GZ_CCC" / "scripts" / "ccc.R", "CellChat LIANA NicheNet COMMOT ligand receptor\n")

    tags_by_path = {record["relative_path"]: record["logic_tags"] for record in bio.scan_code_root(root)["records"]}

    assert "fastq-to-count" in tags_by_path["SC00/04_GZ_STARsolo/scripts/solo_io.R"]
    assert "grn-regulon" in tags_by_path["SC00_GRN/scripts/03_after_scenic.R"]
    assert "spatial-deconvolution" in tags_by_path["GZ/11_GZ_ST/scripts/04-deconv_RCTD.R"]
    assert "spatial-niche-domain" in tags_by_path["SP00-CellNiche-2025/analysis_cosmx/niche.Rmd"]
    assert "spatial-communication" in tags_by_path["SC00/GZ_CCC/scripts/ccc.R"]


def test_module_units_prefer_specific_canonical_sources(tmp_path):
    bio = load_module()
    root = tmp_path / "Bioinform"
    touch(root / "GZ" / "GZ06_GSEA" / "replotGSEA.R", "ggplot(data, aes(coords, value))\n")
    touch(root / "GZ" / "11_GZ_ST" / "scripts" / "02-visium_seurat.R", "Load10X_Spatial('sample')\nSpatialFeaturePlot(obj)\n")
    touch(root / "SC00_GRN" / "scripts" / "03_after_scenic.R", "SCENIC AUCell regulon specificity\n")

    units = {unit["module_id"]: unit for unit in bio.scan_code_root(root)["logic_units"]}

    assert units["spatial-io-qc"]["canonical_source"] == "GZ/11_GZ_ST/scripts/02-visium_seurat.R"
    assert units["grn-regulon"]["canonical_source"] == "SC00_GRN/scripts/03_after_scenic.R"


def test_catalog_generation_writes_frontmatter_and_indexes(tmp_path):
    bio = load_module()
    project = tmp_path / "project"
    root = tmp_path / "Bioinform"
    for rel in [
        "materials/markdown/_index.md",
        "knowledge/sources/_index.md",
        "knowledge/methods/_index.md",
        "patterns/_index.md",
        "flashcards/_index.md",
        "references/_index.md",
        "log.md",
    ]:
        touch(project / rel, "# Index\n\n| File | Type | One-line Description | Source Files | External References |\n|:---|:---|:---|:---|:---|\n")
    touch(root / "SC00" / "01_GZ_scRNA_single_sample" / "scripts" / "01_qc.R", "NormalizeData(obj)\nFindVariableFeatures(obj)\nRunUMAP(obj)\n")

    result = bio.write_catalog(root, project_root=project)

    assert (project / "materials/markdown/bioinform_code_logic/code_manifest.jsonl").exists()
    assert (project / "materials/markdown/bioinform_code_logic/logic_units.jsonl").exists()
    assert (project / "references/bioinform_code_logic_source_manifest.csv").exists()
    method_map = (project / "knowledge/methods/bioinform_code_logic_method_map.md").read_text(encoding="utf-8")
    patterns = (project / "patterns/bioinform_code_logic_patterns.md").read_text(encoding="utf-8")
    cards = (project / "flashcards/bioinform_code_logic_seed_cards.tsv").read_text(encoding="utf-8")

    assert result["record_count"] == 1
    assert "title: G Bioinform 代码逻辑方法图谱" in method_map
    assert "post-count-qc" in method_map
    assert "validation_status" in patterns
    assert "generated" in patterns
    assert "bioinform-code-logic" in cards
    assert "bioinform_code_logic_patterns.md" in (project / "patterns/_index.md").read_text(encoding="utf-8")
