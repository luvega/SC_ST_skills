---
title: K-Dense skill audit for SCST
created: 2026-06-22
type: maintenance
status: active
topics: [external-skills, kdense, scst, book-visuals]
source_files:
  - outputs/maintenance/external_skill_audit/kdense_skill_candidates.tsv
related:
  - ../scst/references/external-skill-routing.md
wiki_role: maintenance
source_count: 17
last_reviewed: 2026-06-22
claims: []
relations:
  - type: derived_from
    target: outputs/maintenance/external_skill_audit/kdense_skill_candidates.tsv
---

# K-Dense skill audit for SCST

本页是从 K-Dense `scientific-agent-skills` 晋级出的精简索引。它用于 SCST 路由和在线书籍建设，不安装、不镜像、不复制外部 skill 正文。

## Source

- Repository: <https://github.com/K-Dense-AI/scientific-agent-skills>
- Audited commit: `209390194c85b3466259853417eeac81ea4f0976`
- Upstream scope observed by audit: 147 skills
- Local report: `outputs/maintenance/external_skill_audit/kdense_skill_audit.md`

## Candidate Layers

| Layer | Skills | SCST use |
|:---|:---|:---|
| Analysis core | `scanpy`, `anndata`, `scvi-tools`, `scvelo`, `cellxgene-census` | Python/scverse route for object IO, QC, integration, velocity, public atlas discovery |
| Downstream statistics and interpretation | `pathway-enrichment`, `pydeseq2`, `statsmodels`, `statistical-analysis`, `networkx`, `umap-learn` | DE, enrichment, model diagnostics, networks, embedding interpretation |
| Book visual communication | `matplotlib`, `seaborn`, `scientific-visualization`, `scientific-schematics`, `infographics`, `markdown-mermaid-writing` | Real-data figures, Mermaid source diagrams, generated schematics, chapter infographics |

## Integration Decision

| Skill | Decision | Boundary |
|:---|:---|:---|
| `scanpy` | summarize-and-route | Use as external Python workflow reference; still rely on local SCST provenance for code reuse. |
| `anndata` | summarize-and-route | Use for `.h5ad`, sparse/backed mode, and object schema routing. |
| `scvi-tools` | summarize-and-route | Use for advanced probabilistic integration, transfer learning, and multimodal/spatial models. |
| `scvelo` | summarize-and-route | Use for RNA velocity route only when spliced/unspliced layers or velocity-ready inputs exist. |
| `cellxgene-census` | summarize-and-route | Use for public atlas discovery, not for local-data analysis validation. |
| `pathway-enrichment` | summarize-and-route | Use for ORA/GSEA/ssGSEA decisions after marker or DE tables. |
| `pydeseq2` | summarize-and-route | Use as Python bulk/pseudobulk DE reference; preserve pseudobulk sample design. |
| `statsmodels` | summarize-and-route | Use for explicit statistical models and diagnostics. |
| `statistical-analysis` | bridge-not-copy | Local skill exists; use as guided test-selection/reporting bridge. |
| `networkx` | bridge-not-copy | Local skill exists; use for ligand-receptor, niche, graph, and communication network patterns. |
| `umap-learn` | summarize-and-route | Use for embedding method detail, not as biological proof. |
| `matplotlib` | bridge-not-copy | Covered by local scientific-visualization routes. |
| `seaborn` | bridge-not-copy | Covered by local scientific-visualization routes. |
| `scientific-visualization` | bridge-not-copy | Local skill exists; use for publication-ready real-data figures. |
| `markdown-mermaid-writing` | bridge-not-copy | Local skill exists; Mermaid remains the default source format for structural diagrams. |
| `scientific-schematics` | bridge-not-copy | Local skill exists; use only for generated concepts/workflows after Mermaid/source brief. |
| `infographics` | summarize-for-book-visual-routing | No local exact skill; use as external reference for chapter summaries and teaching visual aids. |

## Book Visual Boundary

- Real-data figures: use `bioinformatics-figureya-plotting`, `matplotlib`, `seaborn`, or `scientific-visualization`; record source data and command.
- Structural diagrams: write Mermaid first; upgrade to generated schematic only when a polished bitmap helps the book.
- Generated schematics and infographics: record prompt, source brief, generation date, tool/skill, review status, and whether the image contains real data.
- Generated visuals are communication artifacts, not analysis validation evidence.
- Do not imitate paper figures, claim local results from generated art, or publish unreviewed third-party assets.
