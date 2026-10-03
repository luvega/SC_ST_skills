"""Stage selected authored chapter 6 scripts and a compact validation record."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "outputs/teaching_rewrite/ch06"
SOURCE = ROOT / "examples/chapter06"
TARGET = ROOT / "book/assets/code/ch06"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stage():
    record = json.loads((RUN / "validation.json").read_text(encoding="utf-8"))
    commands = json.loads((RUN / "commands.json").read_text(encoding="utf-8"))
    if record["status"] != "passed" or len(commands) != 2 or any(c["exit_code"] != 0 for c in commands):
        raise ValueError("Successful independent runs and collection required")
    for case in record["cases"]:
        extension = "R" if case["case_id"].endswith("-r") else "py"
        if sha256(SOURCE / f"normalization.{extension}") != case["script_sha256"]:
            raise ValueError("Script changed since the recorded run; rerun before staging")
    compact = {"date": "2026-10-03", "status": "passed-fixed-input",
        "scope": record["scope"], "input": {"dataset": "10x PBMC3k v1 hg19",
            "files": record["cases"][0]["input_files"], "shape_cells_by_genes": [2700, 32738]},
        "output_shape_cells_by_genes": [2638, 13656],
        "cases": [{k: case[k] for k in ["case_id", "script_sha256", "environment",
            "parameters", "checks", "limitations", "completed_at"]} for case in record["cases"]],
        "comparison": record["comparison"],
        "r_warnings": record["cases"][0].get("warnings", []),
        "method_reviews": {
            "R LogNormalize / VST": "passed fixed-input numeric/object checks",
            "R scran": "passed final-object checks; API deprecation warnings retained",
            "R SCTransform": "executed with iteration/alternation and NaN fitting warnings; final residuals finite; convergence not established",
            "Python normalize_total / log1p / HVG": "passed fixed-input numeric/object checks",
            "Python analytic Pearson HVG": "passed finite-table and feature-count checks"},
        "commands": [{**c, "command": [arg.replace(str(ROOT), "<repository>").replace(
            ROOT.as_posix(), "<repository>") for arg in c["command"]]} for c in commands],
        "data_and_objects": "local only; not distributed",
        "teaching_review": "user accepted teaching standard 2026-10-03; scientific review and SCT convergence limits remain"}
    compact["python_runtime"] = json.loads((RUN / "python_runtime.json").read_text(encoding="utf-8"))
    validation = [
        "---", "title: 第6章固定PBMC实测记录", "created: 2026-10-03", "type: example-case",
        "status: complete", "topics: [validation, normalization, feature-selection]",
        "source_files: [normalization.R, normalization.py]", "related: [README.md]",
        "wiki_role: example", "source_count: 2", "last_reviewed: 2026-10-03",
        "claims: []", "relations: []", "---", "", "# 第6章固定PBMC实测记录", "",
        "2026-10-03，两份独立脚本退出码均为0，随后核对输入、当前脚本、对象/表格hash和两语言矩阵。"
        "下面是实际运行摘要；完整命令和结果在validation-record.json，完整对象及日志保留本地。",
        "", "## 输入", "", "10x PBMC3k v1/hg19：2700细胞、32738基因。QC条件为"
        "检测基因数>200且<2500、线粒体比例<5%，然后至少3细胞检出。", "",
        "| 输入文件 | SHA256 |", "|:---|:---|"]
    validation += ["| " + item["name"] + " | " + item["sha256"] + " |"
                   for item in compact["input"]["files"]]
    validation += ["", "## 数值结果", "", "QC后2638细胞、13656基因；ID顺序相同，原始counts最大差0，"
        "缩放后最大差2.27×10⁻¹³，自然log1p后最大差8.88×10⁻¹⁶。主路线各选2000个HVG，"
        "交集1508，Jaccard约0.605。算法分别为Seurat VST和Scanpy seurat分箱，名单不同不能直接判错。",
        "", "## 实际环境与脚本", ""]
    for case in compact["cases"]:
        validation += ["- " + case["case_id"] + "："
            + ", ".join(f"{k}={v}" for k, v in case["environment"].items())
            + "；脚本SHA256=" + case["script_sha256"] + "。"]
    validation += ["", "R还检查scran正因子、原始counts保留、SCT残差有限；"
        "Python还检查解析Pearson特征表。scran/scuttle有API弃用提示，S4Vectors提示构建于R 4.6.1；"
        "当前R为4.6.0。glmGamPoi未安装，SCT使用原生拟合。SCT拟合产生iteration/alternation limit"
        "及NaNs produced警告：最终残差有限，但模型收敛尚未确认，不把它标为拟合诊断通过。"
        "SciPy读取出现稀疏矩阵默认返回类型的DeprecationWarning，但读取与数值检查通过。",
        "", "## 结果范围", "", "通过状态仅适用于当前脚本、固定输入和参数。"
        "没有执行批次比较、DE、聚类优劣或生物学正确性的验证。来源专题Zeisel、Richard、416B、"
        "Segerstolpe、CellBench、scry和seurat_v3未运行。用户已认可讲解标准；专业人工审阅与SCT收敛限制仍保留。",
        ""]
    (SOURCE / "validation.md").write_text("\n".join(validation), encoding="utf-8")
    TARGET.mkdir(parents=True, exist_ok=True)
    definition = {"chapter_id": "06", "scope": "authored selected downloads", "files": []}
    for name, output in [("normalization.R", "normalization.R"), ("normalization.py", "normalization.py"),
                         ("README.md", "README.md"), ("validation.md", "validation-record.md")]:
        shutil.copyfile(SOURCE / name, TARGET / output)
        definition["files"].append({"source": (SOURCE / name).relative_to(ROOT).as_posix(),
            "target_name": output, "sha256": sha256(SOURCE / name)})
    (TARGET / "validation-record.json").write_text(
        json.dumps(compact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with zipfile.ZipFile(TARGET / "ch06_scripts.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for item in definition["files"]:
            archive.write(TARGET / item["target_name"], item["target_name"])
        archive.write(TARGET / "validation-record.json", "validation-record.json")
    (SOURCE / "publication_manifest.json").write_text(
        json.dumps(definition, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (TARGET / "download-manifest.json").write_text(
        json.dumps(definition, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"downloads": len(definition["files"]), "script_hashes_match_run": True}))


if __name__ == "__main__":
    stage()

