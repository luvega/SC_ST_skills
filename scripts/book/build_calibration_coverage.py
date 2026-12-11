"""Build point-level chapter 10/17 provenance from explicit editorial decisions.

This is a renderer for reviewed point specifications, not a source summarizer.
Raw materials stay unchanged. No automatic claim of complete source coverage.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / "references/teaching_coverage"
REGISTRY = ROOT / "materials/markdown/workbuddy_sc00_2026/source_manifest.jsonl"


def digest(value):
    return hashlib.sha256(value).hexdigest()


def build_rows(definition, sources, root=ROOT):
    chapter = definition["chapter_id"]
    lookup = {**sources, **definition.get("source_aliases", {})}
    rows = []
    for position, spec in enumerate(definition["points"], 1):
        source = lookup[spec["source"]]
        path = root / source["markdown_path"]
        lines = path.read_text(encoding="utf-8").splitlines()
        start, end = spec["lines"]
        end = len(lines) if end is None else end
        if not (1 <= start <= end <= len(lines)):
            raise ValueError(f"Invalid source range: {spec['source']}:{start}-{end}")
        row = {
            "coverage_id": f"ch{chapter}-{position:03d}", "chapter_id": chapter,
            "knowledge_point": spec["point"], "teaching_question": spec["question"],
            "source_id": spec["source"], "source_role": source["source_role"],
            "source_version": source["source_version"], "source_path": source["markdown_path"],
            "raw_source_sha256": source.get("sha256"),
            "source_file_sha256": digest(path.read_bytes()),
            "source_fragment": {"line_start": start, "line_end": end,
                "sha256_utf8_lf": digest(("\n".join(lines[start-1:end])+"\n").encode("utf-8"))},
            "derived_from": source.get("derived_from", []), "source_url": source.get("source_url"),
            "body_path": definition["body_path"], "body_anchor": spec["anchor"],
            "adoption": spec["action"], "treatment_reason": spec["reason"],
            "figure_ids": spec.get("figures", []), "exercise_ids": spec.get("exercises", []),
            "code_regions": spec.get("code", []), "related_code_ids": spec.get("code_ids", []),
            "merged_into": spec.get("merged_into", []),
            "statement_review": ("identity/lineage checked; translation quality not systematically reviewed"
                if spec["action"] == "重复合并" else
                "assistant checked fragment, claim and disposition; user teaching review pending"),
            "source_case_execution": spec.get("execution", "not-applicable"),
            "primary_evidence": source["source_role"] in ["original-english", "authored-legacy-chapter"],
            "public_use": "own explanation, selected code and independently attributed small assets",
            "date": "2026-10-03",
        }
        for key in ["conflict", "verification_urls"]:
            if key in spec: row[key] = spec[key]
        rows.append(row)
    known = {r["coverage_id"] for r in rows}
    for row in rows:
        if row["adoption"] == "重复合并" and not row["merged_into"]:
            raise ValueError("Merge decision requires a destination")
        if any(target not in known or target == row["coverage_id"] for target in row["merged_into"]):
            raise ValueError("Unknown or self-referencing merge destination")
    return rows


def render(definition, rows):
    chapter = definition["chapter_id"]
    paths = list(dict.fromkeys(row["source_path"] for row in rows))
    counts = Counter(r["adoption"] for r in rows)
    lines = ["---", f"title: 第{int(chapter)}章逐知识点素材使用台账", "created: 2026-10-03",
        "type: maintenance", "status: needs_review", "topics: [teaching-coverage, source-review]",
        "source_files:"] + ["  - ../../" + p for p in paths]
    lines += ["related: [../teaching_reviews/ch10_ch17_preflight.md]", "wiki_role: maintenance",
        f"source_count: {len(paths)}", "last_reviewed: 2026-10-03", "claims: []", "relations:",
        "  - type: applies_to", "    target: ../../"+definition["body_path"], "---", "",
        f"# 第{int(chapter)}章逐知识点素材使用台账", "", definition["scope"], "",
        "逐项记录来源片段、教学问题、实际采用位置、代码/图表/练习，以及合并或不采用的具体理由。"
        "片段hash核对位置与版本，不能判断读者是否理解。译文只记录身份与派生关系；"
        "没有把精修稿或AI摘要提升为已人工核对的原始专业证据。", "", "## 处理状态", ""]
    lines += [f"- {action}：{count}项。" for action, count in counts.items()]
    lines += ["", "已运行状态只适用于本章固定输入教学脚本；来源中的其他案例和专项未继承通过状态。"
        "388份材料是全书素材池，本台账没有声称完成全部素材的教学审阅。", "",
        "## 逐点去向", "",
        "| ID / 知识点 | 来源位置与身份 | 教学问题 | 采用方式与正文 | 图表 / 代码 / 练习 | 处理依据 |",
        "|:---|:---|:---|:---|:---|:---|"]
    for row in rows:
        span = row["source_fragment"]
        url = "../../"+definition["body_path"]+"#"+row["body_anchor"]
        values = [row["coverage_id"]+" / "+row["knowledge_point"],
            f"{row['source_id']} L{span['line_start']}–{span['line_end']} ({row['source_role']})",
            row["teaching_question"], f"{row['adoption']} / [正文]({url})",
            ", ".join(row["figure_ids"]+row["related_code_ids"]+row["exercise_ids"]),
            row["treatment_reason"]]
        lines.append("| "+" | ".join(v.replace("|", "\\|").replace("\n", " ") for v in values)+" |")
    lines += ["", "## 来源与版本", ""]
    for path in paths:
        row = next(r for r in rows if r["source_path"] == path)
        lines.append(f"- `{row['source_id']}`：`{path}`；{row['source_role']}；{row['source_version']}。")
    lines += ["", "## 核对入口", "",
        f"运行`python scripts/book/validate_teaching_coverage.py --ledger references/teaching_coverage/ch{chapter}.jsonl --local-sources`。"
        "检查正文锚点、图表、练习、合并去向及来源文件/片段hash。代码运行与图表生成另外见本章"
        f"[固定输入记录](../../examples/chapter{chapter}/validation.md)。教学充分性和专业人工复核待反馈。", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chapter", choices=["10", "17"], required=True)
    args = parser.parse_args()
    sources = {r["source_id"]: r for r in (json.loads(l) for l in REGISTRY.read_text(encoding="utf-8").splitlines())}
    definition = json.loads((DIRECTORY/f"ch{args.chapter}_points.json").read_text(encoding="utf-8"))
    rows = build_rows(definition, sources)
    (DIRECTORY/f"ch{args.chapter}.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows), encoding="utf-8", newline="\n")
    (DIRECTORY/f"ch{args.chapter}.md").write_text(render(definition, rows), encoding="utf-8", newline="\n")
    print(json.dumps({"chapter": args.chapter, "points": len(rows),
        "source_documents": len({r['source_path'] for r in rows}),
        "adoption": Counter(r["adoption"] for r in rows)}, ensure_ascii=False))


if __name__ == "__main__": main()
