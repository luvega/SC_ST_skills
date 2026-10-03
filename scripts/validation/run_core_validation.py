"""Run six fixed-data examples and verify cross-language input contracts.

This is an explicit runner, never called automatically by the SCST planning
skill. Without --execute it prints planned commands and makes no changes.
Use --collect to inspect already completed runs without rerunning analyses.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUTPUT=ROOT / "outputs/core_validation"
SCRIPTS={"pbmc":"pbmc3k", "kang":"kang_pseudobulk", "visium":"visium"}
IDS={"pbmc":"pbmc", "kang":"pseudobulk", "visium":"visium"}

def sha256(path):
    digest=hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""): digest.update(chunk)
    return digest.hexdigest()

def commands(dataset, python, rscript):
    result=[]
    for language, suffix, program in [("R","R",rscript),("Python","py",python)]:
        output=OUTPUT / f"{dataset}_{language.lower()}"
        script=ROOT / "examples/core" / f"{SCRIPTS[dataset]}.{suffix}"
        result.append({"case_id":f"scst-core-{IDS[dataset]}-{language.lower()}","dataset":dataset,"language":language,"script":script,"output":output,"command":[str(program),str(script),"--input",str(OUTPUT / "data" / dataset),"--output",str(output)]})
    return result

def execute_case(case):
    case["output"].mkdir(parents=True,exist_ok=True)
    log=OUTPUT / "logs" / f"{case['dataset']}_{case['language'].lower()}.log"
    log.parent.mkdir(parents=True,exist_ok=True)
    # Remove obsolete success record before execution; a failed rerun cannot pass.
    manifest=case["output"] / "validation_manifest.json"
    if manifest.exists(): manifest.unlink()
    environment=os.environ.copy()
    for key in ["LC_ALL","LC_COLLATE","LC_CTYPE","LC_MONETARY","LC_TIME"]: environment.pop(key,None)
    for key in ["OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","NUMBA_NUM_THREADS"]: environment[key]="2"
    print(f"Running {case['case_id']}",flush=True)
    with log.open("w",encoding="utf-8") as stream:
        result=subprocess.run(case["command"],cwd=ROOT,env=environment,stdout=stream,stderr=subprocess.STDOUT)
    if result.returncode!=0 or not manifest.exists():
        content={"case_id":case["case_id"],"language":case["language"],"status":"failed","exit_code":result.returncode,"failure":"See command log; no success asserted","log":str(log.relative_to(ROOT))}
    else:
        content=json.loads(manifest.read_text(encoding="utf-8"))
    helper=case["script"].parent / ("common.R" if case["language"]=="R" else "common.py")
    content.update({"command":case["command"],"script_path":str(case["script"].relative_to(ROOT)),"script_sha256":sha256(case["script"]),"helper_path":str(helper.relative_to(ROOT)),"helper_sha256":sha256(helper),"source_manifest_path":str((OUTPUT / "data" / case["dataset"] / "source_manifest.json").relative_to(ROOT))})
    source=ROOT / content["source_manifest_path"]
    if source.exists(): content["source_manifest_sha256"]=sha256(source)
    content["artifacts"]=[{"path":str(p.relative_to(ROOT)),"sha256":sha256(p),"bytes":p.stat().st_size} for p in sorted(case["output"].iterdir()) if p.is_file() and p.name!="validation_manifest.json"]
    manifest.write_text(json.dumps(content,indent=2,ensure_ascii=False),encoding="utf-8")
    return content

def validate_saved_case(case):
    manifest=case["output"] / "validation_manifest.json"
    if not manifest.exists(): return {"case_id":case["case_id"],"language":case["language"],"status":"failed","failure":"No completed validation manifest"}
    content=json.loads(manifest.read_text(encoding="utf-8"))
    if content.get("status")!="passed": return content
    checks=content.get("checks")
    if not isinstance(checks,dict) or not checks or any(value is not True for value in checks.values()):
        return {**content,"status":"failed","failure":"Completed checks missing or not all true"}
    if not content.get("script_sha256") or content["script_sha256"]!=sha256(case["script"]):
        return {**content,"status":"failed","failure":"Script changed or command provenance missing; rerun required"}
    helper=case["script"].parent / ("common.R" if case["language"]=="R" else "common.py")
    if not content.get("helper_sha256") or content["helper_sha256"]!=sha256(helper):
        return {**content,"status":"failed","failure":"Helper changed or command provenance missing; rerun required"}
    source=OUTPUT / "data" / case["dataset"] / "source_manifest.json"
    if not source.exists() or content.get("source_manifest_sha256")!=sha256(source):
        return {**content,"status":"failed","failure":"Source manifest changed or missing; rerun required"}
    source_content=json.loads(source.read_text(encoding="utf-8"))
    source_files=source_content.get("files",[])
    if not source_files: return {**content,"status":"failed","failure":"Source file checksums missing"}
    archive=source_content.get("archive")
    if archive and archive.get("path") and archive.get("sha256"): source_files=[*source_files,archive]
    for item in source_files:
        path=ROOT / item["path"]
        if not path.exists() or sha256(path)!=item.get("sha256"):
            return {**content,"status":"failed","failure":f"Source input changed or missing: {item['path']}"}
    artifacts=content.get("artifacts",[])
    if not artifacts: return {**content,"status":"failed","failure":"Output artifact checksums missing"}
    for item in artifacts:
        path=ROOT / item["path"]
        if not path.exists() or sha256(path)!=item.get("sha256"):
            return {**content,"status":"failed","failure":f"Output artifact changed or missing: {item['path']}"}
    return content

def compare_count_contract(left, right, prefix="input"):
    from scipy.io import mmread
    from scipy.sparse import csr_matrix
    import numpy as np
    left=Path(left);right=Path(right)
    for axis in ["genes","cells"]:
        a=(left / f"{prefix}_{axis}.tsv").read_text(encoding="utf-8").splitlines()
        b=(right / f"{prefix}_{axis}.tsv").read_text(encoding="utf-8").splitlines()
        if a!=b or len(set(a))!=len(a): raise ValueError(f"{axis} IDs differ or duplicate")
    a=csr_matrix(mmread(left / f"{prefix}_counts.mtx"));b=csr_matrix(mmread(right / f"{prefix}_counts.mtx"))
    if a.shape!=b.shape or (a!=b).nnz: raise ValueError("Raw count matrices differ")
    if not np.array_equal(a.data,np.round(a.data)): raise ValueError("Counts are not integers")
    return {"shape_genes_by_observations":list(a.shape),"total_counts":int(a.sum()),"all_entries_equal":True,"ids_equal":True}

def compare_dataset(dataset):
    import pandas as pd
    import numpy as np
    left=OUTPUT / f"{dataset}_r";right=OUTPUT / f"{dataset}_python"
    try:
        checks=compare_count_contract(left,right,"pseudobulk" if dataset=="kang" else "input")
        if dataset=="pbmc":
            a=pd.read_csv(left / "qc_all_cells.csv",index_col=0);b=pd.read_csv(right / "qc_all_cells.csv",index_col=0)
            if not a.index.equals(b.index) or not np.array_equal(a.nFeature_RNA,b.n_genes_by_counts) or not np.array_equal(a.nCount_RNA,b.total_counts) or not np.allclose(a["percent.mt"],b.pct_counts_mt): raise ValueError("PBMC QC metrics differ")
            if not np.array_equal(a.passes_QC,b.passes_QC): raise ValueError("PBMC QC flags differ")
            if "scDblFinder_score" not in b or not np.allclose(a.scDblFinder_score,b.scDblFinder_score) or not np.array_equal(a.scDblFinder_class,b.scDblFinder_class): raise ValueError("PBMC shared doublet audit flags differ")
            ma=pd.read_csv(left / "metadata.csv",index_col=0);mb=pd.read_csv(right / "metadata.csv",index_col=0)
            if not ma.index.equals(mb.index): raise ValueError("PBMC retained cell IDs differ")
            checks["qc_metrics_flags_and_retained_ids_identical"]=True
            checks["shared_doublet_audit_flags_identical"]=True
            checks["retained_cells"]=len(ma)
        if dataset=="kang":
            a=pd.read_csv(left / "design.csv",index_col=0,dtype={"replicate":str});b=pd.read_csv(right / "design.csv",index_col=0,dtype={"replicate":str})
            if not a.index.equals(b.index) or not a[["replicate","label","cell_type","n_cells"]].equals(b[["replicate","label","cell_type","n_cells"]]): raise ValueError("Paired design or cell counts differ")
            checks["eight_pairs_and_design_identical"]=True
            ra=pd.read_csv(left / "differential_expression.csv",index_col=0);rb=pd.read_csv(right / "differential_expression.csv",index_col=0)
            if not ra.index.equals(rb.index): raise ValueError("Modeled gene set differs")
            finite=np.isfinite(ra.log2FoldChange)&np.isfinite(rb.log2FoldChange)
            checks["log2fc_pearson"]=float(np.corrcoef(ra.log2FoldChange[finite],rb.log2FoldChange[finite])[0,1])
            checks["log2fc_median_absolute_difference"]=float(np.median(np.abs(ra.log2FoldChange[finite]-rb.log2FoldChange[finite])))
        if dataset=="visium":
            a=pd.read_csv(left / "coordinates.csv",index_col=0);b=pd.read_csv(right / "coordinates.csv",index_col=0)
            if not a.equals(b): raise ValueError("Coordinates or spot ID order differ")
            scales_r=json.loads((left / "scalefactors.json").read_text());scales_py=json.loads((right / "scalefactors.json").read_text())
            if scales_r.keys()!=scales_py.keys() or not all(np.isclose(scales_r[key],scales_py[key],rtol=1e-12,atol=1e-12) for key in scales_r): raise ValueError("Image scales differ")
            ma=pd.read_csv(left / "metadata.csv",index_col=0);mb=pd.read_csv(right / "metadata.csv",index_col=0)
            if not np.allclose(ma.total_counts,mb.total_counts) or not np.allclose(ma.pct_counts_mt,mb.pct_counts_mt): raise ValueError("Spatial QC differs")
            checks["coordinates_identical_scalefactors_qc_numerically_equivalent"]=True
            checks["scalefactor_serialization_tolerance"]="rtol=1e-12; atol=1e-12"
        return {"dataset":dataset,"status":"passed","checks":checks}
    except Exception as error:
        return {"dataset":dataset,"status":"failed","failure":str(error)}

def collect(cases, datasets):
    statuses=[validate_saved_case(case) for case in cases]
    comparisons=[compare_dataset(dataset) for dataset in datasets]
    result={"created_at":datetime.now(timezone.utc).isoformat(),"cases":statuses,"comparisons":comparisons,"all_passed":all(x["status"]=="passed" for x in statuses+comparisons),"scope":"Six fixed teaching examples; biological interpretation and other methods not validated"}
    OUTPUT.mkdir(parents=True,exist_ok=True)
    (OUTPUT / "summary.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--prepare",action="store_true")
    parser.add_argument("--collect",action="store_true")
    parser.add_argument("--dataset",choices=["all",*SCRIPTS],default="all")
    parser.add_argument("--python",type=Path,default=OUTPUT / "python/.venv/Scripts/python.exe")
    parser.add_argument("--rscript",default=shutil.which("Rscript") or "Rscript")
    args=parser.parse_args()
    datasets=list(SCRIPTS) if args.dataset=="all" else [args.dataset]
    cases=[case for name in datasets for case in commands(name,args.python,args.rscript)]
    if not args.execute and not args.collect:
        for case in cases: print(subprocess.list2cmdline(case["command"]))
        return
    if args.prepare:
        if not args.execute: parser.error("--prepare requires --execute")
        subprocess.run([str(args.python),str(ROOT / "scripts/validation/prepare_core_data.py"),"--dataset",args.dataset],cwd=ROOT,check=True)
    if args.execute:
        def run_pair(name):
            return [execute_case(case) for case in cases if case["dataset"]==name]
        with ThreadPoolExecutor(max_workers=3) as pool: list(pool.map(run_pair,datasets))
    result=collect(cases,datasets)
    for item in result["cases"]+result["comparisons"]: print(item.get("case_id",item.get("dataset")),item["status"])
    if not result["all_passed"]: raise SystemExit(1)

if __name__=="__main__":main()
