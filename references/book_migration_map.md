# 12章到25章迁移台账

旧文件保留且不在当前导航。完整执行前快照：`outputs/maintenance/restructure_20261003/repository/book`。迁移以扩写正文而非旧目录名或薄 qmd 为准，重用专题与计数见执行报告。

| 新章 | 旧正文专题 | 保留字数 | 代码块 |
|:---|:---|---:|---:|
| 01 | 10-downstream-statistics:10.1 | 2289 | 1 |
| 02 | 03-three-row-model:3.1; 03-three-row-model:3.2; 03-three-row-model:3.3; 03-three-row-model:3.8; 03-three-row-model:3.9 | 5105 | 1 |
| 03 | 02-environment-objects:2.1 | 4125 | 4 |
| 04 | 02-environment-objects:2.2; 02-environment-objects:2.3; 02-environment-objects:2.4; 02-environment-objects:2.5 | 20145 | 15 |
| 05 | 04-scrna-core-workflow:4.1; 04-scrna-core-workflow:4.2; 04-scrna-core-workflow:4.3; 04-scrna-core-workflow:4.5; 04-scrna-core-workflow:4.6 | 9096 | 1 |
| 06 | 04-scrna-core-workflow:4.4 | 3589 | 1 |
| 07 | 无同主题完整旧稿；新增方法叙述 | 0 | 0 |
| 08 | 05-scanpy-anndata:5.1; 05-scanpy-anndata:5.2; 05-scanpy-anndata:5.3; 10-downstream-statistics:10.2 | 11597 | 5 |
| 09 | 05-scanpy-anndata:5.4 | 4160 | 2 |
| 10 | 10-downstream-statistics:10.3 | 3166 | 3 |
| 11 | 10-downstream-statistics:10.4 | 2350 | 1 |
| 12 | 06-seurat-bioconductor:6.1; 06-seurat-bioconductor:6.2; 06-seurat-bioconductor:6.3 | 9556 | 5 |
| 13 | 06-seurat-bioconductor:6.4 | 2489 | 1 |
| 14 | 06-seurat-bioconductor:6.5 | 4121 | 2 |
| 15 | 无同主题完整旧稿；新增方法叙述 | 0 | 0 |
| 16 | 07-visium-hd:7.1; 07-visium-hd:7.2; 07-visium-hd:7.4; 07-visium-hd:7.5 | 15866 | 8 |
| 17 | 08-xenium-cosmx-codex:8.1; 08-xenium-cosmx-codex:8.2; 08-xenium-cosmx-codex:8.3; 08-xenium-cosmx-codex:8.4; 08-xenium-cosmx-codex:8.5; 08-xenium-cosmx-codex:8.6; 08-xenium-cosmx-codex:8.7 | 18576 | 10 |
| 18 | 09-joint-single-cell-spatial:9.7 | 2742 | 2 |
| 19 | 09-joint-single-cell-spatial:9.6 | 1885 | 1 |
| 20 | 09-joint-single-cell-spatial:9.1; 09-joint-single-cell-spatial:9.2; 09-joint-single-cell-spatial:9.3; 09-joint-single-cell-spatial:9.4; 09-joint-single-cell-spatial:9.5; 09-joint-single-cell-spatial:9.8 | 12385 | 6 |
| 21 | 10-downstream-statistics:10.5; 10-downstream-statistics:10.6 | 11020 | 9 |
| 22 | 01-introduction:1.5 | 696 | 0 |
| 23 | 11-case-library:11.1; 11-case-library:11.4; 11-case-library:11.6; 11-case-library:11.7 | 11619 | 6 |
| 24 | 11-case-library:11.5 | 4417 | 3 |
| 25 | 使用者接口与跨项目操作新增；原12模板及管理专题迁入附录05 | 0 | 0 |

旧 `12-code-patterns-templates` 的12.1–12.8与 `11-case-library` 的11.2/11.3/11.8共11个专题完整保留于 `book/appendices/05-source-maintenance.qmd`。它们集中说明来源、许可、记录与代码晋级；当前第25章聚焦研究者的检索、方案、模板调用与跨项目使用。

## 一致性与公开边界

active 25章 body-only `正文.md` 与 qmd body 完全同步；旧12目录作为来源保留，其旧同步差异不作全局修补。发布仅渲染白名单页面，代码 eval:false。管理层 Markdown 链接在公开正文中降为 literal provenance 路径，来源关系保留 YAML/manifest，不公开课程全文或译本。

## 统计校正

Kang 为8供体两条件配对：sample=replicate×label，设计采用~replicate+label。来源的~label演示和“16独立患者”式解释不可机械继承。PBMC单供体与单片Visium不能替代多样本条件比较。
