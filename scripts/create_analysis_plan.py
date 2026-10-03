"""Write a source-linked SCST analysis plan; never execute an analysis."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
ALIASES = {
    "donor": ("donor", "donor_id", "patient", "patient_id", "replicate", "subject", "individual"),
    "condition": ("condition", "group", "treatment", "label", "status"),
    "sample": ("sample", "sample_id", "orig.ident", "library_id"),
    "cell_type": ("cell_type", "celltype", "annotation", "cell_type_annotation"),
}
TASKS = {
    "differential": ("pseudobulk", "差异", "differential", "deseq", "处理组", "对照组"),
    "qc": ("qc", "质控", "双细胞", "doublet", "ambient"),
    "annotation": ("注释", "annotation", "marker"),
    "integration": ("整合", "integration", "批次", "batch"),
    "trajectory": ("轨迹", "velocity", "pseudotime", "谱系"),
    "grn": ("grn", "regulon", "调控", "scenic"),
    "communication": ("通讯", "通信", "communication", "cellchat", "ligand"),
    "niche": ("niche", "邻域", "neighborhood"),
    "deconvolution": ("解卷积", "反卷积", "deconvolution", "cell2location", "rctd"),
    "spatial-domain": ("domain", "空间域", "空间变异"),
}

def inspect_metadata(path: Path, overrides: dict[str, str | None] | None = None) -> dict:
    """Inspect bounded metadata, not an expression matrix or an R object."""
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t" if path.suffix.lower() in {".tsv", ".txt"} else ",")
        columns = reader.fieldnames or []
        lookup = {column.lower(): column for column in columns}
        resolved = {}
        for key, aliases in ALIASES.items():
            explicit = (overrides or {}).get(key)
            if explicit and explicit not in columns:
                raise ValueError(f"Metadata column does not exist: {explicit}")
            resolved[key] = explicit or next((lookup[name] for name in aliases if name in lookup), None)
        observed = {key: set() for key in resolved}
        paired = {}
        count, truncated = 0, False
        for row in reader:
            if count >= 50000:
                truncated = True
                break
            count += 1
            for key, column in resolved.items():
                value = (row.get(column, "") or "").strip() if column else ""
                if value:
                    observed[key].add(value)
            donor, condition = resolved["donor"], resolved["condition"]
            if donor and condition and row.get(donor) and row.get(condition):
                paired.setdefault(row[donor], set()).add(row[condition])
    return {
        "path": str(path.resolve()), "columns": columns, "resolved_columns": resolved,
        "observed_unique": {key: len(values) for key, values in observed.items()},
        "conditions": sorted(observed["condition"]), "inspected_rows": count, "truncated": truncated,
        "repeated_donor_conditions": bool(paired) and any(len(values) > 1 for values in paired.values()),
    }

def discover_context(project: Path, inputs: list[str], metadata: str | None, overrides: dict | None = None) -> dict:
    project = project.resolve()
    descriptions = []
    for value in inputs:
        path = Path(value)
        if not path.is_absolute():
            path = project / path
        descriptions.append({"path": str(path.resolve()), "exists": path.is_file(), "extension": path.suffix.lower(), "contents_inspected": False})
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
    tables = [inspect_metadata(path, overrides) for path in sorted(set(candidates))[:4]]
    return {"project": str(project), "inputs": descriptions, "metadata_tables": tables}

def unresolved_items(goal: str, task: str | None, context: dict) -> list[str]:
    items = ["确认物种、组织、参考基因组与研究终点；确认原始 counts 所在 assay/layer，保留原始计数。"]
    for item in context["inputs"]:
        if not item["exists"]:
            items.append(f"输入文件尚不存在：{item['path']}")
    if not context["inputs"]:
        items.append("尚未指定表达对象/矩阵；补充实际输入路径和对象类型。")
    tables = context["metadata_tables"]
    stats = task == "differential" or any(term in goal.lower() for term in TASKS["differential"])
    if stats:
        if not any(table["resolved_columns"]["donor"] for table in tables):
            items.append("缺少供体/独立生物样本标识，不能把细胞作为条件比较的独立重复。")
        if not any(table["resolved_columns"]["condition"] for table in tables):
            items.append("缺少条件与 contrast 定义，暂不确定差异分析模型。")
        if not any(table["resolved_columns"]["cell_type"] for table in tables):
            items.append("缺少目标细胞类型字段，需确定 pseudobulk 分组。")
        items.append("审核配对、批次、混杂和设计矩阵可识别性；列名自动匹配仅为候选，须检查其实际含义。")
    if "空间" in goal or any(term in goal.lower() for term in ("spatial", "visium", "xenium", "cosmx", "codex", "niche")):
        items.append("确认 spot/bin/cell 的观测单位、坐标方向/单位、图像比例、分割状态与切片/供体标识。")
    if any(table["truncated"] for table in tables):
        items.append("metadata 仅检查了前 50,000 行，观察到的数量不代表完整数据规模。")
    return items

def query_candidates(goal: str, task: str | None, language: str | None, platform: str | None, limit: int) -> list[dict]:
    script = ROOT / "scripts/query_code_library.py"
    spec = importlib.util.spec_from_file_location("scst_query", script)
    if not spec or not spec.loader:
        raise RuntimeError("Central SCST query interface is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.query_library(goal, task=task, language=language, platform=platform, limit=limit, root=ROOT)

def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")

def absolute_code_path(candidate: dict) -> str:
    value = candidate.get("local_code_path") or candidate.get("source_path", "")
    path = Path(value)
    return str(path if path.is_absolute() else (ROOT / path).resolve())

def render_plan(goal: str, context: dict, candidates: list[dict], task: str | None, language: str | None, platform: str | None) -> str:
    missing = unresolved_items(goal, task, context)
    lines = [f"# 分析方案：{goal}", "", f"日期：{datetime.now():%Y-%m-%d}。状态：draft；方案尚未执行。", "", "## 研究目标与输入", "", goal, "", f"项目：`{context['project']}`。偏好语言：{language or '按任务选择'}。平台：{platform or '待确认'}。", ""]
    if (not (ROOT / "materials/markdown/code_library/code_units.jsonl").is_file()
            and (ROOT / "materials/markdown/code_library/public_code_units.jsonl").is_file()):
        lines += ["此项目使用公开元数据索引，只能获取随仓库提供的精选脚本。完整来源上下文与本地运行记录未随仓库分发；未命中不表示该研究任务没有可用方法。", ""]
    for item in context["inputs"]:
        lines.append(f"- 输入：`{item['path']}`；存在：{item['exists']}；仅检查路径，未读取表达矩阵。")
    for table in context["metadata_tables"]:
        lines.append(f"- metadata：`{table['path']}`；检查 {table['inspected_rows']} 行；候选字段：{json.dumps(table['resolved_columns'], ensure_ascii=False)}。")
        if table["repeated_donor_conditions"]:
            lines.append("- metadata 中观察到供体跨条件重复；审核配对关系后考虑供体阻断模型，不能直接按独立样本处理。")
    lines += ["", "## 主路线与条件性备选", "", "1. 检查原始计数、对象字段、观测单位和样本设计；补齐下列未决项。", "2. 依据研究终点选择对应的 post-count 或 downstream 路径，保留 counts 与样本身份。", "3. 核对候选代码的来源版本、输入对象、依赖与适配点，先以小数据检查数据流。", "4. 在样本设计允许时实施比较，记录参数、设计公式、contrast、随机种子与输出。", "5. 用独立样本与技术检查判断结果，记录失败、备选条件和后续验证。", ""]
    if candidates:
        primary = candidates[0]
        lines.append(f"主候选为 `{primary.get('unit_id', 'unknown')}`（{primary.get('language', '')}/{primary.get('framework', '')}）。选择依据：{primary.get('match_reason', primary.get('match_reasons', '任务与对象匹配，仍需人工核对完整上下文'))}。")
        lines.append("其余候选仅在对象、平台、依赖或研究假设与主候选不相符时作为备选；检索排序不代表方法优劣。")
    else:
        lines.append("本地库未找到满足条件的适用代码。先核对任务用词、输入与平台，再查原始来源及对应软件官方文档；新增代码须独立标为生成候选。")
    lines += ["", "## 带来源代码候选", "", "| ID | 语言/框架 | 来源与版本 | 章节 | 验证状态 |", "|:---|:---|:---|:---|:---|"]
    for item in candidates:
        lines.append("| " + " | ".join(cell(value) for value in (item.get("unit_id"), f"{item.get('language', '')}/{item.get('framework', '')}", f"{item.get('source_path', '')} {item.get('source_version', '')}", item.get("chapter_ids", []), item.get("validation_status", item.get("status", "source-extracted-not-validated")))) + " |")
    for item in candidates:
        code_path = absolute_code_path(item)
        lines += ["", f"### `{item.get('unit_id', 'unknown')}`", "", f"[查看候选代码](<{code_path}>)", "", f"任务：{cell(item.get('tasks', []))}；输入：{cell(item.get('input_object', item.get('input_objects', '需核对')))}；依赖：{cell(item.get('dependencies', []))}。", "", f"适配点：{cell(item.get('adaptation_points', '检查路径、对象字段、样本设计、参数与软件版本；不要直接套用 QC 阈值或比较模型。'))}"]
        if item.get("requires_source_version_review"):
            lines += ["", "此代码关联多个来源版本；尚未选择适用版本，需核对原文、对象结构与软件 API 后确定。"]
        if item.get("competing_source_versions"):
            lines += ["", f"同任务其他来源版本：{cell(item['competing_source_versions'])}。这些候选可能实现不同流程，不按版本号自动替换。"]
        origins = item.get("source_origins", [])
        if origins:
            lines += ["", "来源关联记录：", ""]
            for origin in origins:
                lines.append(f"- `{cell(origin.get('source_path', origin.get('path', '待核对')))}`；版本：{cell(origin.get('source_version', origin.get('version', '待核对')))}；来源身份：{cell(origin.get('source_identity', origin.get('source_role', origin.get('role', '见来源登记'))))}。")
    lines += ["", "## 预计输出与检查", "", "保存对象审计、参数与环境记录、关键表格和图。统计任务另记录样本层级、设计矩阵、contrast 和多重检验；空间任务记录坐标、图像比例及观测单位。预期输出不代表已经得到结果。", "", "## 未决项", ""]
    lines.extend(f"- {item}" for item in missing)
    lines += ["", "## 解释边界", "", "源代码和检索命中不构成本地验证。注释、整合、评分、轨迹、解卷积与通讯结果需要各自的输入和检查；观察性结构与模型输出只能支持其对应层级的解释。", ""]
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
    for name in ("donor", "condition", "sample", "cell-type"):
        parser.add_argument(f"--{name}-col")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--output")
    args = parser.parse_args()
    project = args.project.resolve()
    if not project.is_dir() or not args.goal.strip():
        parser.error("An existing project and a non-empty goal are required")
    overrides = {key: getattr(args, f"{key}_col") for key in ALIASES}
    context = discover_context(project, args.input, args.metadata, overrides)
    candidates = query_candidates(args.goal, args.task, args.language, args.platform, args.limit)
    target = write_plan(project, args.goal, render_plan(args.goal, context, candidates, args.task, args.language, args.platform), args.output)
    print(json.dumps({"plan": str(target), "candidates": len(candidates), "analysis_executed": False}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
