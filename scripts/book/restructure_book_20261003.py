"""Preview the historical 25-chapter migration from an immutable snapshot.

Default: inspect and report. --write writes ONLY an isolated preview under outputs/.
Authored active chapters are maintained in 正文.md and synchronized separately.
This tool never rewrites raw materials, active chapters or historical chapters.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chapter_task_content import SOURCES, INHERITED, NOTES, EXAMPLES, MAINTENANCE_INHERITED

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / "book"
SNAPSHOT = ROOT / "outputs/maintenance/restructure_20261003/repository/book"
MANIFEST = ROOT / "references/scst_chapters.json"
REPORT_DIR = ROOT / "outputs/maintenance/restructure_20261003"
DATE = "2026-10-03"
OSTA_IDS = {
    "07_Example_Datasets": "bkg-example-datasets", "08_Python_Interoperability": "bkg-python-interoperability",
    "02_Sequencing_based_Platforms/01_Introduction": "seq-introduction",
    "02_Reads_to_Counts": "seq-reads-to-counts", "05_Deconvolution": "seq-deconvolution",
    "02_Segmentation": "img-segmentation", "03_Quality_Control": "img-quality-control",
    "05_Neighborhood_Analysis": "img-neighborhood-analysis", "04_Feature_Selection_Testing": "ind-feature-selection-testing",
    "06_Spatial_Statistics": "ind-spatial-statistics", "01_Differential_Spatial_Patterns": "mul-differential-spatial-patterns",
    "02_Differential_Colocalization": "mul-differential-colocalization", "03_Workflow_Xenium_Visium": "crs-workflow-xenvis",
}
CORE = {
    "pbmc": [("R", "scst-core-pbmc-r", "pbmc3k.R"), ("Python", "scst-core-pbmc-python", "pbmc3k.py")],
    "pseudobulk": [("R", "scst-core-pseudobulk-r", "kang_pseudobulk.R"), ("Python", "scst-core-pseudobulk-python", "kang_pseudobulk.py")],
    "visium": [("R", "scst-core-visium-r", "visium.R"), ("Python", "scst-core-visium-python", "visium.py")],
}


def split_frontmatter(text: str) -> tuple[str, str]:
    if text.startswith("---\n"):
        match = re.search(r"\n---\s*\n", text[4:])
        if match:
            end = 4 + match.end()
            return text[:end], text[end:].lstrip("\n")
    return "", text


def numbered_sections(text: str) -> list[tuple[str, str]]:
    """Read true second-level numbered headings, ignoring printed code output."""
    chunks, lines, current, in_fence = [], [], None, False
    for line in text.splitlines(keepends=True):
        if re.match(r"^\s*(`{3,}|~{3,})", line):
            in_fence = not in_fence
        heading = None if in_fence else re.match(r"^##\s+(\d+\.\d+)\s+(.*)", line)
        if heading:
            if current is not None:
                chunks.append((current, "".join(lines).rstrip()))
            current, lines = heading.group(1), [line]
        elif not in_fence and line.startswith("## "):
            if current is not None:
                chunks.append((current, "".join(lines).rstrip()))
            current, lines = None, []
        elif current is not None:
            lines.append(line)
    if current is not None:
        chunks.append((current, "".join(lines).rstrip()))
    return chunks


def public_links(text: str, origin: Path) -> str:
    """Keep official URLs and publishable book paths; demote provenance links.

    No link rewriting occurs inside code fences. Managed source paths become
    literal text and remain traceable in chapter YAML and the migration report.
    """
    lines, in_fence = [], False
    pattern = re.compile(r"(!?)\[([^\]]*)\]\(([^)]+)\)")
    for line in text.splitlines():
        if re.match(r"^\s*(`{3,}|~{3,})", line):
            in_fence = not in_fence
        if not in_fence:
            def rewrite(m):
                image, label, target = m.groups()
                value = target.strip().strip("<>")
                if value.startswith(("http://", "https://", "#", "mailto:")):
                    return m.group(0)
                resolved = (origin / value.split("#", 1)[0]).resolve()
                if resolved.is_relative_to(BOOK) and (resolved.suffix == ".qmd" or "assets" in resolved.parts):
                    # New folders have equal depth; qmd links to legacy chapters
                    # are demoted because those pages are deliberately not rendered.
                    if "chapters" not in resolved.parts or resolved.parent.name not in LEGACY_SLUGS:
                        return m.group(0)
                return f"{label}（来源路径：`{value}`）" if label else f"`{value}`"
            line = pattern.sub(rewrite, line)
        lines.append(line)
    return "\n".join(lines)


def metadata_blocks(text: str, source_path: str) -> str:
    """Preserve source code, adding missing review metadata without running it."""
    pattern = re.compile(r"(^```([^\n]*)\n)(.*?)(^```\s*$)", re.MULTILINE | re.DOTALL)
    def add(m):
        opening, lang, body, closing = m.groups()
        if not re.search(r"\b(r|R|python|py|bash|sh|powershell|json|yaml|yml)\b", lang):
            return m.group(0)
        # JSON cannot carry comments: metadata sits immediately outside fence.
        defaults = {
            "source_path": source_path,
            "data_source": "原稿指定来源；未单独运行的片段保留原状态",
            "input_object": "以下原稿代码指定的对象；运行前核对前置步骤",
            "expected_output": "原稿所述对象/表格；需实测确认",
            "validation_status": "source-backed",
        }
        absent = [(k, v) for k, v in defaults.items() if not re.search(rf"\b{k}\s*:", body)]
        if not absent:
            return m.group(0)
        if "json" in lang.lower():
            prefix = "\n".join(f"`{k}`: `{v}`  " for k, v in absent) + "\n\n"
            return prefix + m.group(0)
        comments = "".join(f"# {k}: {v}\n" for k, v in absent)
        return opening + comments + body + closing
    return pattern.sub(add, text)


def historical_prose(text: str) -> str:
    """Clarify old chapter references and environment records outside code."""
    destinations = {"1": "现第1/22章", "2": "现第3/4章", "3": "现第2章", "4": "现第5–7章",
                    "5": "现第8/9章", "6": "现第12–14章", "7": "现第16/17章", "8": "现第17章",
                    "9": "现第18–20章", "10": "现第10/11/15/21章", "11": "现第23/24章", "12": "现第25章与维护附录"}
    result, in_fence = [], False
    for line in text.splitlines():
        if re.match(r"^\s*(`{3,}|~{3,})", line): in_fence = not in_fence
        if not in_fence:
            line = re.sub(r"第\s*(\d+)\s*(至|到)\s*第\s*(\d+)\s*章",
                          r"原稿第\1–\3章（当前主题见章节迁移表）", line)
            line = re.sub(r"(?<!原稿)第\s*(\d+)\s*章", lambda m: "原稿第" + m.group(1) + "章（" + destinations.get(m.group(1), "见迁移表") + "）", line)
            line = line.replace("当前 Python 环境", "该历史记录使用的 Python 环境")
            line = line.replace("当前环境的 `package_versions`", "该历史默认环境的 `package_versions`")
            line = line.replace("目前多数仍缺少", "旧稿记录时多数缺少")
            line = line.replace("本轮只在 book 层扩写", "原稿记录的该轮工作只在 book 层扩写")
            line = line.replace("由于当前本地 runner 因缺少 `scanpy` 未通过，代码仍只能标注为 `smoke-planned`", "该旧 helper 入口曾在当时默认环境因缺少 `scanpy` 失败，本片段未独立重跑，状态仍为 `smoke-planned`；新的同 archive 基础脚本已在独立环境通过限定输入测试")
            line = line.replace("未来本项目 runner 若采用 `scDblFinder`，应单独记录", "原稿提出若 runner 采用 `scDblFinder` 应单独记录；当前 R 核心入口已实际生成并保存 flags，本历史片段仍需分别核查")
        result.append(line)
    return "\n".join(result)


def source_url(relative: str) -> str:
    raw = ROOT / "materials/raw/workbuddy_sc00_2026" / relative
    text = raw.read_text(encoding="utf-8")
    match = re.search(r'^source:\s*["\']?(https?://[^"\'\s]+)', text, re.MULTILINE)
    if match:
        return match.group(1)
    if relative.startswith("OSTA_Book/"):
        stem = Path(relative).stem
        key = relative.removeprefix("OSTA_Book/").removesuffix(".md")
        slug = OSTA_IDS.get(key, OSTA_IDS.get(stem))
        if slug:
            # Prefer the locally ingested original page's exact source URL.
            page = ROOT / "materials/markdown/bioconductor_books/OSTA/pages" / (slug + ".md")
            if page.exists():
                found = re.search(r"https://bioconductor\.org/books/[^\]\s]+", page.read_text(encoding="utf-8").split("---", 2)[1])
                if found:
                    return found.group(0).strip("\"'")
            return "https://bioconductor.org/books/release/OSTA/"
        return "https://bioconductor.org/books/release/OSTA/"
    return ""


def quote(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def frontmatter(ch: dict) -> str:
    def field_list(name, values):
        return [f"{name}:"] + ["  - " + quote(v) for v in values] if values else [f"{name}: []"]
    lines = ["---", f"title: {quote(ch['title'])}", f"date: {quote(DATE)}", 'chapters_role: "core-chapter"',
             f"chapter_id: {quote(ch['id'])}", 'status: "draft"']
    lines += field_list("tasks", ch["tasks"]) + field_list("method_ids", ch["method_ids"])
    lines += field_list("core_case_ids", ch["core_case_ids"])
    lines += field_list("source_files", ["../../../" + p for p in ch["source_files"]])
    lines += ["claims:", "  - claim: \"正文为方法草稿；代码状态按片段和案例分别记录。\"", '    evidence_status: "source-backed"', "relations:"]
    for task in ch["tasks"]:
        lines += ['  - type: "applies_to"', f'    target: {quote("../../../materials/markdown/code_library/methods/" + task + ".md")}', f"    method_id: {quote(task)}"]
    for slug in ch["old_chapters"]:
        lines += ['  - type: "derived_from"', f'    target: {quote("../" + slug + "/正文.md")}']
    lines += ['skill_provenance:', '  - skill_name: "academic-chinese-style"', '    source: "local"',
              '    source_path_or_url: "C:/Users/xsui/.codex/skills/academic-chinese-style/SKILL.md"',
              '    used_for: "prose"', f'    date: "{DATE}"', '    output_status: "draft"',
              '    evidence_boundary: "文风审查不验证代码或生物学结论。"',
              '  - skill_name: "no-ai-slop"', '    source: "local"',
              '    source_path_or_url: "C:/Users/xsui/.codex/skills/no-ai-slop/SKILL.md"',
              '    used_for: "prose"', f'    date: "{DATE}"', '    output_status: "draft"',
              '    evidence_boundary: "remove-ai-flavor/stop-slop 文件未找到；按书籍写作规则手动审查，不声称执行这些 skill。"',
              "execute:", "  eval: false", "---", ""]
    return "\n".join(lines) + "\n"


def families(ch: dict) -> list[str]:
    if ch["id"] in {"05", "06", "07", "08"}: return ["pbmc"]
    if ch["id"] == "10": return ["pseudobulk"]
    if ch["id"] in {"16", "17", "24"}: return ["visium"]
    if ch["id"] == "23": return ["pbmc", "pseudobulk"]
    if ch["id"] == "25": return list(CORE)
    return []


def body(ch: dict) -> tuple[str, list[dict]]:
    ident, note = ch["id"], NOTES[ch["id"]]
    lines = [f"# {ch['title']}", "", note["lead"], "", "## 本章分节大纲", ""]
    lines += [f"{n}. {title}。" for n, (title, _) in enumerate(note["sections"], 1)]
    lines += ["", "## 课程来源", "", "SC00 与 SP00 课程提供任务情境和代码操作经验；WorkBuddy 2026 新课程提供补充问题、对象与方法材料。全文转录及译文只保留在本地来源层。本章结合下列英文方法材料编写中文叙述，包名、输入语义与验证边界分别核查。", ""]
    lines += [f"- `{p}`（来源档案路径；不在本书镜像全文）。" for p in SOURCES[ident]]
    lines += ["", "## 参考来源", ""]
    seen = set()
    for p in SOURCES[ident]:
        url = source_url(p)
        if url and url not in seen:
            lines.append(f"- [{Path(p).stem}]({url})。英文来源用于方法与输入约束，不代表本地运行。")
            seen.add(url)
    if not seen: lines.append("- 课程原稿与来源档案见章级 metadata；代码和生物学解释需独立验证。")
    lines += ["", "## 学习目标", ""] + ["- " + goal for goal in note["goal"]] + [""]
    for title, prose in note["sections"]:
        lines += ["## " + title, "", prose, ""]
    inherited = []
    if INHERITED[ident]:
        lines += ["## 既有方法稿的保留与衔接", "", "以下专题来自旧版长正文。历史节号保留用于追踪来源，当前阅读顺序以本章分节大纲为准。原稿中的示例输出属于来源输出；片段上的旧 validation_status 不因迁移或新核心测试而自动升级。", ""]
        for slug, prefixes in INHERITED[ident]:
            old = SNAPSHOT / "chapters" / slug / "正文.md"
            source_text = split_frontmatter(old.read_text(encoding="utf-8"))[1]
            found = {number: chunk for number, chunk in numbered_sections(source_text)}
            for number in prefixes:
                if number not in found: raise ValueError(f"Missing inherited section {slug}:{number}")
                chunk = found[number]
                original_chars = len(chunk)
                chunk = re.sub(r"^## (\d+\.\d+) (.+)", r"### 原稿专题 \1：\2", chunk, count=1)
                # Keep old cross-chapter numbers as explicitly historical markers.
                chunk = historical_prose(public_links(chunk, BOOK / "chapters" / slug))
                chunk = metadata_blocks(chunk, f"book/chapters/{slug}/正文.md#{number}")
                lines += [chunk, ""]
                inherited.append({"source": f"book/chapters/{slug}/正文.md", "section": number,
                                  "source_chars": original_chars, "kept_chars": len(chunk),
                                  "code_fences": chunk.count("```") // 2})
    lines += ["## 实例数据与代码", "", "### 输入约束明确的操作片段", "", "以下片段展示本章的一个审查或方法步骤。变量和输入文件必须来自真实前置步骤；完整流程需要继续核对来源、环境和产物。未独立运行的片段状态保持 `smoke-planned`。", ""]
    if ident in {"23", "24", "25"}:
        lines += ["核心脚本的隔离环境与显式 input/output 调用方式见[配套 README](../../assets/code/core/README.md)。注释中的仓库入口用于定位，实际运行使用该说明中的解释器、项目 R library 与绝对输入/输出参数。", ""]
    language, input_object, expected, code = EXAMPLES[ident]
    lines += [f"```{language}", "#| eval: false", f"# source_path: {ch['active_qmd']}; materials/raw/workbuddy_sc00_2026/{SOURCES[ident][0]}",
              "# data_source: 真实输入或本章所述公开数据；不生成替代数据",
              f"# input_object: {input_object}", f"# expected_output: {expected}", "# validation_status: smoke-planned", code, "```", ""]
    if families(ch):
        lines += ["### R/Python 核心运行入口", "", "2026-10-03 六项固定数据入口与三组跨语言契约通过独立环境本地运行；状态为 `smoke-tested-fixed-input`。实际检查见[公开验证记录](../../assets/code/core/validation_record.json)。这些入口只覆盖下表指定任务，未运行的专项保留原状态。", "", "| 语言 | case_id | 配套脚本 | 固定输入状态与范围 |", "|:---|:---|:---|:---|"]
        for family in families(ch):
            scope = {"pbmc": "PBMC 基础 post-count", "pseudobulk": "Kang 配对 pseudobulk", "visium": "Visium 读取、空间 QC 与坐标"}[family]
            for lang, case_id, script in CORE[family]:
                lines.append(f"| {lang} | `{case_id}` | [{script}](../../assets/code/core/{script}) | smoke-tested-fixed-input；{scope} |")
        lines += ["", "实际输入/输出目录及版本见公开配套代码中的输入说明；本地 runner 记录位于 `outputs/core_validation/`。完成下载或存在部分图表不等于案例成功，需核对退出状态及 manifest 的 checks。", ""]
        if "pbmc" in families(ch):
            lines += ["PBMC 两语言从同一 2700×32738 counts 开始，按固定教程规则各保留2638细胞、13656基因；R/Python 分别形成9/7个计算聚类。counts、QC 与保留barcode一致，cluster编号和候选标签继续需要复核。R 的95个 scDblFinder flag 在两语言共享记录，不作为额外删除规则；ambient RNA 校正尚未验证。", ""]
        if "pseudobulk" in families(ch):
            lines += ["Kang 两语言均纳入5696个 CD14+ Monocytes，保留全部8供体两条件配对，聚合为16样本；原15706基因聚合矩阵逐元素一致，总13052326 UMIs，过滤后3765基因使用 `~replicate+label`。本次 log2FC Pearson=0.99996821、绝对差中位数=0.00146037；不要求所有 P 值或显著列表相同。", ""]
        if "visium" in families(ch):
            lines += ["Visium 同源两语言为4992 spots×18085 genes，总115297808 UMIs；spot IDs、逐元素 counts、坐标一致，图像与 scalefactors 保留，scale comparison 容限为1e-12。单片基础测试未验证 SVG/domain、niche、解卷积、registration 或通讯。", ""]
    if ident == "23":
        lines += ["### 历史失败记录与新核心环境", "", "迁入原稿中的 `scst-book-pbmc-qc` 缺 Scanpy 失败属于旧环境/旧 runner 的历史记录。它继续保留原 case_id 与原状态；2026-10-03 新独立 Python/R 环境的六项 `scst-core-*` 已通过限定输入验收，两者不能互相覆盖或继承状态。", ""]
    if ident == "24":
        lines += ["### 实际空间 QC 图", "", "![同源 Breast Visium 的总计数与组织图像叠加](../../assets/figures/core-visium-spatial-qc.png)", "", "图中颜色表示 `log10(total_counts+1)`，规则点阵展示capture布局。该图用于检查位置/缩放和技术质量分布，不标定病理区域、细胞类型或通讯。", "", "图源标签：`local-run output`；source：`outputs/core_validation/visium_python/spatial_qc.png`；命令：`python examples/core/visium.py`（固定输入运行，实际命令/环境/SHA见公开验证记录）；代码：SCST原创适配；数据：OSTA.data 的 Visium_HumanBreast_Janesick / GSM7782699 / OSF 5n4q3；原数据 LICENSE.txt 为10x CC BY，保留来源署名。本书仅精选这张小图，未复制原图像目录或分析大对象。", ""]
    lines += ["### 预期输出与检查", "", f"- 本章片段预期：{expected}。", "- 输出中保留 sample/barcode/gene ID 与参数来源，按输入单位检查 shape、覆盖和数据语义。", "- 方法专项记录假设、必要数据层、参数、失败和解释限制；基础案例的通过状态不继承到专项。", "", "## 结果解释边界", "", note["boundary"], "", "## 可晋级素材", "", "完成输入、方法与产物核对后，可将具体步骤整理为 code pattern 或 example。每项晋级需要自己的来源、适配条件、实际命令和验证记录；本章仅提供可审查的方法稿。", "", "任务方法卡（本地管理层路径）：", ""]
    lines += [f"- `{task}` → `materials/markdown/code_library/methods/{task}.md`。" for task in ch["tasks"]]
    lines += ["", "章级 `relations` 连接方法卡；方法卡连接来源代码单元与案例。本地完整来源、转录和运行产物均通过这些管理记录追溯，不作为公开书籍下载链接。", ""]
    return "\n".join(lines), inherited


def support_frontmatter(title: str, role: str) -> str:
    return f'''---
title: {quote(title)}
date: "{DATE}"
chapters_role: {quote(role)}
source_files: ["../references/scst_chapters.json"]
status: "draft"
claims: []
relations: []
execute:
  eval: false
---

'''


def config(chapters):
    active = ["index.qmd", "outline.qmd"] + [f"chapters/{c['slug']}/index.qmd" for c in chapters]
    extra = ["cases/index.qmd", "cases/bioconductor-seed.qmd", "cases/training-2025-seed.qmd",
             "appendices/01-install-publish.qmd", "appendices/02-provenance-ci.qmd", "appendices/03-glossary.qmd",
             "appendices/04-chapter-migration.qmd", "appendices/05-source-maintenance.qmd", "appendices/references.qmd"]
    lines = ["project:", "  type: book", "  output-dir: _book", "  resources:", "    - assets/code/core/**",
             "    - assets/figures/core-visium-spatial-qc.png", "    - assets/figures/core-visium-spatial-qc.provenance.json", "  render:"]
    lines += ["    - " + p for p in active + extra]
    lines += ["", "book:", '  title: "SCST：单细胞与空间组学研究任务手册"',
              '  subtitle: "从研究设计、R/Python 分析到可审查的代码复用"', '  author: ["SCST contributors"]',
              f'  date: "{DATE}"', "  chapters:", "    - index.qmd", "    - outline.qmd"]
    current = None
    for ch in chapters:
        if ch["part"] != current:
            current = ch["part"]
            lines += ["    - part: " + quote(current), "      chapters:"]
        lines.append(f"        - chapters/{ch['slug']}/index.qmd")
    lines += ['    - part: "补充案例与附录"', "      chapters:"]
    lines += ["        - " + p for p in extra]
    lines += ["  search: true", "", "bibliography: references.bib", "filters:", "  - filters/single-chapter-title.lua", "", "format:", "  html:", "    theme: cosmo",
              "    css: assets/styles.css", "    toc: true", "    number-sections: true", "  pdf:",
              "    documentclass: scrreprt", "  epub:", "    cover-image: assets/cover-placeholder.svg", "", "execute:",
              "  eval: false", "  freeze: auto", "  echo: true", "  warning: false", "  message: false", "", "lang: zh", ""]
    return "\n".join(lines)


def supporting(chapters):
    index = support_frontmatter("使用指南", "front-matter") + '''# 单细胞与空间组学研究任务手册

本书面向需要读懂、选择和复用分析代码的研究者。25 章按研究任务安排：先确定实验设计与数据入口，再开展单细胞基础、条件比较、空间分析，最后用完整案例与分析 skill 组织工作。中文方法叙述保留英文软件、函数与对象名。

## 从研究问题选择入口

先写研究目标、独立重复、比较条件和数据层。基础表达分析可以从 QC、归一化、降维与注释进入；条件比较需要 donor/sample 和原始 counts；空间任务还需要观测单位、坐标、图像与切片层级。数据缺项应写入方案，避免在图表中隐藏它们。

R 以 Seurat 为基础入口，Python 以 Scanpy/AnnData 为基础入口；Bioconductor 支持对象与统计专项。方法选择依据任务和来源，不要求所有算法逐一双语言翻译。

## 三套核心小数据

| 数据 | 适用任务 | R/Python 对照 | 解释限制 |
|:---|:---|:---|:---|
| PBMC3K | post-count QC、表示、候选 marker | 同一底层 counts、genes、barcodes | 单供体；不能承担条件效应推断 |
| Kang | 8 donor × 两条件的配对 pseudobulk | 同一 counts、metadata 和配对设计 | 供体为重复；不能把16样本写成16独立患者 |
| Human Breast Cancer Visium | 输入、空间 QC、坐标与图像 | 同源矩阵与空间文件 | 基础读取不验证分割、解卷积或通讯 |

## 怎样阅读代码状态

`source-backed` 表示有来源；`smoke-planned` 表示已安排输入与检查、尚无相应运行证据。`smoke-tested`/`runner-backed` 只用于有实际记录的特定脚本和案例。通过基础案例不能自动提升轨迹、GRN、空间联合或其他专项的状态。

每章说明输入、原理、选择、操作、预期检查、失败和允许解释。课程转录、译文、原始档案与本地输出均保留在管理层；公开书籍提供自有叙述、引用和精选配套脚本。原12章及其扩写正文已保留，迁移规则见[章节迁移说明](appendices/04-chapter-migration.qmd)。
'''
    outline = support_frontmatter("全书任务与分节大纲", "book-outline") + "# 全书任务与分节大纲\n\n章级与节级组织采用已批准的25章范围。各章正文整合旧版方法稿与英文来源补充；正文及代码保留 draft 与各自验证状态。\n\n"
    current = None
    for ch in chapters:
        if ch["part"] != current:
            current = ch["part"]
            outline += "## " + current + "\n\n"
        outline += f"### [{ch['id']} {ch['title']}](chapters/{ch['slug']}/index.qmd)\n\n"
        outline += "\n".join(f"- {title}。" for title, _ in NOTES[ch["id"]]["sections"]) + "\n\n"
    migration = support_frontmatter("章节迁移与来源说明", "appendix") + "# 章节迁移与来源说明\n\n2026-10-03 版本按研究任务重排为25章。旧12章目录及长正文保留在仓库历史来源层，不进入当前导航和渲染范围。旧目录名曾与扩写后的实际主题不同，例如原05主要是注释/整合，原06主要是程序/GRN/轨迹；迁移以正文主题为准。\n\n| 原章 | 主要正文主题 | 新章承接 |\n|:---|:---|:---|\n"
    for old in sorted(LEGACY_SLUGS):
        destinations = [c for c in chapters if old in c["old_chapters"]]
        title = split_frontmatter((SNAPSHOT / "chapters" / old / "正文.md").read_text(encoding="utf-8"))[1].splitlines()[0].lstrip("# ")
        links = "、".join(f"[{c['id']}](../chapters/{c['slug']}/index.qmd)" for c in destinations)
        migration += f"| `{old}` | {title} | {links} |\n"
    migration += "\n## 来源、改写与验证\n\n课程转录、中文译本和英文抓取副本只作为本地 provenance。正文补充采用自有中文叙述，官方英文来源链接用于方法追溯。旧长正文中的有效论述、引用和代码按主题保留；迁入的历史节号仅用于来源追踪。原稿输出与代码状态不因迁移自动升级。\n\n`正文.md` 是当前章正文编辑面；`index.qmd` 保存相同正文和章级 YAML。同步工具只检查/更新25个 active 章节，旧稿保留原样。文字审查使用实际读取的 academic-chinese-style 与 no-ai-slop，另按书籍规则手动检查；未找到的 remove-ai-flavor/stop-slop 不记作已执行。\n"
    maintenance = support_frontmatter("来源、许可、代码晋级与维护", "appendix") + "# 来源、许可、代码晋级与维护\n\n本附录集中维护来源追踪、证据记录、许可、代码晋级与材料更新。研究者实际检索和使用模板见[第25章](../chapters/25-templates-skill-use/index.qmd)。下列专题保留旧方法稿，其节号和历史环境记录明确属于原稿；原runner不因新核心环境通过而升级。\n\n新核心的六项固定输入测试已于2026-10-03通过，见[验证记录](../assets/code/core/validation_record.json)；轨迹、GRN、解卷积、空间通讯等仍按自己的来源和运行状态管理。课程转录、译文与原档案local-only；精选原创代码/自有叙述及图件公开时继续保留原数据/软件引用与许可。\n\n"
    for slug, numbers in MAINTENANCE_INHERITED:
        chunks = dict(numbered_sections(split_frontmatter((SNAPSHOT / "chapters" / slug / "正文.md").read_text(encoding="utf-8"))[1]))
        for number in numbers:
            chunk = re.sub(r"^## (\d+\.\d+) (.+)", r"## 原稿专题 \1：\2", chunks[number], count=1)
            chunk = historical_prose(public_links(chunk, BOOK / "chapters" / slug))
            maintenance += metadata_blocks(chunk, f"book/chapters/{slug}/正文.md#{number}") + "\n\n"
    maintenance = maintenance.replace('source_files: ["../references/scst_chapters.json"]', 'source_files: ["../../references/scst_chapters.json", "../chapters/12-code-patterns-templates/正文.md", "../chapters/11-case-library/正文.md"]')
    migration = migration.replace('source_files: ["../references/scst_chapters.json"]', 'source_files: ["../../references/scst_chapters.json"]')
    return {BOOK / "index.qmd": index, BOOK / "outline.qmd": outline,
            BOOK / "appendices/04-chapter-migration.qmd": migration,
            BOOK / "appendices/05-source-maintenance.qmd": maintenance}


def maps(chapters, report):
    map_text = "# SCST 25章研究任务映射\n\n批准日期：2026-10-03。机器入口：`references/scst_chapters.json`。核心 R/Python 双入口覆盖基础 post-count、配对 pseudobulk 与空间基础，其余方法依据来源和独立验证状态复用。\n\n| 章 | 研究任务 | active 正文 | 方法卡任务 | 旧稿 |\n|:---|:---|:---|:---|:---|\n"
    for c in chapters:
        map_text += f"| {c['id']} {c['title']} | {c['part']} | `{c['active_body']}` | {', '.join(c['tasks'])} | {', '.join(c['old_chapters'])} |\n"
    migration = "# 12章到25章迁移台账\n\n旧文件保留且不在当前导航。完整执行前快照：`outputs/maintenance/restructure_20261003/repository/book`。迁移以扩写正文而非旧目录名或薄 qmd 为准，重用专题与计数见执行报告。\n\n| 新章 | 旧正文专题 | 保留字数 | 代码块 |\n|:---|:---|---:|---:|\n"
    for c in report:
        entries = c["inherited_sections"]
        sections = "; ".join(e["source"].split("/")[-2] + ":" + e["section"] for e in entries) or "无同主题完整旧稿；新增方法叙述"
        migration += f"| {c['id']} | {sections} | {sum(e['source_chars'] for e in entries)} | {sum(e['code_fences'] for e in entries)} |\n"
    migration += "\n## 一致性与公开边界\n\nactive 25章 body-only `正文.md` 与 qmd body 完全同步；旧12目录作为来源保留，其旧同步差异不作全局修补。发布仅渲染白名单页面，代码 eval:false。管理层 Markdown 链接在公开正文中降为 literal provenance 路径，来源关系保留 YAML/manifest，不公开课程全文或译本。\n\n## 统计校正\n\nKang 为8供体两条件配对：sample=replicate×label，设计采用~replicate+label。来源的~label演示和“16独立患者”式解释不可机械继承。PBMC单供体与单片Visium不能替代多样本条件比较。\n"
    course = """---
title: "SCST 教材、课程与方法任务映射"
created: 2026-10-03
type: method-note
status: active
topics: [single-cell, spatial, textbook, task-routing]
source_files: [references/scst_chapters.json, references/book_migration_map.md]
related: []
wiki_role: method
source_count: 2
last_reviewed: 2026-10-03
claims: []
relations:
  - type: derived_from
    target: ../../references/scst_chapters.json
---

# SCST 教材、课程与方法任务映射

SC00/SP00 提供课程情境；WorkBuddy 2026 材料增加英文 OSCA/OSTA、Python Best Practices 与补充课程；原12章长正文提供可保留的方法稿。当前教材按研究任务组织25章，公开层保留自有方法叙述与官方引用，转录/译文/raw只在本地 provenance。

方法卡统一位于 `materials/markdown/code_library/methods/<task>.md`，task ID 与章级 tasks 一致。卡片连接源文件、候选 code unit、适用条件与 validation_status；章节通过 applies_to 指向它们。核心测试只提升指定 PBMC/Kang/Visium case IDs，不替代专项实测。

""" + map_text
    return {ROOT / "references/book_chapter_map.md": map_text,
            ROOT / "references/book_migration_map.md": migration,
            ROOT / "knowledge/methods/scst_book_course_map.md": course}


def preview_root(value: Path) -> Path:
    """Keep all migration writes in the ignored output tree, including reports."""
    directory = value.resolve()
    allowed = (ROOT / "outputs").resolve()
    if directory == allowed or allowed not in directory.parents:
        raise ValueError("Migration previews require a subdirectory of repository outputs/")
    return directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--replace-active", action="store_true", help="Retired: active prose must not be regenerated")
    parser.add_argument("--preview-dir", type=Path,
                        default=ROOT / "outputs/maintenance/teaching_rewrite_20261003/migration_preview")
    args = parser.parse_args()
    if args.replace_active:
        parser.error("--replace-active is retired: edit 正文.md and use sync_chapter_bodies.py; migration --write only creates a preview")
    destination = preview_root(args.preview_dir)
    chapters = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if len(chapters) != 25: raise ValueError("Expected exactly 25 approved chapters")
    global LEGACY_SLUGS
    LEGACY_SLUGS = {p.name for p in (SNAPSHOT / "chapters").iterdir() if p.is_dir()}
    outputs, report, legacy_hashes = {}, [], {}
    for slug in sorted(LEGACY_SLUGS):
        for filename in ["index.qmd", "正文.md"]:
            old, now = SNAPSHOT / "chapters" / slug / filename, BOOK / "chapters" / slug / filename
            if old.read_bytes() != now.read_bytes(): raise ValueError(f"Legacy changed since snapshot: {now}")
            legacy_hashes[f"{slug}/{filename}"] = hashlib.sha256(now.read_bytes()).hexdigest()
    for ch in chapters:
        if ch["slug"] in LEGACY_SLUGS: raise ValueError("New slug overlaps legacy")
        ch.update(active_qmd=f"book/chapters/{ch['slug']}/index.qmd", active_body=f"book/chapters/{ch['slug']}/正文.md",
                  method_ids=ch["tasks"], course_anchor="SC00/SP00 + WorkBuddy_SC00_2026")
        ch["provenance_policy"] = "raw snapshot and derived full texts are local-only optional metadata; public prose is authored"
        ch["core_case_ids"] = [case for family in families(ch) for _, case, _ in CORE[family]]
        derived = ["materials/markdown/workbuddy_sc00_2026/documents/" + p for p in SOURCES[ch["id"]]]
        raws = ["materials/raw/workbuddy_sc00_2026/" + p for p in SOURCES[ch["id"]]]
        for p in raws:
            if not (ROOT / p).exists(): raise FileNotFoundError(p)
        ch["source_files"] = list(dict.fromkeys(["book/chapters/" + s + "/正文.md" for s in ch["old_chapters"]] + derived + raws))
        text, inherited = body(ch)
        qmd, prose = ROOT / ch["active_qmd"], ROOT / ch["active_body"]
        outputs[prose], outputs[qmd] = text, frontmatter(ch) + text
        report.append({"id": ch["id"], "slug": ch["slug"], "body_chars": len(text),
                       "body_lines": len(text.splitlines()), "inherited_sections": inherited})
    outputs.update(supporting(chapters))
    outputs.update(maps(chapters, report))
    outputs[BOOK / "_quarto.yml"] = config(chapters)
    outputs[MANIFEST] = json.dumps(chapters, ensure_ascii=False, indent=2) + "\n"
    if args.write:
        for path, text in outputs.items():
            preview = destination / path.relative_to(ROOT)
            preview.parent.mkdir(parents=True, exist_ok=True)
            preview.write_text(text, encoding="utf-8")
        for folder in [BOOK / "cases", BOOK / "appendices"]:
            for path in folder.glob("*.qmd"):
                fm, prose = split_frontmatter(path.read_text(encoding="utf-8"))
                preview = destination / path.relative_to(ROOT)
                preview.parent.mkdir(parents=True, exist_ok=True)
                preview.write_text(fm + public_links(prose, path.parent), encoding="utf-8")
        (destination / "chapter_migration_report.json").write_text(json.dumps({"date": DATE, "active_count": 25,
            "legacy_sha256": legacy_hashes, "chapters": report}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"write": args.write, "write_scope": "isolated-migration-preview",
                      "preview_dir": str(destination), "active_count": len(chapters), "body_chars": sum(c["body_chars"] for c in report),
                      "inherited_sections": sum(len(c["inherited_sections"]) for c in report), "legacy_preserved": len(legacy_hashes)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
