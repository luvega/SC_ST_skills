# External Skill Routing

Use this file when SCST needs to bridge to external or locally installed skills without copying their full contents into `scst/`.

## Source

- External audit index: [K-Dense skill audit](../../references/kdense_skill_audit.md)
- Local report: `outputs/maintenance/external_skill_audit/kdense_skill_audit.md`
- K-Dense source repository: <https://github.com/K-Dense-AI/scientific-agent-skills>
- Audited commit: `209390194c85b3466259853417eeac81ea4f0976`

## Routing Table

| Request type | Preferred route | External/local skill bridge | Boundary |
|:---|:---|:---|:---|
| Python scRNA-seq QC, clustering, markers, UMAP | `Scanpy/AnnData` platform slice | `scanpy`, `anndata` | Treat external skill as method reference; use local source paths for SCST code reuse. |
| Advanced integration, transfer learning, multimodal models | Downstream/statistical route | `scvi-tools` | Require explicit model, covariates, training inputs, and validation plan. |
| RNA velocity | Downstream statistics | `scvelo` | Require spliced/unspliced layers or velocity-ready count generation evidence. |
| Public atlas discovery | Source discovery | `cellxgene-census` | Atlas queries can support examples; they do not validate local training code. |
| Pseudobulk/bulk DE | Downstream statistics | `pydeseq2`, `statsmodels`, local `statistical-analysis` | Record statistical unit, design formula, contrast, and multiple-testing correction. |
| Marker/DE gene-set interpretation | Downstream statistics | `pathway-enrichment` | Separate ORA, GSEA, ssGSEA/GSVA, background universe, and gene ID mapping. |
| Ligand-receptor, niche, co-localization graph | Downstream statistics | local `networkx` | Network plots require edge definitions and statistical provenance. |
| Real-data figures | [Figure planning](figure-planning.md) | `scipilot-figure-skill` for chart selection and review, `figure-library` on request for references or templates | SCST owns the study design. Record data, commands and validation separately from template status. |
| Structural workflow diagram | Book visual route | local `markdown-mermaid-writing` | Mermaid is the version-controlled source format. |
| Polished concept or mechanism figure | Book visual route | local `scientific-schematics` | Use after a source-backed Mermaid/text brief; record prompt and review status. |
| Chapter summary or teaching infographic | Book visual route | K-Dense `infographics` reference | Use for visual communication only; do not encode unverified result claims. |

## Book Visual Rules

Use these source labels for SCST book figures:

| Label | Meaning | Required evidence |
|:---|:---|:---|
| `local-run output` | Figure generated from local analysis code or validated runner | command, input data, output path, validation status |
| `source-backed schematic` | Hand-authored or Mermaid schematic derived from local source summaries | source files and diagram source |
| `generated schematic` | AI-generated concept/mechanism/workflow diagram | prompt, source brief, tool/skill, date, human review |
| `generated infographic` | AI-generated chapter summary or teaching visual | prompt, source brief, tool/skill, date, human review |

Generated schematics and infographics must not be treated as analysis outputs, validation evidence, or reproductions of copyrighted paper figures.

## Update Rule

Refresh the local audit before changing this file:

```powershell
python scripts\maintenance\audit_kdense_skills.py --write-report
```

Only promote stable routing summaries into this file. Keep full external skill text and cloned repositories under `outputs/` or the external source.
