"""Rebuild the reviewed chapter 6 source-use ledger, without touching raw sources.

The point specifications are editorial decisions, not automated content coverage.
Hashes identify the exact local source fragment. No source prose is republished.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / "references/teaching_coverage"
BODY = "book/chapters/06-normalization-feature-selection/正文.md"
REGISTRY = ROOT / "materials/markdown/workbuddy_sc00_2026/source_manifest.jsonl"


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def build():
    sources = {item["source_id"]: item for item in
               (json.loads(line) for line in REGISTRY.read_text(encoding="utf-8").splitlines())}
    specs = json.loads((DIRECTORY / "ch06_points.json").read_text(encoding="utf-8"))
    rows = []
    for position, spec in enumerate(specs, 1):
        if spec["source"] == "legacy-ch04":
            source = {"source_id": "legacy-ch04", "markdown_path":
                "book/chapters/04-scrna-core-workflow/正文.md", "source_role": "authored-legacy-chapter",
                "source_version": "d86e57c8ff095963a9fedfde2ebc744abba88a8b",
                "derived_from": [], "sha256": None, "source_url": None}
        else:
            source = sources[spec["source"]]
        path = ROOT / source["markdown_path"]
        content = path.read_text(encoding="utf-8")
        lines = content.splitlines()
        start, end = spec["lines"]
        end = len(lines) if end is None else end
        if not (1 <= start <= end <= len(lines)):
            raise ValueError(f"Invalid source range {spec['source']}:{start}-{end}")
        fragment = "\n".join(lines[start-1:end]) + "\n"
        row = {"coverage_id": f"ch06-{position:03d}", "chapter_id": "06",
            "knowledge_point": spec["point"], "teaching_question": spec["question"],
            "source_id": source["source_id"], "source_role": source["source_role"],
            "source_version": source["source_version"], "source_path": source["markdown_path"],
            "raw_source_sha256": source["sha256"],
            "source_file_sha256": sha256_bytes(path.read_bytes()),
            "source_fragment": {"line_start": start, "line_end": end,
                "sha256_utf8_lf": sha256_bytes(fragment.encode("utf-8"))},
            "derived_from": source["derived_from"], "source_url": source["source_url"],
            "body_path": BODY, "body_anchor": spec["anchor"], "adoption": spec["action"],
            "treatment_reason": spec["reason"], "figure_ids": spec.get("figures", []),
            "code_regions": spec.get("code", []), "exercise_ids": spec.get("exercises", []),
            "merged_into": spec.get("merged_into", []),
            "statement_review": "assistant checked against identified primary material; user review pending"
                if spec["action"] != "重复合并" else
                "identity/lineage checked; no systematic translation quality claim",
            "source_case_execution": spec.get("execution", "not-applicable"),
            "primary_evidence": source["source_role"] in
                ["original-english", "authored-legacy-chapter", "transcript-unreviewed"],
            "public_use": "authored explanation and selected own code/figures only",
            "date": "2026-10-03"}
        if spec.get("conflict"):
            row["conflict"] = spec["conflict"]
        if spec.get("verification_urls"):
            row["verification_urls"] = spec["verification_urls"]
        rows.append(row)
    ids = {row["coverage_id"] for row in rows}
    for row in rows:
        if any(target not in ids for target in row["merged_into"]):
            raise ValueError("Unknown merge target")
    (DIRECTORY / "ch06.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    used_paths = list(dict.fromkeys(row["source_path"] for row in rows))
    header = ["---", "title: 第6章逐知识点素材使用台账", "created: 2026-10-03",
        "type: maintenance", "status: needs_review", "topics: [normalization, feature-selection, teaching-coverage]",
        "source_files:"] + ["  - ../../" + path for path in used_paths]
    header += ["related: [../teaching_reviews/ch06_preflight.md]", "wiki_role: maintenance",
        f"source_count: {len(used_paths)}", "last_reviewed: 2026-10-03", "claims: []", "relations:",
        "  - type: applies_to", "    target: ../../" + BODY, "---", "",
        "# 第6章逐知识点素材使用台账", "",
        "本台账记录来源位置、教学问题及实际正文去向。JSONL为结构化记录，本文为阅读入口。"
        "源文件hash与片段hash分别记录，原始镜像不改写。章节内链接指向正文的稳定锚点。",
        "", "本轮处理范围为第6章直接相关的六篇原始英文方法章节、其六份译文身份与派生关系、"
        "旧教材4.4以及一段原始课程讨论和相应精修/摘要。译文用于身份关联，"
        "没有声称已经系统核对译文质量。388份材料仍是全书素材池，不以本章台账冒充全书验收。",
        "", "## 处理状态", ""]
    counts = Counter(row["adoption"] for row in rows)
    header += [f"- {action}：{count}项。" for action, count in counts.items()]
    header += ["", "必要背景和操作放入主文；推导与条件比较放入同章深读或来源专题。"
        "转录只恢复经验语境，方法陈述用原书和函数资料核对。"
        "R桥接的稠密转换、不同数据的缓存输出和AI摘要中的泛化说法均有具体处理记录。",
        "", "源码候选与运行状态分别保留。完整PBMC脚本的验证范围见"
        "[验证记录](../../examples/chapter06/validation.md)；来源专题未运行。"
        "采用位置已核对，教学充分性与专业人工审阅仍待反馈。",
        "", "## 逐点去向", "",
        "| ID / 知识点 | 来源位置与身份 | 教学问题 | 采用方式与正文 | 图表 / 代码 / 练习 | 处理理由 |",
        "|:---|:---|:---|:---|:---|:---|"]
    for row in rows:
        f = row["source_fragment"]
        href = "../../" + BODY + "#" + row["body_anchor"]
        assets = ", ".join(row["figure_ids"] + row["exercise_ids"])
        regions = ", ".join(x["path"] + ":" + x["region"] for x in row["code_regions"])
        source_location = f"{row['source_id']} L{f['line_start']}–{f['line_end']} ({row['source_role']})"
        values = [f"{row['coverage_id']} / {row['knowledge_point']}", source_location,
            row["teaching_question"], f"{row['adoption']} / [正文]({href})",
            assets + ("; " + regions if regions else ""), row["treatment_reason"]]
        header.append("| " + " | ".join(x.replace("|", "\\|").replace("\n", " ") for x in values) + " |")
    header += ["", "## 来源身份与版本", ""]
    for path in used_paths:
        row = next(r for r in rows if r["source_path"] == path)
        header += [f"- §{row['source_id']}§：§{path}§；{row['source_role']}；版本{row['source_version']}。"]
    header += ["", "## 检查方式与边界", "",
        "运行§python scripts/book/validate_teaching_coverage.py --local-sources§，"
        "检查锚点、文件、region、合并去向、源文件和片段hash。该检查只核对记录一致性，"
        "不能判断读者是否已经理解，也不能把转录提升为已验证方法证据。",
        ""]
    (DIRECTORY / "ch06.md").write_text("\n".join(header).replace("§", chr(96)), encoding="utf-8")
    print(json.dumps({"chapter": "06", "records": len(rows), "source_documents": len(used_paths),
                       "adoption": counts}, ensure_ascii=False))


if __name__ == "__main__":
    build()

