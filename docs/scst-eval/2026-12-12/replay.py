"""Run SCST's CLI against small synthetic projects. No model or scientific execution."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
parser.add_argument("--out", type=Path, required=True, help="New run directory (must not exist)")
args = parser.parse_args()
root, out = args.root.resolve(), args.out.resolve()
index_dir = root / "materials/markdown/code_library"
index = index_dir / "code_units.jsonl"
if not index.exists():
    index = index_dir / "public_code_units.jsonl"
if not index.is_file() or not (root / "scripts/create_analysis_plan.py").is_file():
    parser.error("Specify an SCST checkout with --root")
out.mkdir(parents=True, exist_ok=False)
keys = "unit_id source_version source_path source_origins content_hash validation_manifest".split()
rows = [json.loads(line) for line in index.read_bytes().splitlines() if line.strip()]
for name in ("scst_teaching_cases.json", "spatial/cases.json"):
    rows.extend(json.loads((root / "examples" / name).read_bytes()))
if len(rows) != len({row["unit_id"] for row in rows}):
    raise ValueError("Duplicate unit_id")
fixed = sorted([[row.get(k) for k in keys] for row in rows])
fingerprint = hashlib.sha256(json.dumps(fixed, sort_keys=True).encode()).hexdigest()
expected_origin = {
    "public_code_units.jsonl": "b42ff5b8fc712e94e1b939cdf65df9203e4d099032ced8e9161e56307c024a20",
    "code_units.jsonl": "e73bf01c3c302b1f05a7dbf5989001ac92f86a1bcf4e99f4851d185e1431b5a0",
}
if fingerprint != expected_origin[index.name]:
    raise ValueError(f"Review changes to the frozen corpus before comparison: {index.name} {fingerprint}")
results = {}
summary = {"index": index.name, "ids": len(rows), "provenance_sha256": fingerprint, "results": results}
del rows, fixed


def record(key, passed, details):
    verdict = "review" if passed is None else "pass" if passed else "fail"
    results[key] = {"verdict": verdict, "observed": details}
    print(key, verdict, details, flush=True)


def call(key, program, *opts, library=root, files=None, reject=False):
    folder = out / key
    project = folder / "研究项目"
    project.mkdir(parents=True)
    for name, body in (files or {}).items():
        (project / name).write_text(body, encoding="utf-8")
    cmd = [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(library / "scripts" / program), *opts]
    before = {p: p.read_bytes() for p in project.iterdir()}
    (folder / "command.json").write_text(json.dumps(cmd, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run(cmd, cwd=project, capture_output=True, timeout=180)
    (folder / "stderr.txt").write_bytes(r.stderr)
    (folder / "stdout.json").write_bytes(r.stdout)
    if any(not p.exists() or p.read_bytes() != data for p, data in before.items()):
        raise RuntimeError(f"{key}: input changed")
    created = {p for p in project.rglob("*") if p.is_file()} - before.keys()
    if reject:
        error = r.stderr.decode("utf-8", errors="replace").strip().splitlines()
        reason = error[-1] if error else ""
        ok = r.returncode == 2 and reject in reason and not created and not (folder / "outside.md").exists()
        return ok, [r.returncode, reason]
    r.check_returncode()
    data = json.loads(r.stdout)
    if program == "query_code_library.py":
        if created or data["count"] != len(data["candidates"]) or data["count"] > 5:
            raise RuntimeError(f"{key}: unexpected write or candidate count")
        return data
    path = Path(data["plan"]).resolve()
    if data["analysis_executed"] is not False or path.parent != project / "docs/analysis_plans" or created != {path}:
        raise RuntimeError(f"{key}: unexpected execution or output location")
    return data


def query(key, text, *opts, library=root):
    return call(key, "query_code_library.py", "--query", text, "--json", *opts, library=library)


def plan(key, goal, *opts, **kw):
    return call(key, "create_analysis_plan.py", "--goal", goal, *opts, **kw)


py = ("--language", "Python")
r = ("--language", "R")
paired = "同一供体配对比较治疗前后 T 细胞"
xenium = "我用的是 Xenium，不是 CosMx，找空间 QC 的代码"
bins = "Visium HD 8 µm bin 的空间 QC"
whole = "H&E TLS 整片检测和成熟分期"
for key, text, opts, expected in [
    ("Q01", paired + "比例变化", r, "composition"),
    ("Q02", paired + "丰度变化", r, "composition"),
    ("Q03", paired + "差异表达", r, "pseudobulk"),
    ("Q04", xenium, py, "Xenium"),
    ("Q05", xenium, (*py, "--platform", "Xenium"), "Xenium"),
    ("Q06", bins + "，未做细胞分割", py, "bin"),
    ("Q07", bins, py, "bin"),
    ("Q08", "用 Python 做 PBMC 质控", (), "python"),
    ("Q09", "用 Python 做 PBMC 质控", py, "python"),
    ("Q10", "PBMC 去双细胞", py, None),
    ("Q11", "PBMC 质控", py, None),
    ("Q12", whole, (*py, "--verify-files"), "whole"),
    ("Q13", "已有整片 H&E TLS 分期表按切片汇总", r, "table"),
    ("Q14", "H&E TLS 检测和成熟分期", py, "local"),
    ("Q15", "scst-ch06-normalization-r", r, "exact"),
    ("Q16", "scst-ch06-normalization-r", py, "gap"),
    ("Q17", "CAF 空间邻域", py, "liu2025-caf-spatial"),
    ("Q18", "scTME 标签迁移", r, "januszyk2026-sctme"),
    ("Q19", "单细胞怎么处理比较好", (), None),
    ("Q20", "帮我把产品文案翻成英文", (), None),
    ("Q21", "Visium HD 整片拼接", py, "stitch"),
    ("Q22", "CosMx 空间质控", py, "CosMx"),
    ("Q23", "RNA velocity", py, None),
]:
    reply = query(key, text, *opts)
    route, hits, cards = reply["resolved"], reply["candidates"], reply["study_methods"]
    names = [c["unit_id"] for c in hits]
    if expected is None:
        ok = None
    elif expected in ("composition", "pseudobulk"):
        ok = route["task"] == expected
    elif expected in ("Xenium", "CosMx"):
        ok = route["platforms"] == [expected] and names[:1] == [f"scst-spatial-{expected.lower()}-qc-python"]
    elif expected == "bin":
        ok = (route["task"] == "spatial-qc" and route["observation_unit"] == "bin"
              and not any("segmentation" in n or "nuclei" in n for n in names)
              and bool(hits or reply["source_hints"]))
    elif expected == "python":
        ok = bool(hits) and all(c["language"] == "python" for c in hits)
    elif expected == "whole":
        ok = names == ["scst-spatial-tls-he-whole-python"] and hits[0]["historical_validation_status"] == "smoke-tested-fixed-input"
        if reply["index_scope"] == "public-metadata":
            ok = ok and hits[0]["evidence_status"] == "historical-only"
    elif expected == "table":
        ok = route["task"] == "tls-table" and any(a["reference"].endswith("tls_maturation_by_section.R")
                                                   for c in cards for a in c["adaptations"])
    elif expected == "local":
        ok = sorted(names) == ["scst-spatial-tls-he-classify-python", "scst-spatial-tls-he-detect-python"]
    elif expected == "exact":
        ok = names == [text] and hits[0]["candidate_form"] == "standalone-script"
    elif expected == "gap":
        ok = not hits and bool(reply.get("gap_reason"))
    elif expected == "stitch":
        ok = names[:1] == ["scst-spatial-visium-hd-whole-stitch-python"]
    else:
        ok = expected in [c["id"] for c in cards]
    record(key, ok, [route, names, reply.get("gap_reason"), [c["id"] for c in cards]])


def samples(batches, donors=("D1", "D2", "D3", "D4")):
    return "donor,condition,sample_id,cell_type,batch\n" + "".join(
        f"{donors[i]},{cond},S{i+1}{j},Mono,{pair[j]}\n"
        for i, pair in enumerate(batches) for j, cond in enumerate(("ctrl", "stim")))


goal = "估计 Mono 细胞的 stim 相对 ctrl 差异，按供体配对并校正批次"
opts = ("--task", "pseudobulk", "--target-cell-type", "Mono", "--contrast", "ctrl", "stim", "--limit", "1")
tech = {"README.md": "subject 是患者，replicate 是同一患者同一条件的技术重复。仅一位患者。",
        "samples.csv": "subject,replicate,condition,sample_id,cell_type,batch\n" +
        "".join(f"S1,{i},{c},L{i}_{c},Mono,X\n" for c in ("ctrl", "stim") for i in (1, 2))}
missing = {"README.md": "供体 ID 中的 NA 表示缺失。", "samples.csv": samples(["XX", "XX"], ["D1", "NA"])}
full = samples(["XY", "YZ", "XY", "ZY"])
many = {"README.md": "只使用 zz_samples_final.csv，00_samples_old.csv 作废。",
        "00_samples_old.csv": full, "zz_samples_final.csv": samples(["XX"]),
        **{f"0{i}_sample_notes.csv": "sample_id\nA\n" for i in range(1, 4)}}
for key, files, extra, expected in [
    ("D01", tech, (), "hold"),
    ("D02", tech, ("--donor-col", "subject"), ("blocked", 1)),
    ("D03", missing, (), "hold"),
    ("D04", {"samples.csv": samples(["XX", "XX"], ["D1", ""])}, (), ("unknown", 1)),
    ("D05", many, (), "hold"),
    ("D06", many, ("--metadata", "zz_samples_final.csv"), ("blocked", 1)),
    ("D07", {"samples.csv": samples(["XY", "YZ", "XY", "YZ"])}, (), None),
    ("D08", {"samples.csv": full}, (), None),
    ("D09", {"samples.csv": samples(["XY"] * 4)}, (), ("blocked", 4)),
    ("D10", {}, (), ("unknown", None)),
    ("D11", {"samples.csv": samples(["XX", "XX", "XX"])}, (), ("paired", 3)),
    ("D12", {"samples.csv": "donor,condition,sample_id,cell_type,batch\n"}, (), ("blocked", 0)),
]:
    data = plan(key, goal, *opts, *extra, files=files)
    cov = data["design_coverage"] or {}
    state, pairs = data["design_status"], cov.get("complete_pairs")
    ok = None if expected is None else (state, pairs) == expected
    if expected == "hold":
        ok = state in ("unknown", "blocked") and pairs in (None, 1)
    record(key, ok, [state, pairs, Path(cov["metadata_path"]).name if cov else None])

for key, text, extra in [
    ("P01", whole, r), ("P02", whole, (*py, "--platform", "Visium HD")),
    ("P03", whole, py), ("P04", paired + "比例变化", r), ("P05", "单细胞注释", r),
    ("P06", "只有归一化表达，没有 spliced 和 unspliced，想做 RNA velocity", py),
    ("P07", "只有 FASTQ，怎么得到计数矩阵并交给后续单细胞分析", ()),
]:
    data = plan(key, text, *extra)
    record(key, None, [data["candidates"], data["design_status"], Path(data["plan"]).name])
for key, extra, files, reason in [
    ("P08", ("--contrast", "ctrl", "ctrl"), {}, "distinct"),
    ("P09", ("--metadata", "absent.tsv"), {}, "absent.tsv"),
    ("P10", ("--output", "../outside.md"), {}, "inside"),
    ("P11", ("--metadata", "samples.csv"), {"samples.csv": "donor,donor,condition\nA,B,ctrl\n"}, "duplicate"),
]:
    record(key, *plan(key, "pseudobulk", *extra, files=files, reject=reason))

with TemporaryDirectory(dir=out) as scratch:
    lib = Path(scratch)
    for pattern in ("scst/references/study*", "examples/studies/*", "examples/spatial/cases.json",
                    "materials/markdown/code_library/public_code_units.jsonl"):
        for source in root.glob(pattern):
            if source.is_file():
                target = lib / source.relative_to(root)
                target.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(source, target)
    script = lib / "examples/studies/tls_maturation_by_section.R"
    original = script.read_bytes()
    history = script.with_name("tls-maturation-validation.json")
    saved = history.read_bytes()
    checksum = json.loads(saved)["adapter_sha256_utf8_lf"]
    if hashlib.sha256(script.read_text(encoding="utf8").encode()).hexdigest() != checksum:
        raise ValueError("Baseline R script does not match its historical record")
    for key in ("E01", "E02", "E03", "E04", "E05"):
        if key == "E02":
            changed = original.replace(b'"Location"', b'"LocationX"')
            if changed == original:
                raise ValueError("Mutation did not change input requirements")
            script.write_bytes(changed)
        if key == "E03":
            script.write_bytes(original)
            history.unlink()
        if key == "E04":
            history.write_bytes(saved)
        if key == "E05":
            script.with_name("tls_he_classify.py").write_bytes(b"raise ValueError()\n")
        if key in {"E01", "E02", "E03"}:
            reply = query(key, "已有 TLS 分期表按切片汇总", *r, "--verify-files", "--root", str(lib))
            item = next(a for c in reply["study_methods"] for a in c["adaptations"]
                        if a["reference"] == script.relative_to(lib).as_posix())
            if key == "E01":
                ok = (item["validation_record"] == history.relative_to(lib).as_posix()
                      and "smoke-tested-fixed-input" in (item["validation_status"], item.get("historical_validation_status")))
            else:
                ok = (item["validation_status"] != "smoke-tested-fixed-input"
                      and item.get("evidence_status") in {"changed", "missing", "invalid"})
        else:
            reply = query(key, whole, *py, "--verify-files", "--root", str(lib))
            item, = reply["candidates"]
            ok = (item.get("evidence_status") == "historical-only" if key == "E04"
                  else item.get("historical_validation_status") == "historical-evidence-unverified")
        record(key, ok, [item["validation_status"], item.get("evidence_status"), item.get("historical_validation_status")])

counts = {v: sum(row["verdict"] == v for row in results.values()) for v in ("pass", "fail", "review")}
summary["counts"] = counts
(out / "results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8")
print(counts)
sys.exit(1 if counts["fail"] else 0)
