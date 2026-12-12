"""Write a source-linked SCST analysis plan; never execute an analysis."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.query_code_library import search_library, shortlist
from scripts.scst_routing import TLS_IMAGE_TASKS, TLS_TASKS, resolve_request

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
SAMPLE_TASKS = {"composition", "sample-detection"}
MISSING_IDS = {"na", "n/a", "null", "nan", "unknown", "缺失", "未知"}

def inspect_metadata(path: Path, overrides: dict[str, str | None] | None = None,
                     donor_missing: str | None = None) -> dict:
    """Inspect bounded metadata, not an expression matrix or an R object."""
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t" if path.suffix.lower() in {".tsv", ".txt"} else ",")
        columns = reader.fieldnames or []
        lookup = {column.strip().casefold(): column for column in columns}
        if len(lookup) != len(columns):
            raise ValueError(f"Metadata has duplicate column names: {path}")
        resolved, column_issues = {}, []
        for key, aliases in ALIASES.items():
            explicit = (overrides or {}).get(key)
            if explicit and explicit not in columns:
                raise ValueError(f"Metadata column does not exist: {explicit}")
            matches = [lookup[name] for name in aliases if name in lookup]
            if not explicit and len(matches) > 1:
                column_issues.append(f"{'、'.join(matches)} 均可能对应 {key}，请用 --{key.replace('_', '-')}-col 指定。")
            resolved[key] = explicit or (matches[0] if len(matches) == 1 else None)
            if key == "donor" and not explicit and "replicate" in lookup and len(matches) == 1:
                column_issues.append("replicate 可能是技术重复。确认独立生物样本标识后用 --donor-col 指定。")
        count = (overrides or {}).get("count") or lookup.get("n_cells")
        if count:
            if count not in columns:
                raise ValueError(f"Metadata column does not exist: {count}")
            resolved["n_cells"] = count
        elif {"target_count", "n_target", "cell_count"}.intersection(lookup) or {"target", "total"} <= lookup.keys():
            column_issues.append("疑似汇总表。请用 --count-col 指定目标群细胞数列，不能按记录行数判断检出。")
        if denominator := (overrides or {}).get("denominator"):
            if denominator not in columns:
                raise ValueError(f"Metadata column does not exist: {denominator}")
            resolved["denominator"] = denominator
        for column, n in Counter(resolved.values()).items():
            if column and n > 1:
                column_issues.append(f"{column} 同时用作多个字段。目标计数、分母和标识列须分开。")
        observed = {key: set() for key in resolved}
        donor_conditions = defaultdict(set)
        observations = []
        truncated = False
        suspect_id = False
        for row in reader:
            if len(observations) >= METADATA_ROW_LIMIT:
                truncated = True
                break
            observation = {key: (row.get(column) or "").strip() if column else ""
                           for key, column in resolved.items()}
            donor = observation["donor"]
            if donor_missing is None and donor.casefold() in MISSING_IDS:
                suspect_id = True
                observation["donor"] = ""
            elif donor == donor_missing:
                observation["donor"] = ""
            observations.append(observation)
            for key, value in observation.items():
                if value:
                    observed[key].add(value)
            if observation["donor"] and observation["condition"]:
                donor_conditions[observation["donor"]].add(observation["condition"])
    return {
        "path": str(path.resolve()), "columns": columns, "resolved_columns": resolved,
        "explicit_count": bool((overrides or {}).get("count")),
        "column_issues": column_issues, "suspect_id": suspect_id, "donor_missing": donor_missing,
        "observed_unique": {key: len(values) for key, values in observed.items()},
        "conditions": sorted(observed["condition"]), "inspected_rows": len(observations), "truncated": truncated,
        "repeated_donor_conditions": any(len(conditions) > 1 for conditions in donor_conditions.values()),
        "observations": observations,
    }

def discover_context(project: Path, inputs: list[str], metadata: str | None, overrides: dict | None = None,
                     donor_missing: str | None = None) -> dict:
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
    candidates = sorted(set(candidates))
    for path in candidates[:4]:
        try:
            tables.append(inspect_metadata(path, overrides, donor_missing))
        except (OSError, ValueError, csv.Error) as error:
            if metadata:
                raise ValueError(f"{path}: {error}") from error
            skipped.append({"path": str(path), "reason": str(error)})
    if len(candidates) > 4:
        skipped.append({"path": str(candidates[4]), "reason": f"已达四表上限，从此表起还有 {len(candidates)-4} 张未读"})
    return {"project": str(project), "inputs": descriptions, "metadata_count": len(candidates),
            "metadata_tables": tables, "metadata_skipped": skipped}


def paired_batch_model(pairs: list[tuple[str, str]]) -> dict:
    """After within-donor differencing, each pair is a directed batch edge.

    The condition effect is confounded iff all edges admit a batch potential
    with test minus reference equal to one. Incidence rank is vertices minus components.
    """
    edges = defaultdict(list)
    for before, after in pairs:
        edges[before].append((after, 1))
        edges[after].append((before, -1))
    level = {}
    estimable = False
    rank = len(pairs)
    for start in edges:
        if start in level:
            continue
        level[start] = 0
        stack = [start]
        while stack:
            batch = stack.pop()
            for neighbour, shift in edges[batch]:
                expected = level[batch] + shift
                if neighbour not in level:
                    level[neighbour] = expected
                    stack.append(neighbour)
                    rank += 1
                elif level[neighbour] != expected:
                    estimable = True
    full_rank = rank + int(estimable)
    return {"rank_without_condition": rank, "rank_with_condition": full_rank,
            "estimable": estimable, "residual_df": 2 * len(pairs) - full_rank,
            "columns": len(pairs) + len(edges)}


def cell_count(value: str) -> int | None:
    try:
        return int(value) if value.isdecimal() else None
    except ValueError:
        return None


def partial_coverage(table, target, contrast):
    """Summarize one incomplete table without claiming target-level replication."""
    fields = table["resolved_columns"]
    if not contrast or table["truncated"] or table["column_issues"] or not fields["condition"]:
        return {}
    ref, test = contrast
    rows = table["observations"]
    if fields["cell_type"] and target:
        counts = dict.fromkeys(contrast, 0)
        for row in rows:
            if row["cell_type"] == target and row["condition"] in counts:
                count = cell_count(row.get("n_cells", "1"))
                if count is None:
                    return {"unknown_counts": True}
                counts[row["condition"]] += int(count > 0)
        complete = all(r["condition"] and r["cell_type"] for r in rows)
        groups = {r["condition"] for r in rows}
        return {"target_rows": counts, "missing_group": complete and groups.issuperset(contrast) and not all(counts.values())}
    if fields["donor"] and fields["sample"]:
        owners = defaultdict(set)
        for row in rows:
            if row["sample"]:
                owners[row["sample"]].add((row["donor"], row["condition"]))
        if any(len(keys) > 1 for keys in owners.values()):
            return {}
        donors = {g: {r["donor"] for r in rows if r["condition"] == g and r["donor"] and r["sample"]} for g in contrast}
        return {"sample_pairs": len(donors[ref] & donors[test])}
    return {}


def assess_design(context: dict, target: str | None, contrast: tuple[str, str] | None,
                  *, adjust_batch: bool = False, sample_based: bool = False, paired_only: bool = False) -> dict:
    design = {"status": "unknown", "coverage": None, "issues": [], "target": target, "contrast": contrast}
    issues = design["issues"]
    tables = context["metadata_tables"]
    if context.get("metadata_count", 0) > 4:
        issues.append("自动发现仅检查前四张表，先按项目说明用 --metadata 指定当前表。")
        return design
    fields = dict(DESIGN_FIELDS)
    if sample_based:
        del fields["cell_type"]
        fields.update(n_cells="目标群细胞数（--count-col）", denominator="每份样本的合格母群细胞数（--denominator-col）")
    eligible = [table for table in tables if all(table["resolved_columns"].get(key) for key in fields)]
    if len(eligible) == 1 and not any(t["column_issues"] for t in tables if t is not eligible[0]):
        table = eligible[0]
    elif not eligible and len(tables) == 1:
        table = tables[0]
    else:
        table = None
    if table is None:
        issues.append("指定一张按样本或细胞记录的 metadata（--metadata）。自动发现的表格不会合并。")
    else:
        issues.extend(table["column_issues"])
    mapping = table["resolved_columns"] if table is not None else {}
    for key, label in fields.items():
        if not mapping.get(key):
            issues.append(f"缺少{label}，确认单表内字段及其含义。")
    if not target:
        issues.append("指定本次目标细胞类型（--target-cell-type）。")
    if contrast is None:
        issues.append("指定条件对比的参考组与比较组（--contrast REF TEST）。")
    if sample_based:
        if table and not mapping["cell_type"] and not table["explicit_count"]:
            issues.append("没有细胞类型列。核对每份样本一行的宽表后用 --count-col 指明目标群。")
        if issues:
            return design
    if table is None or not eligible or table["column_issues"]:
        if table is not None:
            partial = partial_coverage(table, target, contrast)
            if "sample_pairs" in partial:
                issues.insert(0, f"样本表按 {mapping['donor']} 可辨认 {partial['sample_pairs']} 对供体。未确认目标细胞覆盖。")
            if partial.get("unknown_counts"):
                issues.insert(0, "目标群的 n_cells 缺失或不是非负整数，先核对计数。")
            if counts := partial.get("target_rows"):
                detail = "、".join(f"{g} {n} 行" for g, n in counts.items())
                issues.insert(0, f"当前表中 {target} 的检出记录为 {detail}。行数不能作为独立样本数。")
                if partial["missing_group"]:
                    design["status"] = "blocked"
                    issues.insert(1, "目标群在一组无检出记录。核实完整性，不能补零或用其他细胞群替代。")
            if table["repeated_donor_conditions"]:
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
    donor_batches = defaultdict(set)
    unresolved_rows = 0
    sample_values = []
    units = {}
    duplicate_summary = False
    zero_denominator = 0
    for row in table["observations"]:
        donor, condition, sample, cell_type, batch = (row[key] for key in (*DESIGN_FIELDS, "batch"))
        if sample_based and not mapping["cell_type"]:
            cell_type = target
        if batch.casefold() in MISSING_IDS:
            batch = ""
        if sample and donor and condition:
            sample_assignments[sample].add((donor, condition))
            if batch:
                sample_batches[sample].add(batch)
        if cell_type not in ("", target) or (condition and condition not in contrast and condition.casefold() not in MISSING_IDS):
            continue
        if not all((donor, sample, cell_type)) or condition not in contrast or sample.casefold() in MISSING_IDS:
            unresolved_rows += 1
            continue
        count = cell_count(row.get("n_cells", "1"))
        if mapping.get("n_cells"):
            if (donor, condition) in units:
                duplicate_summary = True
            units[donor, condition] = sample
        if sample_based:
            denominator = cell_count(row["denominator"])
            if count is None or denominator is None:
                unresolved_rows += 1
                continue
            if count > denominator:
                issues.append("目标细胞数超过母群细胞数，先核对计数和分母口径。")
                design["status"] = "blocked"
                return design
            if not denominator:
                zero_denominator += 1
                continue
            sample_values.append(dict(sample=sample, donor=donor, condition=condition, target=count,
                                      denominator=denominator, fraction=count / denominator))
        elif not count:
            unresolved_rows += int(count is None)
            continue
        donors_by_condition[condition].add(donor)
        samples_by_condition[condition].add(sample)
        batches_by_condition[condition].add(batch)
        donor_batches[donor, condition].add(batch)

    reference, test = contrast
    paired = donors_by_condition[reference] & donors_by_condition[test]
    complete_pairs = len(paired)
    donor_counts = {key: len(values) for key, values in donors_by_condition.items()}
    design["coverage"] = {
        "target_cell_type": target, "reference": reference, "test": test,
        "donors_by_condition": donor_counts,
        "samples_by_condition": {key: len(values) for key, values in samples_by_condition.items()},
        "complete_pairs": complete_pairs,
        "unresolved_rows": unresolved_rows,
        "truncated": table["truncated"],
        "metadata_path": table["path"],
    }
    if duplicate_summary:
        issues.append("同一供体同一条件有多条目标汇总记录。先区分重复建库、重复取样和分装，核实去重与合并口径。")
        if sample_based:
            design.update(status="blocked", coverage=None)
            return design
    if sample_based:
        detected = {g: set() for g in contrast}
        for v in sample_values:
            if v["target"]:
                detected[v["condition"]].add(v["donor"])
        observed = {s for s, keys in sample_assignments.items() if any(g in contrast for _, g in keys)}
        missing_target = len(observed.difference(units.values()))
        design["coverage"].update(sample_values=sample_values, missing_target_samples=missing_target,
                                  zero_denominator=zero_denominator,
                                  count_column=mapping["n_cells"], denominator_column=mapping["denominator"],
                                  detected_by_condition={g: len(detected[g]) for g in contrast},
                                  paired_detected_by_condition={g: len(detected[g] & paired) for g in contrast},
                                  detection_changes=len((detected[reference] ^ detected[test]) & paired))
    if paired or paired_only:
        design["coverage"]["unpaired_samples"] = sorted(
            sample for sample, keys in sample_assignments.items()
            for donor, group in keys if group in contrast and donor not in paired and sample in samples_by_condition[group])
    if (any(len(values) > 1 for values in sample_assignments.values())
            or any(len(values) > 1 for values in sample_batches.values())):
        design["ambiguous_ids"] = True
        design["status"] = "blocked"
        if sample_based:
            design["coverage"] = None
        issues.append("样本 ID 对应多个供体、条件或批次，先核对样本表。")
    elif table["truncated"]:
        issues.append("表格截断，完整配对和缺组状态待复核。")
    elif sample_based and missing_target:
        issues.append(f"{missing_target} 份样本没有完整目标行。先核查清单，不能把缺行当作零细胞。")
    elif unresolved_rows:
        check = "供体、条件、样本 ID、细胞类型" + ("、n_cells（非负整数）" if mapping.get("n_cells") else "")
        if sample_based:
            check += "和分母"
        issues.append(f"对比范围内有 {unresolved_rows} 行字段缺失或无效，暂不纳入覆盖统计。请核对{check}。")
        if table["suspect_id"]:
            issues.append("供体列含疑似缺失编码。查阅项目说明后用 --donor-missing 指定缺失码，确认为合法 ID 时传空字符串。")
    elif not table["observations"]:
        design["status"] = "blocked"
        issues.append("样本表没有数据行。")
    elif not all(donor_counts.values()):
        design["status"] = "blocked"
        issues.append("至少一组没有合格分母和完整目标计数。" if sample_based else "目标细胞类型在对比条件中缺失，先核对缺组原因。")
    elif complete_pairs == 1 and all(n == 1 for n in donor_counts.values()) and (
            duplicate_summary or any(len(s) > 1 for s in samples_by_condition.values())):
        design["status"] = "blocked"
        issues.append("只有一对供体，重复取样不能增加独立配对数。")
    elif duplicate_summary:
        return design
    elif any(len(samples_by_condition[g]) > donor_counts[g] for g in contrast):
        issues.append("同一供体同一条件有多个样本 ID。核实技术重复或重复取样，不能增加独立供体数。")
    elif adjust_batch and not mapping["batch"]:
        issues.append("要求校正批次，但缺少批次字段。请核实批次记录并用 --batch-col 指定。")
    elif mapping["batch"] and any("" in values for values in batches_by_condition.values()):
        issues.append("对比范围内有空缺批次值，混杂状态待核实。")
    elif complete_pairs == 0:
        if min(donor_counts.values()) < 2:
            design["status"] = "blocked"
            issues.append("至少一组只有一位供体，缺少该组的独立生物重复。")
        else:
            design["status"] = "unpaired"
    elif all(count == complete_pairs for count in donor_counts.values()):
        design["status"] = "paired"
    else:
        design["status"] = "partial-pairing"
        if complete_pairs < 2:
            issues.append("仅观察到一对完整配对，完整配对子集缺少独立配对重复。")
    if paired_only and not paired and design["status"] != "unknown":
        design["assessment"] = {"scope": "complete-pairs", "status": "no-pairs", "estimable": None}
        design["status"] = "blocked"
        issues.insert(0, "筛后没有完整配对，停止配对推断，不能自动改用独立分组。")
    if design["status"] not in {"paired", "partial-pairing", "unpaired"}:
        return design
    if complete_pairs == 1 and design["status"] == "paired":
        design["status"] = "blocked"
        issues.append("只有一对供体，缺少独立配对重复。")
    shared = batches_by_condition[reference] & batches_by_condition[test]
    if not shared:
        design["status"] = "blocked"
        issues.append("条件与批次完全混杂，不能估计控制批次后的条件效应。")
    if not complete_pairs:
        # One independent observation per donor. The condition adds rank iff a batch spans groups.
        rank = len(batches_by_condition[reference] | batches_by_condition[test])
        design["assessment"] = model_summary("independent", rank, rank + int(bool(shared)),
                                             sum(donor_counts.values()), bool(mapping["batch"]))
        return design
    if any(len(donor_batches[d, c]) > 1 for d in paired for c in contrast):
        issues.append("同一供体同一条件涉及多个批次，需核实聚合单位后再检查设计矩阵。")
        if design["status"] == "paired":
            design["status"] = "unknown"
        return design
    donors = sorted(paired)
    if not mapping["batch"]:
        design["assessment"] = model_summary("complete-pairs", complete_pairs, complete_pairs + 1,
                                             2 * complete_pairs, False)
        return design
    pairs = [(next(iter(donor_batches[d, reference])), next(iter(donor_batches[d, test]))) for d in donors]
    model = paired_batch_model(pairs)
    design["assessment"] = model_summary("complete-pairs", model["rank_without_condition"],
                                         model["rank_with_condition"], 2 * complete_pairs, True)
    model["cross_batch_pairs"] = sum(before != after for before, after in pairs)
    model["donors_per_batch"] = Counter(batch for pair in pairs for batch in dict.fromkeys(pair))
    if complete_pairs <= 10:
        model["paired_batches"] = dict(zip(donors, pairs))
        if model["estimable"] and model["residual_df"] == 1 and complete_pairs > 2:
            model["leave_one_out"] = {d: paired_batch_model(pairs[:i] + pairs[i + 1:]) for i, d in enumerate(donors)}
    design["coverage"]["batch_model"] = model
    if not model["estimable"] and design["status"] != "blocked":
        issues.append("完整配对子集中，加入条件项后秩不变。控制供体和批次后无法单独估计条件效应。")
        if design["status"] == "paired":
            design["status"] = "blocked"
    elif model["residual_df"] == 0:
        issues.append("完整配对子集校正批次后无剩余自由度，不能据此进行统计检验。")
        if adjust_batch and design["status"] == "paired":
            design["status"] = "blocked"
    return design


def model_summary(scope, rank, full_rank, rows, batch):
    status = "confounded" if rank == full_rank else "saturated" if rows == full_rank else "estimable"
    return dict(scope=scope, status=status, rows=rows, batch_adjusted=batch,
                rank_without_condition=rank, rank_with_condition=full_rank,
                estimable=full_rank > rank, residual_df=rows - full_rank)


def filtered_context(context, samples, donors):
    table, = context["metadata_tables"]
    if table["truncated"] or table["column_issues"]:
        raise ValueError("筛除前须提供未截断且列名映射明确的样本表。")
    if any(s.casefold() in MISSING_IDS for s in samples):
        raise ValueError("样本 ID 为缺失码，不能据此排除样本。")
    rows = table["observations"]
    for key, ids in (("sample", samples), ("donor", donors)):
        missing = ids - {row[key] for row in rows if row[key]}
        if missing:
            raise ValueError(f"Unknown {key} ID: {', '.join(sorted(missing))}")
    retained = [row for row in rows if row["sample"] not in samples and row["donor"] not in donors]
    return dict(context, metadata_tables=[dict(table, observations=retained)])


def design_result(design):
    return {"design_status": design["status"], "design_coverage": design["coverage"],
            "design_assessment": design.get("assessment", {"status": "unknown", "estimable": None}),
            "design_issues": design.get("issues", [])}


def check_cohort(context, args, request, cell_type, contrast, adjust):
    opts = dict(adjust_batch=adjust, sample_based=request.task in SAMPLE_TASKS)
    design = assess_design(context, cell_type, contrast, **opts)
    if args.exclude_samples or args.exclude_donors:
        if not request.task:
            raise ValueError("筛除前请明确比较指标，使用 --task pseudobulk、composition 或 sample-detection。")
        if design.get("ambiguous_ids"):
            raise ValueError("同一样本 ID 对应多个供体、条件或批次。请先核对原表再筛选。")
        if not args.metadata or not cell_type or not contrast:
            raise ValueError("Exclusions require --metadata, --target-cell-type and --contrast")
        samples, donors = set(args.exclude_samples), set(args.exclude_donors)
        before = design_result(design)
        paired = bool((design["coverage"] or {}).get("complete_pairs"))
        design = assess_design(filtered_context(context, samples, donors), cell_type, contrast, paired_only=paired, **opts)
        design["before_filter"] = dict(before, excluded_samples=sorted(samples), excluded_donors=sorted(donors))
    if request.comparison:
        design["raw_counts_status"] = request.raw_counts_status
        if request.raw_counts_status in {"missing", "conflict"}:
            design["issues"].append(COUNTS_NOTE[request.raw_counts_status])
    return design


COUNTS_NOTE = {
    "missing": "缺少原始计数。不能把细胞数或归一化表达当成原始基因计数。",
    "conflict": "原始计数交付信息冲突。核对文件版本、来源和数据层后再决定能否使用。",
    "reported": "已声明有原始计数，尚未核验矩阵内容、细胞标识与注释是否一致。",
    "unknown": "原始计数是否可用待核实。文件名和细胞数汇总不能证明计数层可用。",
}


def inference_blocked(design):
    return (design.get("status") == "blocked" or design.get("raw_counts_status") in {"missing", "conflict"}
            or design.get("assessment", {}).get("status") in {"confounded", "saturated", "no-pairs"})


def unresolved_items(goal: str, task: str | None, context: dict, *, request=None, design=None,
                     studies=()) -> list[str]:
    request = request or resolve_request(goal, task)
    items = list((design or {}).get("issues", [])) if request.task in SAMPLE_TASKS else []
    if request.comparison:
        design = design or assess_design(context, None, None)
        items.extend(design["issues"])
        items.append("确认原始基因计数层、质控后的目标细胞覆盖和实际纳入样本的设计矩阵。")
    elif request.task == "sample-detection":
        items.append("核实样本清单、质控记录和统一的检出判据。确认注释表是否列全已检出的细胞类型。")
    elif request.task == "composition":
        items.append("核实每份样本的分母口径、独立供体和取样时间。将缺失样本与观察到的零计数分开。")
    elif request.task == "fastq-to-count":
        items.append("向测序方确认建库方案、读段结构、拆样记录、参考基因组和注释版本。")
    elif request.task == "tls-he-whole":
        items.append("核对整片文件、像素尺度、权重、参考轮廓和独立病理分期标签的可用范围。")
    elif request.task == "tls-he":
        items.append("核对切片与结构标识、每像素微米数、裁剪范围和独立病理复核。")
    elif request.task == "tls-table":
        items.append("核实逐结构表的切片、结构 ID、分期和缺失标记。按组织区汇总时还需位置。")
    elif studies:
        items.extend(s["input_check"] for s in studies if s.get("input_check"))
    elif request.spatial:
        items.append("确认观测单位、切片与供体对应关系、坐标单位与方向。叠图时核实图像比例。")
    elif request.velocity:
        items.append("核对 spliced 和 unspliced 计数的生成记录、细胞和基因 ID。")
    elif not request.task:
        items.append("要比较样本检出率、细胞比例，还是目标群内的基因表达？请说明观测单位和期望输出。")
    elif not context["inputs"]:
        items.append("补充实际输入路径、对象类型、物种及可用表达层。")
    if any(table["truncated"] for table in context["metadata_tables"]):
        items.append("样本表仅检查前 50,000 行，覆盖情况待全表复核。")
    return items


def cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def project_path(path, project):
    value = Path(path)
    return value.relative_to(project).as_posix() if value.is_relative_to(project) else value.name


def cited_file(title, relative):
    if relative and relative.startswith(("examples/", "scst/references/")) and (ROOT / relative).is_file():
        release = "de8dc4bd2ede12a55d539fdecf90c462bd622733"
        return f"[{title}](https://github.com/luvega/SC_ST_skills/blob/{release}/{relative})"
    return f"`{Path(relative).name}`" if relative else title


DESIGN_ROUTE = {
    "unknown": "供体或条件信息待确认，暂缓统计检验。先按项目说明核对表格和字段。",
    "blocked": "当前设计不支持所要求的条件比较。",
    "paired": "核实同一供体的配对关系及每对的可用样本，再评估供体阻断路线。",
    "unpaired": "按独立供体核实分组和各组重复，评估非配对条件模型与批次调整。",
    "partial-pairing": "存在不完整配对。先核实缺组原因、可用的独立配对数和保留规则，再评估可用设计。",
}

DETECTION = "样本检出率按条件分组，分子为检出目标细胞的样本数，分母为具备检出条件的样本数。"
NO_CHANGE = "完整配对中无人改变检出状态。仅描述检出情况，暂停配对检验，不能据此认定无效应。"
FRACTION = "细胞占比逐样本计算，分子为目标细胞数，分母为同一样本中按统一口径筛选的有效细胞总数。"
EXPRESSION = "群内表达比较需要与细胞注释对齐的原始基因计数。仅有检出记录或细胞数时，无法确认表达数据已交付。若任一组缺少目标群，暂停表达比较，不能补零。"


def batch_checks(coverage):
    model = coverage["batch_model"]
    counts = "、".join(f"{batch} {n} 位" for batch, n in sorted(model["donors_per_batch"].items()))
    cross = model["cross_batch_pairs"]
    mapping = (f"{cross} 位供体跨批次，需按实际批次分配核对模型" if cross else
               "每位供体只对应一个批次，供体固定效应可吸收批次间差异，无需重复加入批次项")
    before, after = model["rank_without_condition"], model["rank_with_condition"]
    decision = "条件提供独立信息" if model["estimable"] else "条件与供体、批次的效应无法分开"
    lines = [f"- 仅检查完整配对子集。各批次内的独立供体数为 {counts}。{mapping}。"]
    if pairs := model.get("paired_batches"):
        assignments = "、".join(f"{donor} {a}→{b}" for donor, (a, b) in pairs.items())
        lines.append(f"- 按 {coverage['reference']}→{coverage['test']} 列出各供体的批次，{assignments}。")
    lines += [f"- 以供体和批次为基准，加入条件后设计矩阵的秩由 {before} 到 {after}。"
              f"秩表示独立信息的维数。{decision}，剩余自由度为 {model['residual_df']}。",
              "- 删去样本后按实际保留的完整配对重新检查条件可估性和剩余自由度。秩不增加时条件不可估。秩增加但剩余自由度为 0 时模型饱和，暂停检验。"]
    if cross and after < model["columns"] and model["estimable"]:
        lines.append("- 存在冗余列。先核对供体与批次的对应关系，重新编码后再确认模型满秩。")
    if model["estimable"] and model["residual_df"] == 1:
        lines.append("- 仅剩一个自由度，结果容易受单个样本影响。逐对检查变化方向，保留探索性解释。")
    for donor, reduced in model.get("leave_one_out", {}).items():
        decision = "条件可估" if reduced["estimable"] else "条件不可估"
        if not reduced["residual_df"]:
            decision += "，模型饱和"
        lines.append(f"  - 去掉 {donor} 后，秩由 {reduced['rank_without_condition']} 到 {reduced['rank_with_condition']}。"
                     f"{decision}，剩余自由度为 {reduced['residual_df']}。")
    return lines


def sample_checks(task, design):
    if not (coverage := design.get("coverage")):
        return design.get("issues", [])[:1]
    state = design["status"]
    lines = [f"目标群为 {coverage['target_cell_type']}。{DESIGN_ROUTE[state]}",
             f"- 仅按表内可核实的记录统计。完整配对供体数：{coverage['complete_pairs']}。"
             f"分母为零排除 {coverage['zero_denominator']} 行，待核实 {coverage['unresolved_rows']} 行。"]
    if state in {"blocked", "unknown"}:
        lines[0] += design["issues"][0]
    if task == "sample-detection":
        lines.append(f"- `{coverage['denominator_column']}` 大于零且目标数有效时才纳入。"
                     f"`{coverage['count_column']}` 至少为 1 记为检出。各组统计包含单侧记录。")
        for group, n in coverage["samples_by_condition"].items():
            k = coverage["detected_by_condition"][group]
            lines.append(f"- {group} {k}/{n}（{k/n:.1%}）。" if n else f"- {group} 无合格样本，检出率缺失。")
        if pairs := coverage["complete_pairs"]:
            counts = "，".join(f"{g} {k}/{pairs}" for g, k in coverage["paired_detected_by_condition"].items())
            lines.append(f"- 仅看完整配对，{counts}。其中有 {coverage['detection_changes']} 位供体的检出状态改变。")
            if not coverage["detection_changes"] and state == "paired":
                lines[0] = f"目标群为 {coverage['target_cell_type']}。{NO_CHANGE}"
    else:
        values = coverage["sample_values"]
        lines.append(f"- 可核实 {len(values)} 份样本。每份按 `{coverage['count_column']} / {coverage['denominator_column']}` 计算占比，以下最多列前 10 份。")
        if values and not coverage["truncated"]:
            n = min(v["denominator"] for v in values)
            lines.append(f"- 已核实样本中最小母群为 {n} 个细胞。母群不变时，1 个细胞改归或移出目标群会让占比变动 {100/n:.4g} 个百分点。母群越小，分类波动的影响越大。")
        for v in values[:10]:
            lines.append(f"  - {v['sample']}（{v['condition']}）{v['target']}/{v['denominator']} = {v['fraction']:.2%}。")
    if coverage.get("batch_model"):
        lines += batch_checks(coverage)
    return [*lines, ""]


def model_note(model):
    if model.get("estimable") is None:
        return "缺少可核实的模型，暂不报告秩和自由度。"
    scope = f"完整配对 {model['rows'] // 2} 对" if model["scope"] == "complete-pairs" else "独立供体"
    batch = "纳入批次" if model["batch_adjusted"] else "未校正批次"
    decision = {"estimable": "条件可估", "confounded": "条件不可估，批次与条件无法分开",
                "saturated": "条件可估，但模型饱和，暂停检验"}[model["status"]]
    return (f"{scope}，{batch}，{model['rows']} 份样本。加入条件后秩从 {model['rank_without_condition']} "
            f"到 {model['rank_with_condition']}，剩余自由度 {model['residual_df']}。{decision}。")


def analysis_steps(request, design, studies, candidates, language):
    if request.comparison:
        lines = [DESIGN_ROUTE[design["status"]]]
        if design["status"] in {"unknown", "blocked"} and design["issues"]:
            lines[0] += design["issues"][0]
        if coverage := design["coverage"]:
            lines += ["", f"- 目标群为 {coverage['target_cell_type']}。比较 {coverage['test']} 相对 {coverage['reference']} 的表达。",
                      f"- 完整配对供体数：{coverage['complete_pairs']}。按当前表中可辨认的记录统计，质控后需重查。"]
            for group, n in coverage["donors_by_condition"].items():
                lines.append(f"- {group} 观察到 {n} 位供体、{coverage['samples_by_condition'][group]} 个样本 ID。")
            if coverage.get("batch_model"):
                lines.extend(batch_checks(coverage))
        if not coverage or not all(coverage["donors_by_condition"].values()):
            lines += ["", EXPRESSION, "先按样本 ID 对齐样本清单与注释，区分未采样、未检出和记录缺失。若另问检出或占比，需分别核对分母。",
                      f"- {DETECTION}", f"- {FRACTION}"]
        if inference_blocked(design):
            return lines + ["", "保留逐样本的覆盖与排除表，暂停条件检验。"
                            "计数交付后按细胞 ID 对齐原始基因计数与注释，按生物样本和目标群逐基因求和。"
                            "补齐计数不会改变批次安排。删样或补样后用实际名单重新核算。"]
        if design["status"] == "paired":
            lines.append("- 每个供体每个条件保留一个生物学观测。先查重复建库，患者配对分析保留供体项。")
        return lines + ["", "设计确认后再开展以下工作。", "",
                        "1. 按细胞 ID 对齐注释与原始计数。按生物样本、条件和目标细胞类型求和，核对合计值及每份样本的目标细胞数。缺组不能补零。",
                        "2. 将汇总矩阵的列与设计表逐一对应。重查批次、秩和剩余自由度。条件效应不可估或无剩余自由度时暂停检验。",
                        "3. 保存基因、变化方向、效应大小、标准误、校正后的显著性与拟合失败原因。检查变化是否由单一样本主导。"]
    if request.task == "sample-detection":
        target = design.get("target") or "目标群"
        ref, test = design.get("contrast") or ("参照组", "比较组")
        return [*sample_checks(request.task, design), DETECTION, "",
                f"1. 按样本 ID 对齐样本清单和注释，逐样本标记 {target} 是否检出。未采样、未通过质控和记录不全的样本单列，不能算作未检出。",
                f"2. 分别列出 {ref} 与 {test} 的分子、分母和检出率。分母为零时记为缺失。技术重复合并后每个样本只计一次。",
                "3. 按供体核对独立重复。配对时逐人列出两次检出状态和缺访原因。"]
    if request.task == "composition":
        target = design.get("target") or "目标细胞"
        ref, test = design.get("contrast") or ("参照组", "比较组")
        return [*sample_checks(request.task, design),
            f"先核实每份样本的{target}数和分母。仅有目标计数时无法比较占比。", "",
            f"1. {FRACTION}同一样本的技术重复先核对计数是否重叠，再分别合计分子和分母。分母为零或目标数超过总数时先查原表。",
            f"2. 每份样本用目标数除以约定分母。已完整采样且分母为正时，未检出记为零。未采样或分母为零记为缺失。配对时逐人用 {test} 减 {ref}，乘 100 后以百分点报告。确认对比方向后再汇总。",
            "3. 保留原始计数、占比、缺失原因和可配对供体数。只连接同一供体的两次观测。独立分组按样本展示分布，不跨患者合并细胞。占比变化不能证明组织内绝对数量改变。"]
    if request.task == "fastq-to-count":
        return [
            "当前从 FASTQ 读段开始。建库和参考版本确认后才能确定计数参数。", "",
            "1. 核对样本清单、读段配对及测序批次。明确细胞条形码和分子标识 UMI 位于哪条读段。文件不齐或拆样关系不清时先暂停。",
            "2. 按建库方案匹配计数工具和参考索引，保留版本、参数及运行日志。逐样本复核条形码识别、比对和读段分配摘要。",
            "3. 交付原始及过滤后计数、基因和条形码表、样本对应表和质控报告。核对矩阵维度与行列标识，保留样本前缀再建对象。"]
    if request.task in TLS_IMAGE_TASKS:
        if request.platforms != ("H&E",):
            return ["平台与图像任务需要核对。请确认是否另有 H&E 图像及像素尺度，以及目标是图像检测还是平台计数质控。当前不指定检测脚本。"]
        if not candidates:
            return [f"当前库没有匹配 {language or '所选条件'} 的 H&E 图像实现。暂不安排图像推断。",
                    "如能另行取得逐结构分期表，可以按切片汇总。已有表无法检查整片漏检。"]
        if request.task == "tls-he-whole":
            return ["先检查原图与像素尺度。整片示例只验证过一张切片，换片需重新核查。", "",
                    "1. 用 `tls_he_scan.py` 生成组织掩膜，核对浅染组织和 HookNet-TLS 重叠滑窗覆盖。若漏掉组织，先回查掩膜。",
                    "2. 用 `tls_he_whole.py merge` 合并重叠像素的类别概率，在全局网格提取轮廓。跨块去重后再给结构编号，回到原图核对重叠区。",
                    "3. 用 `tls_he_classify.py` 分期。仅第一步为 Mature 才采用第二步。另列未决结构及独立复核状态。",
                    "4. 固定预测后用 `tls_he_whole.py report` 读取参考 XML，分别复核未匹配的预测和参考结构。"]
        return ["单窗示例采用标注引导的 HookNet-TLS 检测。已有单结构图块可跳过检测，先核对切片与裁图坐标。",
                "记录两步分数。Immature 不进入第二步，Mature 才读取第二步结果。并列或未决记为 review。"]
    if request.task == "tls-table":
        if request.by_patient:
            return ["先用现成分期表按患者汇总。原图仅用于回查，无需重新检测或分期。", "",
                    "1. 核对患者与切片的对应，按患者、切片与结构 ID 去重。跨切片重复结构须先确认，标签冲突单列复核。",
                    "2. 确认成熟标签的定义。逐患者合计各切片成熟结构数，除以该患者有明确分期的结构总数。避免直接平均各片比例。",
                    "3. 保留逐片明细与患者汇总表，列出分子、分母、未分期数和占比。无有效分母时记缺失。筛选表只能描述所收录的结构。"]
        return ["已有标签可用于切片内汇总，无法据此评估图像漏检。", "",
                "1. 按切片 ID 与结构 ID 去重，保留未评估区域和分期缺失记录。核实成熟标签定义。只有成熟总类时不能拆成两个亚期。",
                "2. 分子为符合成熟定义的结构数，分母为同片已有明确分期的结构数。另报未分期数。无有效分母时记录缺失。",
                "3. 按组织区汇总时在区内重算分母，不与切片合计重复相加。图 5C 按阶段求位置比例，分母不同。筛选后的结构表不能直接推算全片密度。"]
    if request.velocity:
        if request.missing:
            return [f"当前缺少 {'、'.join(request.missing)}，无法据此估计 RNA velocity。归一化表达不能替代缺少的计数层。",
                    "先整理细胞和基因标识，向交付方索取两类计数及其生成记录。补齐前暂缓模型和方向解释。"]
        return ["核对 spliced 和 unspliced 计数层的来源、维度和标识。保存匹配率和缺失清单，错位时先修正。",
                "用已知采样时间和细胞状态检查方向是否一致。保留不确定区域，不用箭头单独认定谱系。"]
    if studies:
        return ["按下方方法卡核对适用单位和必要输入，只移用与研究目标相符的步骤。"]
    if request.task == "annotation":
        return ["先核对物种、组织、表达层与参考标签覆盖。", "",
                "1. 用细胞 ID 对齐聚类、参考预测和原始注释，冲突或缺失的 ID 单列。",
                "2. 逐群查看支持和反对的 marker 表达及样本分布。参考标签冲突、低置信或只在单一样本出现时保留待复核标签。",
                "3. 输出逐细胞复核表，保留细胞 ID、样本、群、各参考标签、置信度、marker 依据、最终标签和审核理由。"]
    if request.doublet:
        return ["按建库单元核查原始计数和条形码。区分双细胞检测、接收外部标签和实际过滤三个步骤。",
                "保留逐细胞分数、判定与过滤前后样本计数。若只有外部标签，先查来源及 ID 对齐情况。"]
    if request.task == "qc":
        return ["先逐样本核对原始计数、基因标识和细胞条形码。记录建库方式，区分单核和完整细胞。",
                "画每个样本的总计数、检出基因数和线粒体占比分布。先核实异常尾部是否集中于一个样本或细胞群，再确定过滤规则。",
                "保留每个细胞的去留原因、各样本过滤前后的数量和原始计数。若过滤集中在某一组，回查判据后再开展组间比较。"]
    if request.spatial:
        unit = "Visium spot（捕获点）" if request.platform == "Visium" else request.observation_unit or "平台实际观测单位"
        if "coordinates" in request.missing:
            return [f"缺少坐标，目前只能逐片核对 {unit} 的 ID、原始总计数与零计数比例。",
                    "先取得同一版本的位置表，验证键唯一、覆盖率、单位和方向。坐标恢复前暂停空间定位与距离分析。"]
        if request.task == "segmentation-qc":
            return ["核查已有分割结果。按细胞 ID 连接轮廓与计数矩阵，分别列出重复和未匹配记录。",
                    "记录过滤前后的分母。只有分割细胞表时先核查计数，不能据此判断核边界是否准确。"]
        if request.task == "spatial-qc" and request.platform == "Xenium":
            return ["先核对每张切片的细胞表。每行代表一个已分割细胞，逐片检查细胞 ID 是否唯一、计数类别是否齐全。",
                    "先对照导出记录核对细胞总数和零转录本细胞数。区分实测零值和未交付的列，缺少必需列时取回完整导出。",
                    "整表汇总不能定位异常。需要空间复核时，从原始细胞表取出细胞 ID、质心与计数，另行核对坐标和图像配准。"]
        steps = [f"按 {unit} 对齐计数和坐标，逐片检查重复 ID、缺失位置、轴方向及比例尺。",
                 "在同一坐标系绘制组织覆盖和计数分布。边缘或接缝异常时先核查尺度与配准，保留逐片记录。"]
        if request.task == "spatial-domain":
            steps.append("比较各区域的表达特征与空间连续性，输出分区图。另用独立组织标注核对边界，排查低计数或组织缺损造成的假分区。")
        return steps
    if not request.task:
        lines = ["先确认要回答的问题和观测单位。确认前只整理样本清单与输入来源。"]
        if design.get("coverage") or request.endpoint_unknown:
            lines += [f"- {DETECTION}", f"- {FRACTION}", f"- {EXPRESSION}"]
        if coverage := design.get("coverage"):
            counts = coverage["donors_by_condition"]
            lines.append("")
            lines.append(f"样本表中 {coverage['target_cell_type']} 的供体覆盖为 " +
                         "、".join(f"{group} {n} 位" for group, n in counts.items()) +
                         f"，可辨认完整配对 {coverage['complete_pairs']} 对。未检出与未采样需要分开核实。")
            if coverage.get("batch_model"):
                lines += ["", "如比较目标群内表达，先核对含该群的配对样本。", "", *batch_checks(coverage)]
        return lines + design.get("issues", [])
    return ["按样本核对对象类型、原始计数层、细胞标识和元数据，记录缺失及重复。",
            "按任务与候选脚本的输入要求核查依赖、参数与输出。先保留原始对象和处理记录，再比较各样本的质量分布与保留数量。"]


def figure_advice(request, design, candidates):
    if request.comparison:
        if inference_blocked(design) or design.get("status") not in {"paired", "unpaired"}:
            return "先画供体 × 条件覆盖图，用颜色区分批次，空格标明缺失原因。设计核清前只描述样本覆盖，暂缓组间推断。"
        pairing = "只连接同一供体的两点，检查变化方向是否一致" if design["status"] == "paired" else "展示各组独立供体的分布，不跨人连线"
        return (f"选定基因后，横轴放条件，纵轴放同一尺度的样本汇总归一化表达。每位供体每个条件一个点，{pairing}。"
                "若关注全基因效应，待模型可估且拟合通过后再画效应量与区间图。")
    if request.task == "composition":
        if design.get("status") == "unpaired":
            return ("按条件展示独立供体的样本占比，每人一个点，不跨人连线。"
                    "标明目标数和母群分母，保留真实零，分母为零时留空。")
        return ("先核实每份样本的目标数和分母，分母缺失或为零时标为不可计算。横轴放条件，纵轴放占比。"
                "核清重复取样后展示各供体的点，只连接同一供体的配对观测。有配对时可另画逐人的百分点差。")
    if request.task == "sample-detection":
        return ("按条件列出检出数和具备检出条件的样本数，再画检出率点图。逐人核对重复取样。"
                "分母未确认时改用样本状态图，区分检出、未检出与缺资料。")
    if request.task in TLS_IMAGE_TASKS:
        if not candidates or request.platforms != ("H&E",):
            return "先核实图像输入和可用实现。暂缓预测轮廓叠图。若另有分期表，可逐片展示分期构成与未决数。"
        return ("在原图坐标叠加候选轮廓，按预测分期着色，保留未决类。若有人工轮廓，另标漏检与误检。"
                "轮廓重合度只能核对定位，分期还需独立标签。")
    if request.task == "tls-table":
        return "逐片画各期占比并标出分母与未决数。若比较患者，先按患者重算分子和分母，再画患者点图。"
    if request.task in {"spatial-qc", "segmentation-qc"}:
        if "coordinates" in request.missing:
            return "缺少坐标，不能测距或定位低计数区域。先逐片画总计数分布，标明零计数和有效分母。"
        unit = request.observation_unit or ("spot" if request.platform == "Visium" else "待核实的观测单位")
        overlay = "缺图时不叠加底图。" if "image" in request.missing else "叠图前核实配准。"
        return (f"逐片按空间 x、y 坐标定位 {unit}，用颜色表示总计数，核实等比例坐标和比例尺。{overlay}"
                "有配准图或独立组织掩膜时才确定边缘，缺少边界依据时暂停分带。单列疑似裁切边。"
                "各距离带标出低计数个数与合格总数，保留有效零值。切片内的点不能充当独立患者。")
    if request.task == "qc":
        measure = "双细胞分数" if request.doublet else "总计数与检出基因数"
        return f"按建库单元画{measure}的分布，标注拟用阈值。再按样本画过滤前后保留率，检查损失是否集中在某一组。"
    return "先确认比较指标、作图单位和数据列。核实数据覆盖与缺项后再定图型。"


def render_plan(goal: str, context: dict, candidates: list[dict], task: str | None, language: str | None,
                platform: str | None, *, request=None, design=None, retrieval=None, figures=None) -> str:
    request = request or resolve_request(goal, task, platform)
    if design is None:
        design = assess_design(context, None, None) if request.comparison else {}
    retrieval = retrieval or {}
    studies = retrieval.get("study_methods", [])
    missing = unresolved_items(goal, task, context, request=request, design=design, studies=studies)
    language = language or request.language
    language = {"r": "R", "python": "Python", "py": "Python"}.get((language or "").lower(), language)
    platform_label = "、".join(request.platforms) or "待确认"
    route = analysis_steps(request, design, studies, candidates, language)
    if design.get("before_filter") or request.comparison:
        summary = []
        if before := design.get("before_filter"):
            ids = [f"{label} {', '.join(before[key])}" for label, key in
                   (("样本", "excluded_samples"), ("供体", "excluded_donors")) if before[key]]
            summary.append("排除" + "、".join(ids) + "。筛前只作对照，筛后决定能否比较。")
            summary.append("- 筛前　" + model_note(before["design_assessment"]))
            summary.append("- 筛后　" + model_note(design.get("assessment", {})))
            if single := (design["coverage"] or {}).get("unpaired_samples"):
                summary.append("- 仅保留单侧记录的样本不进入配对模型。" + "、".join(single))
        elif model := design.get("assessment"):
            summary.append("设计核算　" + model_note(model))
        if request.comparison:
            summary.append("数据核对　" + COUNTS_NOTE[request.raw_counts_status])
        route[0] = "\n\n".join([*summary, route[0]])
    lines = [f"# 分析方案 · {goal}", "", f"{datetime.now():%Y-%m-%d} · 草稿 · 方案尚未执行。", "",
             route[0], "", "## 研究目标与输入", "",
             f"语言 {language or '按任务选择'}。任务 {request.task or '待确认'}。平台 {platform_label}。", ""]
    if retrieval.get("index_scope") == "public-metadata":
        lines += ["使用公开元数据和精选脚本。维护机上的完整来源和运行文件未随库分发。", ""]
    for item in context["inputs"]:
        kind = {"directory": "目录存在，内部结构待核对", "file": "文件存在", "missing": "路径尚不存在"}
        lines.append(f"- `{project_path(item['path'], context['project'])}`。{kind[item['kind']]}。仅检查路径。")
    for table in context["metadata_tables"]:
        columns = "、".join(f"{k}={v}" for k, v in table["resolved_columns"].items() if v)
        lines.append(f"- `{project_path(table['path'], context['project'])}` 已检查 {table['inspected_rows']} 行。候选字段 {columns or '待确认'}。")
        if table.get("donor_missing") is not None:
            lines.append(f"  供体列缺失码 {table['donor_missing'] or '仅空白'}。")
    for table in context.get("metadata_skipped", []):
        reason = table["reason"].replace(str(context["project"]), ".")
        lines.append(f"- 跳过 `{Path(table['path']).name}`。{reason}。")
    if len(route) > 1:
        lines += ["", "## 分析步骤与检查", "", *route[1:]]
    if figures:
        lines += ["", "## 图表建议", "", figure_advice(request, design, candidates), "",
                  "初稿未调用 scipilot-figure-skill，未检查作图数据的分布，未绘图。"]
        if figures == "templates":
            composition = ("独立供体分组点图、百分比轴、不连线" if design.get("status") == "unpaired"
                           else "样本占比点图、百分比轴、仅核实配对后连线、缺访保留单点")
            needs = {"composition": composition,
                     "sample-detection": "样本状态矩阵、分组检出率和有效分母",
                     "spatial-qc": "空间散点、等比例坐标、跨切片共用色标"}
            brief = ("逐片计数分布与零值比例" if request.spatial and "coordinates" in request.missing
                     else needs.get(request.task, "按上述图型核对观测单位、分组与必要字段"))
            lines.append(f"待查 figure-library（未检索）。{brief}。语言为 {language or '待确认'}。只发送通用描述。")
    lines.append("")
    if retrieval.get("gap_reason") == "endpoint-unknown":
        lines.append("比较指标待确认，暂不指定代码。")
    elif request.velocity and request.missing:
        lines.append("以下资料用于核对所缺输入。暂不推荐执行脚本。")
    elif candidates and inference_blocked(design):
        lines.append("下列案例仅供查阅数据格式和汇总方法。当前设计不支持其中的条件检验。")
    elif candidates:
        lines.append("以下代码用于参考。先核对项目数据和设计是否满足脚本条件，再选择实现。")
    elif retrieval.get("study_methods"):
        lines.append("下节列出相关论文、可查阅的材料和已核对的范围。")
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
                      f"{cited_file('方法卡', study['reference'])} · [原论文](<{study['source_url']}>)",
                      f"论文整体流程的核对状态 `{study['validation_status']}`。"]
            if code_url := study.get("code_url"):
                lines.append(f"[作者固定版本代码 {study.get('code_version', '')}](<{code_url}>)"
                             f"（{study.get('code_license', '许可见来源')}）")
            for module in study.get("author_modules", []):
                lines.append(f"- [{module['title']}](<{module['url']}>)，`{module['validation_status']}`。")
            for code in study["adaptations"]:
                if any(code["reference"] == item.get("relative_code_path") for item in candidates):
                    continue
                label = cited_file(code["title"], code["reference"])
                if code["evidence_status"] in {"changed", "missing", "invalid"}:
                    label = f"{code['title']}（`{code['reference']}`，当前文件与历史实测的关联待核对）"
                lines += [f"- {label}。登记验证状态 `{code['validation_status']}`，"
                          f"历史关联 `{code['historical_validation_status']}`，当前证据 `{code['evidence_status']}`。{code['evidence_reason']}"]
                if code.get("validation_record_path"):
                    lines.append(f"  {cited_file('历史实测记录', code['validation_record'])}。")
                if code.get("validation_scope"):
                    lines.append(f"  {code['validation_scope']}")
                if request.task == "tls-table":
                    lines.append("  该 R 示例限定作者原队列表及字段。仅有切片、结构和分期三列的表需另行适配。")
                    if request.by_patient:
                        lines.append("  这里只借鉴逐片计数。患者汇总还要核对患者映射，重新合计分子和分母。")
            if request.task not in TLS_TASKS:
                lines += ["", *(f"{n}. {step}" for n, step in enumerate(study["planning_steps"], 1)), ""]
    if candidates:
        lines += ["", "## 带来源代码候选", "", "| ID | 语言/框架 | 形态 | 来源与版本 | 章节 | 验证状态 |", "|:---|:---|:---|:---|:---|:---|"]
    for item in candidates:
        fields = (item["unit_id"], f"{item.get('language', '')}/{item.get('framework', '')}",
                  item.get("candidate_form", "待核对"), f"{item.get('source_title', '')} {item.get('source_version', '')}",
                  "、".join(item.get("chapter_ids", [])), item.get("validation_status", "未核验"))
        lines.append("| " + " | ".join(map(cell, fields)) + " |")
    for item in candidates:
        path = item.get("relative_code_path") or item.get("local_code_path", "")
        lines += ["", f"### `{item['unit_id']}`", "", item.get("applicability", "先核实代码适用范围。")]
        if path.startswith("examples/") and item.get("evidence_status") in {"changed", "invalid", "missing"}:
            lines.append(f"登记路径 `{path}`。当前证据异常，先核对脚本版本与实测记录。")
        elif path.startswith("examples/"):
            lines.append(f"{cited_file('查看公开脚本', path)} · `{path}`")
        else:
            lines.append(f"中心库相对路径 `{path}`。用上方 ID 在完整库定位，公开副本可能只提供出处。")
        if request.task == "tls-he-whole":
            lines += [cited_file("整片复跑说明", "examples/studies/tls-he-whole.md"), "检测与分期需分开配置环境。"]
        handoff = item.get("handoff", {})
        details = (("输入", handoff.get("input") or item.get("input_object")),
                   ("依赖", item.get("dependencies")), ("预期输出", handoff.get("output")),
                   ("适配", None if handoff else item.get("adaptation_points")))
        for label, values in details:
            if values:
                lines.append(f"- {label}　" + ("、".join(values) if isinstance(values, list) else str(values)))
        if handoff:
            followup = handoff["next"]
            if request.comparison:
                if inference_blocked(design) or design.get("status") == "unknown":
                    followup = "仅核对输入格式和聚合条件。解决上述设计问题并重新核算后，才能进行条件检验。"
                elif design["status"] == "unpaired":
                    followup = "核对各独立供体的计数和组别。不能照搬配对模型。按项目条件和可估的批次项重建设计，重查秩与剩余自由度。"
                elif design["status"] == "partial-pairing":
                    followup = "标出单侧样本。若只分析完整配对，先核实排除原因，重算可用供体数与设计矩阵。"
                elif design["status"] == "paired" and item.get("case_id"):
                    ref, test = design["contrast"]
                    followup = (f"按项目供体和条件对齐聚合矩阵与设计表，核对每组细胞数与计数总和。"
                                f"复核供体项、批次、秩和剩余自由度，再解释 {test} 相对 {ref} 的 log2FoldChange 和 padj。")
            lines.append(f"- 下一步　{followup}")
        if item.get("source_role", "").endswith("unreviewed"):
            lines.append("- 来源尚未系统核对。回到原书或软件文档检查接口、参数和前置变量。")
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
                lines += ["", cited_file("查看历史实测记录", evidence)]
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
    if request.task in TLS_IMAGE_TASKS and candidates:
        if request.task == "tls-he-whole":
            output = ("保存模型与输入校验值、组织掩膜、滑窗覆盖和全局轮廓。按 TLS_ID 关联 structures.csv 与分数、step2_used。"
                      "用 slide.csv 核对组织面积、候选密度和成熟比例的分母，用 audit.json 核对未匹配结构。")
            boundary = "整片和单窗口实测共用一张切片。参考轮廓不提供成熟分期真值，评估分期准确率还需独立病理标签和新病例。"
        else:
            output = "保存原图坐标、轮廓叠图和逐结构分期表。两次裁图共用同一 TLS_ID，核对 step2_used 和未决比例。"
            boundary = "单窗口 IoU 只描述该处轮廓重合。盲检需要未按标注筛选的区域。分期准确率需独立病理标签。"
        lines += ["", "## 预计输出与检查", "", output, "", boundary]
    remaining = [item for item in missing if item not in route[0]]
    if remaining:
        lines += ["", "## 未决项", "", *(f"- {item}" for item in remaining)]
    lines += ["", "固定输入的实测范围仅适用于相应案例。当前项目尚未执行，适配后需重新核验。", ""]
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
    target.parent.mkdir(parents=True, exist_ok=True)
    candidate, number = target, 2
    while True:
        try:
            with candidate.open("x", encoding="utf-8") as stream:
                stream.write(content)
            return candidate
        except FileExistsError:
            candidate = target.with_name(f"{target.stem}-v{number}{target.suffix}")
            number += 1

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--goal", required=True)
    parser.add_argument("--figures", nargs="?", const="advice", choices=("advice", "templates"),
                        help="Include figure advice or a template search brief without plotting or searching")
    parser.add_argument("--task")
    parser.add_argument("--language")
    parser.add_argument("--platform")
    parser.add_argument("--input", action="append", default=[])
    parser.add_argument("--metadata")
    parser.add_argument("--exclude-samples", nargs="+", action="extend", default=[], metavar="ID",
                        help="Recheck after excluding these sample IDs from the specified table")
    parser.add_argument("--exclude-donors", nargs="+", action="extend", default=[], metavar="ID",
                        help="Recheck after excluding all observations from these donors")
    parser.add_argument("--donor-missing", help="Project-specific missing donor ID. Use an empty string for literal IDs.")
    parser.add_argument("--adjust-batch", action="store_true", help="Require batch information for the comparison")
    parser.add_argument("--check-design", action="store_true", help="Inspect design only, without code retrieval or file creation")
    for key in (*ALIASES, "count", "denominator"):
        parser.add_argument(f"--{key.replace('_', '-')}-col")
    parser.add_argument("--target-cell-type", help="Target cell-type label from the selected metadata table")
    parser.add_argument("--contrast", nargs=2, metavar=("REF", "TEST"), help="Reference and test condition labels")
    parser.add_argument("--limit", type=int, help="Show this many candidates instead of the default shortlist")
    parser.add_argument("--verify-files", action="store_true", help="Check recorded input/output hashes without running analysis")
    parser.add_argument("--output")
    args = parser.parse_args()
    project = args.project.resolve()
    if not project.is_dir() or not args.goal.strip():
        parser.error("An existing project and a non-empty goal are required")
    overrides = {key: getattr(args, f"{key}_col") for key in (*ALIASES, "count", "denominator")}
    cell_type = (args.target_cell_type or "").strip() or None
    contrast = tuple(label.strip() for label in args.contrast) if args.contrast else None
    if contrast is not None and (not all(contrast) or contrast[0] == contrast[1]):
        parser.error("--contrast requires two distinct, non-empty condition labels")
    task = args.task
    request = resolve_request(args.goal, task, args.platform)
    sample_based = request.task in SAMPLE_TASKS
    if args.denominator_col and not sample_based:
        parser.error("--denominator-col requires a composition or sample-detection goal")
    if not args.check_design and request.task is None and cell_type and contrast and not request.endpoint_unknown:
        task = "pseudobulk"
        request = resolve_request(args.goal, task, args.platform)
    if (cell_type or contrast) and not request.comparison and request.task not in ("composition", "sample-detection", None):
        parser.error("Choose expression, composition or sample detection before specifying a target or contrast")
    try:
        context = discover_context(project, args.input, args.metadata, overrides, args.donor_missing)
        adjust = args.adjust_batch or bool(re.search(r"(?:校正|调整|考虑|控制)(?:测序|建库)?批次", args.goal))
        check_design = sample_based or request.comparison or (request.task is None and (args.check_design or (cell_type and contrast)))
        if (args.check_design or args.exclude_samples or args.exclude_donors) and not check_design:
            parser.error("--check-design supports expression, composition, sample detection or unresolved comparisons")
        design = (check_cohort(context, args, request, cell_type, contrast, adjust) if check_design
                  else {"status": "not-applicable", "coverage": None, "target": cell_type, "contrast": contrast})
        coverage = design["coverage"]
        if (request.task == "sample-detection" and coverage
                and coverage["complete_pairs"] and not coverage["detection_changes"]):
            design["issues"].append(NO_CHANGE)
        if not request.task:
            design["status"] = "unknown"
            design.pop("assessment", None)
            if args.check_design:
                design["issues"].append("尚未指定比较指标。目标群覆盖只能用于核对样本，不能替代占比或检出率的分母。")
        report = {"analysis_executed": False, "endpoint_unknown": request.endpoint_unknown or not request.task,
                  **design_result(design), "raw_counts_status": design.get("raw_counts_status", "not-applicable")}
        if "before_filter" in design:
            report["before_filter"] = design["before_filter"]
        if request.comparison and (request.raw_counts_status in {"missing", "conflict"}
                                   or ("before_filter" in design and inference_blocked(design))):
            report["design_status"] = "blocked"
        if args.check_design:
            print(json.dumps(report, ensure_ascii=False))
            return 0
        retrieval = search_library(args.goal, task, args.language, args.platform, 5 if args.limit is None else args.limit,
                                   verify_files=args.verify_files)
        if retrieval.get("gap_reason") == "out-of-scope":
            parser.error(retrieval["gap"])
        candidates = shortlist(retrieval, args.limit)
        content = render_plan(args.goal, context, candidates, task, args.language, args.platform,
                              request=request, design=design, retrieval=retrieval, figures=args.figures)
        target = write_plan(project, args.goal, content, args.output)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps({**report, "plan": str(target), "candidates": len(candidates), "retrieved": len(retrieval["candidates"]),
                      "resolved": retrieval["resolved"],
                      "index_scope": retrieval["index_scope"], "source_hints": retrieval["source_hints"],
                      "study_methods": retrieval["study_methods"]},
                     ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
