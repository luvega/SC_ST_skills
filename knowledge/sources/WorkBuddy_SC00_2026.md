---
title: "WorkBuddy SC00 2026 课程、OSCA/OSTA 与 Python 最佳实践素材"
created: 2026-10-03
type: source-summary
status: active
topics: [single-cell, spatial-transcriptomics, R, Python, source-provenance, course-materials]
source_files:
  - materials/raw/workbuddy_sc00_2026/
  - materials/markdown/workbuddy_sc00_2026/source_manifest.jsonl
related: [../../materials/markdown/workbuddy_sc00_2026/_index.md]
wiki_role: source-summary
source_count: 388
last_reviewed: 2026-10-03
claims: []
relations:
  - type: derived_from
    target: ../../materials/raw/workbuddy_sc00_2026/
  - type: extends
    target: OSCA.md
  - type: extends
    target: OSTA.md
---

# WorkBuddy SC00 2026 素材来源与使用边界

来源为 `E:/WorkBuddy/SC00_2026` 的不可改写本地快照。全套书籍镜像、译文、课程转录、图片、视频附件和 HTML 仍在 raw 层；可检索文本与 manifest 在 [本地派生入口](../../materials/markdown/workbuddy_sc00_2026/_index.md)。这不是公开教材的完整版权交付包。

## 来源身份与版本

| 来源 | 原始英文 | 衍生材料 | 本次作用 |
|:---|---:|:---|:---|
| OSCA | 55 章，含 15 章 advanced | 55 章中文译文 | QC、归一化、特征选择、轨迹、nuclei、双细胞、多样本统计与实践案例 |
| OSTA | 46 个 Markdown 页面，v1.3.1，2026-07-11 编译 | 中文译文与附加整理说明 | 新平台、图像/分割、邻域、空间统计和跨平台流程；与旧版本并存 |
| Single-cell Best Practices | 50 个内容页，2026-09-08 快照 | 50 章中文译文 | Scanpy/AnnData、条件比较、GRN、velocity、空间与多模态对照 |
| 课程素材 | 84 个 Markdown 派生文件 | 转写、精修稿、智能纪要、要点摘要及课程笔记 | 找到讲解脉络、原代码线索和教材补充问题 |

原始英文书籍作为方法核对入口。中文译文、精校口播及 AI 摘要均没有系统人工核对记录；它们用于定位和辅助解释。即使文件名包含“精校”或“专业译本”，也不能直接晋级为已核实科学结论。

每个文档 manifest 保存身份、版本、原 URL、raw/derived 路径、SHA-256、派生关系和链接处理记录。英文与中文相同代码只建一个候选，保留两个来源；不同代码版本不合并。旧 OSTA/OSCA 的来源与旧 code unit ID 保留。

## 可检索代码和证据限制

独立解析器保留 Quarto chunk 标签和 `#|` 选项、所在标题、前文、行号与原代码。显式输出围栏和纯 knitr 输出写入 output 层。文字/口播中的包名与函数名写入 mention 层；mention 不能直接运行。代码属于来源候选，只有独立 runner、数据、环境和实测记录才能晋级特定适配代码。

统一 [代码库](../../materials/markdown/code_library/_index.md) 同时纳入已登记 `G:/Bioinform` 代码的实际文件内容；不重新扫描整个盘。其原项目输入路径、资源、对象和依赖仍需适配。公开教材使用独立精选脚本与原创解释，不把原始课程代码整套复制到公开层。

## 许可与引用

[许可证记录](../../references/workbuddy_source_licenses.json) 按文字、代码和图像分开登记官方证据。OSCA landing 与子包声明 CC BY；OSTA v1.3.1 包声明 CC BY 4.0。Theis 官方仓库 LICENSE 为 Apache 2.0，网站内容和第三方图像需进一步按来源检查。课程转录/截图没有统一再发布授权记录。

使用原书需保留作者、标题、URL、版本和改动说明；使用软件和数据还需保留其各自引用要求。引用：[OSCA 原站](https://bioconductor.org/books/release/OSCA/)、[OSTA 原站](https://lmweber.org/OSTA/)、[OSTA 包许可](https://raw.githubusercontent.com/lmweber/OSTA/devel/DESCRIPTION)、[Single-cell Best Practices 官方仓库](https://github.com/theislab/single-cell-best-practices)、[该仓库 LICENSE](https://raw.githubusercontent.com/theislab/single-cell-best-practices/master/LICENSE)。

## 版本提醒与维护

2026-10-03 核对时，OSCA.basic 当前上游已经说明大量内容迁到 scrapbook；OSCA.multisample 当前上游使用 scrapper。当前教材使用的是固定本地镜像，运行脚本必须核对实际安装版本，不能把镜像上的 API 当作当前唯一流程。参见 [OSCA.basic DESCRIPTION](https://raw.githubusercontent.com/OSCA-source/OSCA.basic/master/DESCRIPTION) 和 [OSCA.multisample DESCRIPTION](https://raw.githubusercontent.com/OSCA-source/OSCA.multisample/master/DESCRIPTION)。

派生转换不补造原镜像缺失目标。能解析的内部文档与图片链接指向派生文本或 raw 中的原资产；不能解析的目标变成可读原链接文字，并在 manifest 保留待核对记录。重建入口为 `scripts/ingest/workbuddy_sc00_2026.py --write`，随后重建统一代码库，完成素材清点和链接检查。
