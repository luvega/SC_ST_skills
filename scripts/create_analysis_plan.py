"""Write a source-linked SCST analysis plan; never execute an analysis."""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from datetime import datetime
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.query_code_library import search_library
from scripts.scst_routing import TLS_IMAGE_TASKS, resolve_request

ALIASES = {
    "donor": ("donor", "donor_id", "patient", "patient_id", "replicate", "subject", "individual"),
    "condition": ("condition", "group", "treatment", "label", "status"),
    "sample": ("sample", "sample_id", "orig.ident", "library_id"),
    "cell_type": ("cell_type", "celltype", "annotation", "cell_type_annotation"),
    "batch": ("batch", "batch_id", "sequencing_batch", "processing_batch"),
}
DESIGN_FIELDS = {
    "donor": "供体/独立生物样本标识",
    "condition": "条件与 contrast 定义",
    "sample": "样本 ID",
    "cell_type": "目标细胞类型字段",
}
METADATA_ROW_LIMIT = 50000

def inspect_metadata(path: Path, overrides: dict[str, str | None] | None = None) -> dict:
    """Inspect bounded metadata, not an expression matrix or an R object."""
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t" if path.suffix.lower() in {".tsv", ".txt"} else ",")
        columns = reader.fieldnames or []
        lookup = {column.strip().casefold(): column for column in columns}
        if len(lookup) != len(columns):
            raise ValueError(f"Metadata has duplicate column names: {path}")
        resolved = {}
        for key, aliases in ALIASES.items():
            explicit = (overrides or {}).get(key)
            if explicit and explicit not in columns:
                raise ValueError(f"Metadata column does not exist: {explicit}")
            resolved[key] = explicit or next((lookup[name] for name in aliases if name in lookup), None)
        observed = {key: set() for key in resolved}
        donor_conditions = defaultdict(set)
        observations = []
        truncated = False
        for row in reader:
            if len(observations) >= METADATA_ROW_LIMIT:
                truncated = True
                break
            observation = {key: (row.get(column) or "").strip() if column else ""
                           for key, column in resolved.items()}
            observations.append(observation)
            for key, value in observation.items():
                if value:
                    observed[key].add(value)
            if observation["donor"] and observation["condition"]:
                donor_conditions[observation["donor"]].add(observation["condition"])
    return {
        "path": str(path.resolve()), "columns": columns, "resolved_columns": resolved,
        "observed_unique": {key: len(values) for key, values in observed.items()},
        "conditions": sorted(observed["condition"]), "inspected_rows": len(observations), "truncated": truncated,
        "repeated_donor_conditions": any(len(conditions) > 1 for conditions in donor_conditions.values()),
        "observations": observations,
    }

def discover_context(project: Path, inputs: list[str], metadata: str | None, overrides: dict | None = None) -> dict:
    project = project.resolve()
    descriptions = []
    for value in inputs:
        path = Path(value)
        if not path.is_absolute():
            path = project / path
        kind = "directory" if path.is_dir() else "file" if path.is_file() else "missing"
        descriptions.append({"path": str(path.resolve()), "exists": kind != "missing",
                             "kind": kind, "extension": path.suffix.lower(), "contents_inspected": False})
    candidates = []
    if metadata:
        selected = Path(metadata)
        if not selected.is_absolute():
            selected = project / selected
        candidates = [selected]
    else:
        for directory in (project, project / "data", project / "metadata"):
            if directory.is_dir():
                candidates.extend(path for path in directory.iterdir() if path.is_file() and path.suffix.lower() in {".csv", ".tsv"} and any(word in path.stem.lower() for word in ("metadata", "sample", "design")))
    tables, skipped = [], []
    for path in sorted(set(candidates))[:4]:
        try:
            tables.append(inspect_metadata(path, overrides))
        except (OSError, ValueError, csv.Error) as error:
            if metadata:
                raise ValueError(f"{path}: {error}") from error
            skipped.append({"path": str(path), "reason": str(error)})
    return {"project": str(project), "inputs": descriptions,
            "metadata_tables": tables, "metadata_skipped": skipped}


def assess_design(context: dict, target: str | None, contrast: tuple[str, str] | None) -> dict:
    design = {"status": "unknown", "coverage": None, "issues": []}
    issues = design["issues"]
    tables = context["metadata_tables"]
    eligible = [table for table in tables if all(table["resolved_columns"].get(key) for key in DESIGN_FIELDS)]
    if len(eligible) == 1:
        table = eligible[0]
    elif not eligible and len(tables) == 1:
        table = tables[0]
    else:
        table = None
    if table is None:
        issues.append("指定一张按样本或细胞记录的 metadata（--metadata）。自动发现的表格不会合并。")
    mapping = table["resolved_columns"] if table is not None else {}
    for key, label in DESIGN_FIELDS.items():
        if not mapping.get(key):
            issues.append(f"缺少{label}，确认单表内字段及其含义。")
    if not target:
        issues.append("指定本次目标细胞类型（--target-cell-type）。")
    if contrast is None:
        issues.append("指定条件对比的参考组与比较组（--contrast REF TEST）。")
    if table is None or not eligible:
        if table is not None and table["repeated_donor_conditions"]:
            issues.append("审核配对关系，包括同一供体、样本 ID 与条件的对应。")
        return design
    if target is None or contrast is None:
        if not table["observations"]:
            design["status"] = "blocked"
            issues.append("样本表没有数据行。")
        elif len(table["conditions"]) < 2 and not table["truncated"]:
            design["status"] = "blocked"
            issues.append("样本表的有效条件少于两个，无法比较。")
        return design

    sample_assignments = defaultdict(set)
    sample_batches = defaultdict(set)
    donors_by_condition = {value: set() for value in contrast}
    samples_by_condition = {value: set() for value in contrast}
    batches_by_condition = {value: set() for value in contrast}
    missing_fields = False
    for row in table["observations"]:
        donor, condition, sample, cell_type, batch = (row[key] for key in (*DESIGN_FIELDS, "batch"))
        if sample and donor and condition:
            sample_assignments[sample].add((donor, condition))
            if batch:
                sample_batches[sample].add(batch)
        possible_target = cell_type in ("", target) and (not condition or condition in contrast)
        if possible_target and not all((donor, condition, sample, cell_type)):
            missing_fields = True
        if cell_type == target and condition in contrast and donor and sample:
            donors_by_condition[condition].add(donor)
            samples_by_condition[condition].add(sample)
            batches_by_condition[condition].add(batch)

    reference, test = contrast
    complete_pairs = len(donors_by_condition[reference] & donors_by_condition[test])
    donor_counts = {key: len(values) for key, values in donors_by_condition.items()}
    design["coverage"] = {
        "target_cell_type": target, "reference": reference, "test": test,
        "donors_by_condition": donor_counts,
        "samples_by_condition": {key: len(values) for key, values in samples_by_condition.items()},
        "complete_pairs": complete_pairs,
        "truncated": table["truncated"],
        "metadata_path": table["path"],
    }
    if (any(len(values) > 1 for values in sample_assignments.values())
            or any(len(values) > 1 for values in sample_batches.values())):
        design["status"] = "blocked"
        issues.append("样本 ID 对应多个供体、条件或批次，先核对样本表。")
    elif missing_fields:
        issues.append("对比范围内有缺失的供体、条件、样本 ID 或细胞类型值，覆盖统计待复核。")
    elif table["truncated"]:
        issues.append("表格截断，完整配对和缺组状态待复核。")
    elif not table["observations"]:
        design["status"] = "blocked"
        issues.append("样本表没有数据行。")
    elif not all(donor_counts.values()):
        design["status"] = "blocked"
        issues.append("目标细胞类型在对比条件中缺失，先核对缺组原因。")
    elif mapping["batch"] and any("" in values for values in batches_by_condition.values()):
        issues.append("对比范围内有空缺批次值，混杂状态待核实。")
    elif mapping["batch"] and batches_by_condition[reference].isdisjoint(batches_by_condition[test]):
        design["status"] = "blocked"
        issues.append("条件与批次完全混杂，不能估计控制批次后的条件效应。")
    elif complete_pairs == 0:
        if min(donor_counts.values()) < 2:
            design["status"] = "blocked"
            issues.append("至少一组只有一位供体，缺少该组的独立生物重复。")
        else:
            design["status"] = "unpaired"
    elif all(count == complete_pairs for count in donor_counts.values()):
        if complete_pairs < 2:
            design["status"] = "blocked"
            issues.append("只有一对供体，缺少独立配对重复。")
        else:
            design["status"] = "paired"
    else:
        design["status"] = "partial-pairing"
        if complete_pairs < 2:
            issues.append("仅观察到一对完整配对，完整配对子集缺少独立配对重复。")
    return design


def unresolved_items(goal: str, task: str | None, context: dict, *, request=None, design=None,
                     studies=()) -> list[str]:
    request = request or resolve_request(goal, task)
    items = [study["input_check"] for study in studies if study.get("input_check")]
    if not items and request.task not in TLS_IMAGE_TASKS:
        items.append("确认物种、组织、参考基因组与研究终点；确认原始 counts 所在 assay/layer，保留原始计数。")
    for item in context["inputs"]:
        if not item["exists"]:
            items.append(f"输入路径尚不存在：{item['path']}")
    if not context["inputs"] and not studies and request.task not in TLS_IMAGE_TASKS:
        items.append("尚未指定表达对象/矩阵；补充实际输入路径和对象类型。")
    if request.comparison:
        design = design or assess_design(context, None, None)
        items.extend(design["issues"])
        items.append("核实供体、样本层级、配对与批次的实验含义，并检查设计矩阵的秩及 contrast 可识别性。")
    if request.task == "tls-he-whole":
        items.append("核对 H&E 全切片、切片 ID、每像素微米数、模型权重与组织掩膜覆盖。"
                     "确认参考轮廓和独立病理分期标签的可用范围。")
    elif request.task == "tls-he":
        items.append("核对切片与 TLS 标识、每像素微米数、候选边界和独立病理复核。两种裁图共用一个结构 ID。")
    elif request.spatial:
        items.append("确认 spot/bin/cell 的观测单位、坐标方向/单位、图像比例、分割状态与切片/供体标识。")
    if request.velocity:
        items.append("核对 spliced 和 unspliced 计数层是否存在，并确认基因与细胞 ID 对齐，再规划 RNA velocity。")
    if any(table["truncated"] for table in context["metadata_tables"]):
        items.append("metadata 仅检查了前 50,000 行，观察到的数量不代表完整数据规模。")
    return items

def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")

def absolute_code_path(candidate: dict) -> str:
    value = candidate.get("local_code_path") or candidate.get("source_path", "")
    path = Path(value)
    return str(path if path.is_absolute() else (ROOT / path).resolve())

DESIGN_ROUTE = {
    "unknown": "先补齐实验设计，再选择条件比较路线。",
    "blocked": "当前设计资料不足以开展该条件比较，先处理未决项。",
    "paired": "核实同一供体的配对关系及每对的可用样本，再评估供体阻断路线。",
    "unpaired": "按独立供体核实分组和各组重复，评估非配对条件模型与批次调整。",
    "partial-pairing": "存在不完整配对。先核实缺组原因、可用的独立配对数和保留规则，再评估可用设计。",
}


def render_plan(goal: str, context: dict, candidates: list[dict], task: str | None, language: str | None,
                platform: str | None, *, request=None, design=None, retrieval=None) -> str:
    request = request or resolve_request(goal, task, platform)
    if request.comparison and design is None:
        design = assess_design(context, None, None)
    retrieval = retrieval or {}
    studies = retrieval.get("study_methods", [])
    missing = unresolved_items(goal, task, context, request=request, design=design, studies=studies)
    platform_label = request.platform or "待确认"
    if len(request.platforms) > 1:
        platform_label = "待确认（提到 " + "、".join(request.platforms) + "）"
    lines = [f"# 分析方案：{goal}", "", f"日期：{datetime.now():%Y-%m-%d}。状态：draft；方案尚未执行。",
             "", "## 研究目标与输入", "", goal, "",
             f"项目：{context['project']}。偏好语言：{language or '按任务选择'}。"
             f"任务：{request.task or '待确认'}。平台：{platform_label}。", ""]
    if retrieval.get("index_scope") == "public-metadata":
        lines += ["使用公开元数据索引和随仓库提供的精选脚本。完整来源上下文及本地运行记录保留在维护仓库。", ""]
    for item in context["inputs"]:
        kind = {"directory": "目录存在，内部结构待核对", "file": "文件存在", "missing": "路径尚不存在"}
        lines.append(f"- 输入：<{item['path']}>。{kind[item['kind']]}。仅检查路径，未读取文件内容。")
    for table in context["metadata_tables"]:
        lines.append(f"- metadata：`{table['path']}`；检查 {table['inspected_rows']} 行；候选字段：{json.dumps(table['resolved_columns'], ensure_ascii=False)}。")
    for table in context.get("metadata_skipped", []):
        lines.append(f"- 跳过自动发现的表格 {table['path']}。{table['reason']}。")
    lines += ["", "## 主路线与条件性备选", ""]
    if request.comparison:
        coverage = design["coverage"]
        if coverage is not None:
            reference, test = coverage["reference"], coverage["test"]
            lines.extend([
                f"- 观测范围：{coverage['target_cell_type']}。对比为 {test} 相对 {reference}。",
                f"- 样本表：<{coverage['metadata_path']}>。",
                f"- 观测到的供体数：{json.dumps(coverage['donors_by_condition'], ensure_ascii=False)}。"
                f"样本 ID 数：{json.dumps(coverage['samples_by_condition'], ensure_ascii=False)}。",
                f"- 完整配对供体数：{coverage['complete_pairs']}。覆盖统计需要和实际实验设计、"
                "QC 后数据核对。",
            ])
        lines += [
            f"1. {DESIGN_ROUTE[design['status']]}",
            "2. 检查原始 counts 所在层。按确认的样本 × 目标细胞类型聚合，并核对每个样本的细胞数和覆盖。",
            "3. 对齐聚合后计数与设计表。核验设计矩阵的秩和 contrast 可识别性，再定模型公式。",
            "4. 记录纳入样本、效应方向、标准误和多重检验范围。保留缺组和拟合失败记录。",
        ]
    elif request.task in TLS_IMAGE_TASKS:
        if request.task == "tls-he-whole":
            lines += [
                "1. 用 `tls_he_scan.py` 从图像生成组织掩膜。核对像素尺度和 HookNet-TLS 重叠滑窗的覆盖范围。",
                "2. 用 `tls_he_whole.py merge` 对重叠像素的类别概率取均值。在全局网格提取轮廓，完成跨块去重后映回原图裁剪。",
                "3. 用 `tls_he_classify.py` 对每个候选分期。只有第一步为 Mature 时才采用第二步，保留 review。",
                "4. 固定预测后才用 `tls_he_whole.py report` 读取参考 XML。分别复核未匹配的预测和参考结构。",
            ]
        else:
            lines.append("H&E 单窗口先定位、复核候选并映回原图。已有单结构图块可直接分期。只在第一步为 Mature 时采用第二步。")
        if language and language.casefold() == "r":
            lines.append("目前有 Python 图像实例。R 实例仅汇总已有分期表，图像推断的 R 实现仍缺。")
    elif studies:
        lines.append("先按下方论文方法卡核对项目输入，再选择与研究问题对应的步骤。")
    else:
        if request.spatial:
            lines.append("1. 按平台核对观测单位、坐标、图像与分割输入。")
        elif request.velocity:
            lines.append("1. 核对 spliced/unspliced 计数层、细胞及基因身份，再定模型与方向证据。")
        elif request.task == "annotation":
            lines.append("1. 检查表达对象和参考标签，结合 marker 及置信度审核细胞注释。")
        else:
            lines.append("1. 检查原始计数、对象字段、观测单位和样本设计，补齐下列未决项。")
        lines += [
            "2. 依据研究终点选择对应的 post-count 或 downstream 路线，保留 counts 与样本身份。",
            "3. 核对候选代码的来源版本、输入对象、依赖与适配点。",
            "4. 在前提满足时以小数据检查数据流，记录参数、输出与失败。",
        ]
    lines.append("")
    if candidates:
        lines.append("以下代码用于参考。先核对项目数据和设计是否满足脚本条件，再选择实现。")
    elif retrieval.get("study_methods"):
        lines.append("本次命中论文方法卡。可用的作者代码、SCST 示例及各自的核对范围见下节。")
    else:
        lines.append("当前索引未找到满足条件的可用代码。核对任务、输入与平台，新增代码应标为生成候选。")
    if hints := retrieval.get("source_hints"):
        lines += ["", "## 可查阅的来源", "", "以下链接用于核对方法与文件格式。"]
        for hint in hints:
            title = cell(hint["title"]).replace("[", "\\[").replace("]", "\\]")
            lines.append(f"- [{title}](<{hint['url']}>)")
    if studies:
        lines += ["", "## 研究方法与移用步骤", ""]
        for study in studies:
            lines += [f"### {study['title']}", "",
                      f"[方法卡](<{study['path']}>) · [原论文](<{study['source_url']}>)",
                      f"论文整体流程的核对状态 `{study['validation_status']}`。"]
            if code_url := study.get("code_url"):
                lines.append(f"[作者固定版本代码 {study.get('code_version', '')}](<{code_url}>)"
                             f"（{study.get('code_license', '许可见来源')}）")
            for module in study.get("author_modules", []):
                lines.append(f"- [{module['title']}](<{module['url']}>)，`{module['validation_status']}`。")
            for code in study["adaptations"]:
                lines.append(f"- [{code['title']}](<{code['path']}>)，`{code['validation_status']}`。")
                if record_path := code.get("validation_record_path"):
                    lines.append(f"  [固定输入实测记录](<{record_path}>)")
            lines += ["", *(f"{number}. {step}" for number, step in enumerate(study["planning_steps"], 1)), ""]
    if excluded := retrieval.get("excluded_candidates"):
        lines += ["", "## 需回查的条目", ""]
        for item in excluded:
            lines.append(f"- `{item['unit_id']}`。{item['code_check_reason']}")
    if candidates:
        lines += ["", "## 带来源代码候选", "", "| ID | 语言/框架 | 形态 | 来源与版本 | 章节 | 验证状态 |", "|:---|:---|:---|:---|:---|:---|"]
    for item in candidates:
        lines.append("| " + " | ".join(cell(value) for value in (item.get("unit_id"), f"{item.get('language', '')}/{item.get('framework', '')}", item.get("candidate_form", "待核对"), f"{item.get('source_path', '')} {item.get('source_version', '')}", item.get("chapter_ids", []), item.get("validation_status", item.get("status", "source-extracted-not-validated")))) + " |")
    for item in candidates:
        code_path = absolute_code_path(item)
        lines += ["", f"### `{item.get('unit_id', 'unknown')}`", "", f"[查看候选代码](<{code_path}>)", ""]
        if request.task == "tls-he-whole":
            guide = Path(code_path).with_name("tls-he-whole.md")
            if guide.is_file():
                lines += [f"[整片复跑说明](<{guide.as_posix()}>)", ""]
            lines += [*item["input_object"], "", "请分开配置两个环境。", ""]
            lines.extend(f"- {dep}。" for dep in item["dependencies"])
            lines += ["", *item["adaptation_points"], ""]
        else:
            lines += [f"任务：{cell(item.get('tasks', []))}；输入：{cell(item.get('input_object', item.get('input_objects', '需核对')))}；依赖：{cell(item.get('dependencies', []))}。", "", f"适配点：{cell(item.get('adaptation_points', '检查路径、对象字段、样本设计、参数与软件版本；不要直接套用 QC 阈值或比较模型。'))}"]
        if item.get("code_check_reason"):
            lines.append(item["code_check_reason"])
        if item.get("evidence_status"):
            lines += ["", f"历史实测状态为 `{item['historical_validation_status']}`。当前证据为 `{item['evidence_status']}`。{item['evidence_reason']}"]
        if item.get("validation_scope"):
            lines.append(f"固定输入验证覆盖{item['validation_scope'].rstrip('。')}。")
        for constraint in item.get("constraints", []):
            lines.append(f"- 固定案例条件。{constraint}")
        for limitation in item.get("validation_limitations", []):
            lines.append(f"- {limitation}")
        for method, status in item.get("validation_method_reviews", {}).items():
            lines.append(f"- {method}。{status}")
        if evidence := item.get("historical_validation_record"):
            if (ROOT / evidence).is_file():
                lines += ["", f"[查看历史实测记录](<{(ROOT / evidence).as_posix()}>)"]
        if item.get("requires_source_version_review"):
            lines += ["", "此代码关联多个来源版本；尚未选择适用版本，需核对原文、对象结构与软件 API 后确定。"]
        if item.get("competing_source_versions"):
            lines += ["", f"同任务其他来源版本：{cell(item['competing_source_versions'])}。这些候选可能实现不同流程，不按版本号自动替换。"]
        origins = item.get("source_origins", [])
        if origins:
            lines += ["", "来源关联记录：", ""]
            for origin in origins:
                title = cell(origin.get("source_title") or origin.get("source_path") or origin.get("path") or "待核对")
                label = f"`{title}`"
                url = origin.get("source_url") or ""
                if url.startswith("https://") and not any(char.isspace() or char in "<>" for char in url):
                    label = f"[{title.replace('[', '&#91;').replace(']', '&#93;')}](<{url}>)"
                lines.append(f"- {label}。版本：{cell(origin.get('source_version', origin.get('version', '待核对')))}。来源身份：{cell(origin.get('source_identity', origin.get('source_role', origin.get('role', '见来源登记'))))}。")
    expected = "保存对象审计、参数与环境记录、关键表格和图。统计任务另记录样本层级、设计矩阵、contrast 和多重检验；空间任务记录坐标、图像比例及观测单位。预期输出不代表已经得到结果。"
    boundary = "源代码和检索命中不构成本地验证。注释、整合、评分、轨迹、解卷积与通讯结果需要各自的输入和检查；观察性结构与模型输出只能支持其对应层级的解释。"
    if request.task == "tls-he-whole":
        expected = ("保存模型与输入校验值、组织掩膜、滑窗覆盖、跨块去重记录及全局轮廓。"
                    "按 TLS_ID 关联逐结构表 structures.csv 与分类记录中的分数和 step2_used。"
                    "用 slide.csv 核对组织面积、候选密度与成熟比例的分母，用 audit.json 核对未匹配结构。")
        boundary = ("整片和单窗口示例共用已查看过的 TCGA-56-8628 切片。整片实测只覆盖该固定输入。"
                    "未匹配结构需逐项复核。参考轮廓不提供成熟分期真值，评估分期准确率还需独立病理标签和新病例。")
    elif request.task == "tls-he":
        expected = ("保存扫描范围、模型与输入校验值、原图坐标、轮廓叠图和逐结构分期表。"
                    "比较两次裁图时保留同一 TLS_ID。核对 step2_used、待复核比例及阴性切片清单。")
        boundary = ("单窗口 IoU 只描述该处的轮廓重合。盲检需要未按标注筛选的区域。"
                    "模型分期准确率需要独立病理标签，患者结局需要另有随访和评估队列。")
    lines += ["", "## 预计输出与检查", "", expected, "", "## 未决项", ""]
    lines.extend(f"- {item}" for item in missing)
    lines += ["", "## 解释边界", "", boundary, ""]
    return "\n".join(lines)

def write_plan(project: Path, goal: str, content: str, output: str | None = None) -> Path:
    project = project.resolve()
    slug = re.sub(r"[^\w-]+", "-", goal, flags=re.UNICODE).strip("-")[:60] or "analysis"
    target = Path(output) if output else Path("docs/analysis_plans") / f"{datetime.now():%Y%m%d}-{slug}.md"
    if not target.is_absolute():
        target = project / target
    target = target.resolve()
    if not target.is_relative_to(project):
        raise ValueError("Plan output must stay inside the current research project")
    candidate, number = target, 2
    while candidate.exists():
        candidate = target.with_name(f"{target.stem}-v{number}{target.suffix}")
        number += 1
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text(content, encoding="utf-8")
    return candidate

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--goal", required=True)
    parser.add_argument("--task")
    parser.add_argument("--language")
    parser.add_argument("--platform")
    parser.add_argument("--input", action="append", default=[])
    parser.add_argument("--metadata")
    for key in ALIASES:
        parser.add_argument(f"--{key.replace('_', '-')}-col")
    parser.add_argument("--target-cell-type", help="Target cell-type label from the selected metadata table")
    parser.add_argument("--contrast", nargs=2, metavar=("REF", "TEST"), help="Reference and test condition labels")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--verify-files", action="store_true", help="Check recorded input/output hashes without running analysis")
    parser.add_argument("--output")
    args = parser.parse_args()
    project = args.project.resolve()
    if not project.is_dir() or not args.goal.strip():
        parser.error("An existing project and a non-empty goal are required")
    overrides = {key: getattr(args, f"{key}_col") for key in ALIASES}
    cell_type = (args.target_cell_type or "").strip() or None
    contrast = tuple(label.strip() for label in args.contrast) if args.contrast else None
    if contrast is not None and (not all(contrast) or contrast[0] == contrast[1]):
        parser.error("--contrast requires two distinct, non-empty condition labels")
    task = args.task
    request = resolve_request(args.goal, task, args.platform)
    if request.task is None and cell_type and contrast:
        task = "pseudobulk"
        request = resolve_request(args.goal, task, args.platform)
    if (cell_type or contrast) and not request.comparison:
        parser.error("Use --task pseudobulk or differential for a target cell type and condition contrast")
    try:
        context = discover_context(project, args.input, args.metadata, overrides)
        design = (assess_design(context, cell_type, contrast) if request.comparison
                  else {"status": "not-applicable", "coverage": None})
        retrieval = search_library(args.goal, task, args.language, args.platform, args.limit,
                                   verify_files=args.verify_files)
        candidates = retrieval["candidates"]
        content = render_plan(args.goal, context, candidates, task, args.language, args.platform,
                              request=request, design=design, retrieval=retrieval)
        target = write_plan(project, args.goal, content, args.output)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps({"plan": str(target), "candidates": len(candidates), "analysis_executed": False,
                      "design_status": design["status"], "design_coverage": design["coverage"],
                      "index_scope": retrieval["index_scope"], "source_hints": retrieval["source_hints"],
                      "study_methods": retrieval["study_methods"]},
                     ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
