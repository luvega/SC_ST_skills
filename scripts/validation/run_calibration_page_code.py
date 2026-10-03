"""Execute the displayed fixed-input teaching blocks in fresh R/Python sessions.

Source-only topic blocks are excluded by their actual validation_status. This
runner verifies continuity of variables and equality to the maintained routes.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
CHAPTERS = {"10":"10-pseudobulk-differential-expression", "17":"17-spatial-qc-geometry"}
BASE = ROOT / "outputs/teaching_rewrite"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def selected_blocks(text, language):
    blocks = []
    for lang, code in re.findall(r"(?ms)^```([^\n]+)\n(.*?)^```\s*$", text):
        if lang.strip().lower() != language: continue
        if re.search(r"(?m)^# validation_status: smoke-tested-fixed-input\s*$", code):
            blocks.append(code)
    if not blocks: raise ValueError("No fixed-input blocks found")
    return blocks


def prepare(chapter, language, python, rscript):
    body = ROOT/f"book/chapters/{CHAPTERS[chapter]}/正文.md"
    blocks = selected_blocks(body.read_text(encoding="utf-8"),language)
    extension = "R" if language=="r" else "py"
    script = BASE/f"ch{chapter}/displayed_route.{extension}"
    prefix = ('.libPaths(c("'+(ROOT/"environments/core-r/renv/library/windows/R-4.6/x86_64-w64-mingw32").as_posix()+'", .Library))\n'
              if language=="r" else 'import matplotlib\nmatplotlib.use("Agg")\n')
    script.write_text(prefix+"\n\n".join(blocks),encoding="utf-8",newline="\n")
    command = [rscript,"--vanilla",str(script)] if language=="r" else [python,str(script)]
    return {"chapter":chapter,"language":language,"script":script,"body":body,
            "blocks":len(blocks),"command":command}


def execute(case):
    env={k:v for k,v in os.environ.items() if not k.startswith("LC_")}
    env.update(PYTHONUTF8="1",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
    # R and Python share a stem; retain the language extension in each log name.
    log=case["script"].with_name(case["script"].name+".log")
    with log.open("w",encoding="utf-8") as stream:
        result=subprocess.run(case["command"],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
    case["exit_code"]=result.returncode
    case["log"]=log
    print(f"Displayed chapter {case['chapter']} {case['language']}: {case['blocks']} blocks, exit {result.returncode}",flush=True)
    return case


def collect(cases):
    import numpy as np
    import pandas as pd
    for chapter in CHAPTERS:
        selected=[c for c in cases if c["chapter"]==chapter]
        if any(c["exit_code"]!=0 for c in selected):raise ValueError("Displayed route failed; inspect saved log")
        checks={}
        for case in selected:
            language="r" if case["language"]=="r" else "python"
            displayed=BASE/f"ch{chapter}/manual_{language}"
            maintained=BASE/f"ch{chapter}/{language}"
            if chapter=="10":
                a,b=[pd.read_csv(p/"differential_expression.csv",index_col=0) for p in [displayed,maintained]]
                assert a.index.equals(b.index)
                assert np.allclose(a.log2FoldChange,b.log2FoldChange,rtol=1e-6,atol=1e-6)
                assert np.allclose(a.padj,b.padj,rtol=1e-6,atol=1e-12)
                checks[language]={"same_tested_gene_ids":True,"lfc_tolerance":"1e-6","padj_tolerance":"rtol 1e-6, atol 1e-12"}
            else:
                a,b=[pd.read_csv(p/"metadata.csv",index_col=0) for p in [displayed,maintained]]
                assert a.index.equals(b.index)
                for column in ["total_counts","n_genes_by_counts","pct_counts_mt"]:
                    assert np.allclose(a[column],b[column])
                a,b=[pd.read_csv(p/"coordinates.csv",index_col=0) for p in [displayed,maintained]]
                assert a.equals(b)
                checks[language]={"same_spot_ids":True,"coordinates_identical":True,"qc_metrics_agree":True}
        result={"status":"passed","completed_at":datetime.now(timezone.utc).isoformat(),
            "body_path":selected[0]["body"].relative_to(ROOT).as_posix(),"body_sha256":sha(selected[0]["body"]),
            "cases":[{"language":c["language"],"blocks":c["blocks"],"exit_code":c["exit_code"],
                      "command":c["command"],"cwd":str(ROOT),
                      "script_path":c["script"].relative_to(ROOT).as_posix(),
                      "log_path":c["log"].relative_to(ROOT).as_posix(),
                      "extracted_script_sha256":sha(c["script"]),"log_sha256":sha(c["log"])} for c in selected],
            "comparison_to_maintained_route":checks,
            "scope":"all displayed smoke-tested-fixed-input blocks in each language run sequentially; source topic blocks not executed"}
        (BASE/f"ch{chapter}/page_code_validation.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
        print(f"Displayed chapter {chapter}: results agree with maintained fixed-input routes",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--python",default=str(ROOT/"outputs/core_validation/python/.venv/Scripts/python.exe"))
    parser.add_argument("--rscript",default="C:/Program Files/R/R-4.6.0/bin/Rscript.exe")
    args=parser.parse_args()
    cases=[prepare(ch,lang,args.python,args.rscript) for ch in CHAPTERS for lang in ["r","python"]]
    if not args.execute:
        for case in cases:print(subprocess.list2cmdline(case["command"]))
        return
    with ThreadPoolExecutor(max_workers=2) as pool:completed=list(pool.map(execute,cases))
    collect(completed)


if __name__=="__main__":main()
