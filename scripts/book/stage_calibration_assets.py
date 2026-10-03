"""Publish only selected authored chapter 10/17 scripts and small run records."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CASES = {"10": ("kang", "kang_pseudobulk", "Kang八供体配对pseudobulk"),
         "17": ("visium", "visium", "乳腺Visium空间QC与几何信息")}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative_commands(command):
    return {**command, "command": [arg.replace(str(ROOT), "<repository>").replace(
        ROOT.as_posix(), "<repository>") for arg in command["command"]]}


def stage(chapter):
    dataset, stem, title = CASES[chapter]
    source = ROOT / f"examples/chapter{chapter}"
    target = ROOT / f"book/assets/code/ch{chapter}"
    run = ROOT / f"outputs/teaching_rewrite/ch{chapter}"
    record = json.loads((run/"validation.json").read_text(encoding="utf-8"))
    if record["status"] != "passed" or len(record["cases"]) != 2:
        raise ValueError("Two completed fixed-input runs required")
    compact_cases = []
    for case in record["cases"]:
        extension = "R" if case["language"] == "R" else "py"
        command = case["command"]
        if command["exit_code"] != 0:
            raise ValueError("Failed case")
        if sha(source/f"{stem}.{extension}") != command["script_sha256"] or sha(
            source/f"common.{extension}") != command["helper_sha256"]:
            raise ValueError("Maintained code changed after the run; rerun before publication")
        for artifact in case["artifacts"]:
            if sha(run/("r" if extension=="R" else "python")/artifact["file"]) != artifact["sha256"]:
                raise ValueError("Recorded run output changed")
        compact_cases.append({k:v for k,v in case.items() if k != "command"} |
                             {"command": relative_commands(command)})
    dataset_manifest = json.loads((ROOT/f"outputs/core_validation/data/{dataset}/source_manifest.json").read_text(encoding="utf-8"))
    dataset_summary = {k:dataset_manifest[k] for k in
                       ["source", "reference", "geo", "key", "artifact_uid", "artifact_hash", "retrieved_at", "license"]
                       if k in dataset_manifest}
    compact = {"chapter_id": chapter, "status": "passed-fixed-input", "date": "2026-10-03",
        "scope": record["scope"], "data_source": dataset_summary,
        "input_files": record["input_files"], "cases": compact_cases, "comparison": record["comparison"],
        "large_data_and_objects": "local only; no source bundle or analysis objects distributed",
        "teaching_review": "chapter6 standard accepted by user; chapter10/17 content review pending"}
    page = run/"page_code_validation.json"
    if page.exists():
        proof = json.loads(page.read_text(encoding="utf-8"))
        if proof["status"] != "passed": raise ValueError("Page-code route failed")
        body = ROOT / proof["body_path"]
        if sha(body) != proof["body_sha256"]: raise ValueError("Page changed since inline-code run")
        for case in proof["cases"]:
            if sha(ROOT/case["script_path"]) != case["extracted_script_sha256"] or sha(
                    ROOT/case["log_path"]) != case["log_sha256"]:
                raise ValueError("Recorded displayed code or language log changed")
        compact["inline_code_validation"] = {**proof, "cases": [
            relative_commands(case) | {"cwd": "<repository>"} for case in proof["cases"]]}
    c = record["comparison"]
    result = (f"原始聚合矩阵{c['shape_genes_by_observations'][0]}×16，全部8供体ctrl/stim配对；"
              f"counts总量{c['total_counts']}、逐元素最大差0。模型矩阵秩{c['rank']}，残差维度{c['residual_dimension']}；"
              f"同一{c['modeled_genes']}基因拟合，log2FC相关{c['log2fc_pearson']:.9f}、绝对差中位数"
              f"{c['log2fc_median_absolute_difference']:.6f}。padj<0.05时R/Python分别为"
              f"{c['significant_genes'][0]}/{c['significant_genes'][1]}。"
              if chapter=="10" else
              f"{c['shape_genes_by_observations'][1]} spots×{c['shape_genes_by_observations'][0]} features，"
              f"总计数{c['total_counts']}，ID和原始counts逐元素一致，最大差0。坐标一致、QC数值一致；"
              f"图像尺寸{c['image_size_xy']}，scalefactors核对容限{c['scalefactors_tolerance']}。")
    lines = ["---", f"title: 第{int(chapter)}章固定输入实测记录", "created: 2026-10-03",
        "type: example-case", "status: complete", f"topics: [{dataset}, validation, R, Python]",
        f"source_files: [{stem}.R, {stem}.py, common.R, common.py]", "related: [README.md]",
        "wiki_role: example", "source_count: 4", "last_reviewed: 2026-10-03", "claims: []",
        "relations: []", "---", "", f"# 第{int(chapter)}章固定输入实测记录", "",
        "两份独立维护脚本退出码0，随后核对当前脚本/helper字节、运行产物hash与跨语言数值契约。"
        "验证范围仅为固定输入及所列参数；完整日志和对象保持本地。", "",
        "## 数值结果", "", result, "", "## 输入身份与校验值", "",
        f"来源：{dataset_summary['source']}。数据取得时间：{dataset_summary['retrieved_at']}。",
        "", "| 输入 | SHA256 |", "|:---|:---|"]
    lines += [f"| {x['path']} | {x['sha256']} |" for x in record["input_files"]]
    lines += ["", "## 实际环境与参数", ""]
    for case in compact_cases:
        lines += [f"- {case['case_id']}："+", ".join(f"{k}={v}" for k,v in case["environment"].items())+"。",
            "  参数：`"+json.dumps(case["parameters"],ensure_ascii=False)+"`。",
            "  维护源SHA256：`"+case["command"]["script_sha256"]+"`；helper SHA256：`"+case["command"]["helper_sha256"]+"`。"]
    lines += ["", "## 警告与解释限制", "",
        "R保留S4Vectors构建于R 4.6.1的提示，运行版本为4.6.0。SciPy读取MatrixMarket的返回类型"
        "出现DeprecationWarning；退出、读入与数值核对通过。警告和完整session/日志hash见JSON，"
        "不隐藏版本差异。",
        "", ("两实现效应高度一致，但标准误、离散度、过滤/异常处理与优化可能使FDR名单不同。"
              "本轮未逐项隔离这些实现差异的贡献，没有判定某个实现更正确。未运行效应收缩、"
              "OSCA嵌合小鼠/Zeisel专题或其他细胞类型。"
              if chapter=="10" else
              "本轮没有自动删spot，没有验证registration、Visium HD、分割、Xenium/CosMx、"
              "SpotSweeper、hangnail或SpaceTrooper评分。QC图不能证明病理标签或空间因果关系。"),
        "", "页面分步代码的运行记录另见validation-record.json的inline_code_validation；"
        "来源专题保持未运行。教材语言与知识覆盖审查不替代读者反馈或专业人工审阅。", ""]
    (source/"validation.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
    target.mkdir(parents=True,exist_ok=True)
    definition = {"chapter_id": chapter, "scope": "selected original teaching downloads", "files": []}
    for name, output in [(f"{stem}.R",f"{stem}.R"),(f"{stem}.py",f"{stem}.py"),
                         ("common.R","common.R"),("common.py","common.py"),
                         ("README.md","README.md"),("validation.md","validation-record.md")]:
        shutil.copyfile(source/name,target/output)
        definition["files"].append({"source":(source/name).relative_to(ROOT).as_posix(),
            "target_name":output,"sha256":sha(source/name)})
    (target/"validation-record.json").write_text(json.dumps(compact,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
    with zipfile.ZipFile(target/f"ch{chapter}_scripts.zip","w",zipfile.ZIP_DEFLATED) as z:
        for item in definition["files"]: z.write(target/item["target_name"],item["target_name"])
        z.write(target/"validation-record.json","validation-record.json")
    for p in [source/"publication_manifest.json",target/"download-manifest.json"]:
        p.write_text(json.dumps(definition,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(f"chapter {chapter}: 6 selected files; maintained/run/download hashes match")


if __name__ == "__main__":
    for chapter in CASES: stage(chapter)
