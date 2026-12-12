# Example Case Index

| File | Type | One-line Description | Source Files | External References |
|:---|:---|:---|:---|:---|
| [scst_core_validation_registry.md](scst_core_validation_registry.md) | example-case | PBMC、8供体配对pseudobulk与Visium的六项R/Python实测登记；结论限于固定输入。 | `examples/core/` | public data, local run |
| [core/README.md](core/README.md) | example-guide | 独立环境、输入契约、显式运行与跨项目下载脚本使用。 | `examples/core/publication_manifest.json` | official sources |
| [chapter06/README.md](chapter06/README.md) | example-case | 第6章两语言PBMC归一化/HVG与scran、SCT、解析Pearson扩展，固定输入验证。 | `examples/chapter06/` | 10x, OSCA, Scanpy/Seurat |

| [scst_book_light_example_registry.md](scst_book_light_example_registry.md) | example-case | SCST 在线教材轻量实例登记，当前默认 smoke-planned 或 source-backed。 | `references/book_chapter_map.md` | local |
| [wolai_sp00_case_catalog.md](wolai_sp00_case_catalog.md) | example-case | wolai SP00 空间转录组课程候选案例目录，未声明本地跑通。 | `materials/markdown/wolai_sp00/wolai_pages.json` | wolai |
| [code_materials_teaching_index.md](code_materials_teaching_index.md) | example-case | 按任务模块组织的教材代码素材目录。 | `materials/markdown/code_library/code_units.jsonl` | generated |

| [chapter10/README.md](chapter10/README.md) | example-case | 第10章8供体Kang配对两语言连续路线与实际差异。 | chapter10 | Kang / DESeq2 / PyDESeq2 |
| [chapter17/README.md](chapter17/README.md) | example-case | 第17章同源Visium对象、图像、坐标与基础QC两语言实测。 | chapter17 | OSTA / SpatialExperiment / AnnData |
| [spatial/README.md](spatial/README.md) | example-case | Python 检查 Xenium 细胞表、CosMx RNA 与 FOV，以及 Visium HD 分割输出。 | spatial | 10x / NanoString / GEO |
| [scst_teaching_case_registry.md](scst_teaching_case_registry.md) | example-case | 详细样章新case ID、固定输入范围与未运行专项。 | chapter10 / chapter17 | local run |
| [Science TLS 图像实例](studies/tls-he-guide.md) | example-case | 第 24 章核对 H&E 单视窗检测、两种裁图与两步分期。已有标签另用 [R 汇总](studies/tls_maturation_by_section.R)。 | [实测](studies/tls-he-validation.json) | Cho et al. / TCGA / HookNet-TLS |
| [肺鳞癌整片 TLS](studies/tls-he-whole.md) | example-case | 第 24 章从图像选窗，合并概率并核对人工轮廓，再按结构和切片读取分期结果。 | [整片实测](studies/tls-he-whole-validation.json) | TCGA / van Rijthoven et al. / Cho et al. |
