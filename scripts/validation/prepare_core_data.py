"""Download fixed public teaching inputs; never edits the immutable source layer.

OSTA.data itself downloads its OSF directory and makes a local ZIP. Here the same
directory is fetched through the public OSF API, with each upstream hash checked.
No results or synthetic data are substituted for unavailable source files.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tarfile
import urllib.request
import zipfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "outputs/core_validation/data"

def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def download(url, dest, expected=None):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() or (expected and sha256(dest) != expected):
        print(f"Downloading {url} -> {dest.name}", flush=True)
        partial = dest.with_suffix(dest.suffix + ".part")
        request = urllib.request.Request(url, headers={"User-Agent": "SCST-core-validation/1.0"})
        with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as out:
            shutil.copyfileobj(response, out)
        if expected and sha256(partial) != expected:
            raise ValueError(f"Upstream checksum mismatch: {dest.name}")
        partial.replace(dest)
    return {"url": url, "path": str(dest.relative_to(ROOT)), "sha256": sha256(dest), "bytes": dest.stat().st_size}

def write_manifest(dataset, details):
    details["retrieved_at"] = datetime.now(timezone.utc).isoformat()
    details["dataset"] = dataset
    (DATA / dataset).mkdir(parents=True, exist_ok=True)
    (DATA / dataset / "source_manifest.json").write_text(json.dumps(details, indent=2, ensure_ascii=False), encoding="utf-8")

def prepare_pbmc():
    folder = DATA / "pbmc"
    url = "https://cf.10xgenomics.com/samples/cell-exp/1.1.0/pbmc3k/pbmc3k_filtered_gene_bc_matrices.tar.gz"
    record = download(url, folder / "pbmc3k_filtered_gene_bc_matrices.tar.gz", "847d6ebd9a1ec9a768f2be7e40ca42cbfe75ebeb6d76a4c24167041699dc28b5")
    with tarfile.open(folder / "pbmc3k_filtered_gene_bc_matrices.tar.gz") as archive:
        archive.extractall(folder, filter="data")
    files = [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p)} for p in sorted((folder / "filtered_gene_bc_matrices/hg19").iterdir()) if p.is_file()]
    write_manifest("pbmc", {"source": "10x Genomics PBMC 3k v1", "reference": "https://scanpy.scverse.org/en/stable/tutorials/experimental/pearson_residuals.html", "license": "See original 10x dataset terms; data stay local", "archive": record, "files": files})

def osf_json(url):
    with urllib.request.urlopen(url, timeout=120) as response:
        return json.load(response)

def prepare_visium():
    folder = DATA / "visium" / "Visium_HumanBreast_Janesick"
    records = []
    def recurse(file_id, target):
        listing = osf_json(f"https://api.osf.io/v2/nodes/5n4q3/files/osfstorage/{file_id}/?page[size]=100")
        while True:
            for item in listing["data"]:
                attrs = item["attributes"]
                if attrs["kind"] == "folder":
                    recurse(item["id"], target / attrs["name"])
                else:
                    expected = attrs.get("extra", {}).get("hashes", {}).get("sha256")
                    record = download(item["links"]["download"], target / attrs["name"], expected)
                    record.update({"osf_file_id": item["id"], "upstream_sha256": expected, "version": attrs.get("current_version")})
                    records.append(record)
            if not listing["links"].get("next"):
                break
            listing = osf_json(listing["links"]["next"])
    recurse("678a6a63f098ca4bdc9006bb", folder)
    archive = folder.parent / "Visium_HumanBreast_Janesick.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(folder))
    write_manifest("visium", {"source": "OSTA.data OSF directory Visium_HumanBreast_Janesick", "reference": "https://bioconductor.org/packages/OSTA.data", "geo": "GSM7782699", "node": "https://osf.io/5n4q3", "retrieval_method": "Same OSF files as OSTA.data_load; downloaded recursively, locally zipped", "license": (folder / "LICENSE.txt").read_text(encoding="utf-8"), "archive": {"path": str(archive.relative_to(ROOT)), "sha256": sha256(archive)}, "files": records})

def prepare_kang():
    os.environ.setdefault("LAMIN_SETTINGS_DIR", str(DATA.parent / "lamin_settings"))
    import lamindb as ln
    import numpy as np
    from scipy.io import mmwrite
    folder = DATA / "kang"
    folder.mkdir(parents=True, exist_ok=True)
    ln.connect("theislab/sc-best-practices")
    artifact = ln.Artifact.get(key="conditions/differential_gene_expression.h5ad")
    cached = Path(artifact.cache())
    dest = folder / "differential_gene_expression.h5ad"
    if not dest.exists() or sha256(dest) != sha256(cached):
        shutil.copy2(cached, dest)
    adata = artifact.load()
    if adata.shape != (24673, 15706):
        raise ValueError(f"Source version changed: {adata.shape}, inspect before proceeding")
    if not np.array_equal(adata.X.data, np.round(adata.X.data)):
        raise ValueError("Kang .X does not contain integer counts")
    meta = adata.obs[["replicate", "label", "cell_type"]].copy()
    meta.to_csv(folder / "cell_metadata.csv", index_label="cell_id")
    import pandas as pd
    pd.DataFrame({"gene_id": adata.var_names, "symbol": adata.var.get("name", adata.var_names)}).to_csv(folder / "genes.csv", index=False)
    # Each language independently subsets the same exported raw matrix and metadata.
    mmwrite(folder / "counts.mtx", adata.X.T.astype("int64"))
    write_manifest("kang", {"source": "Kang 2018, Single-cell best practices public Lamin artifact", "reference": "https://www.sc-best-practices.org/conditions/differential-gene-expression/", "instance": "theislab/sc-best-practices", "key": artifact.key, "artifact_uid": artifact.uid, "artifact_hash": artifact.hash, "shape": list(adata.shape), "selected_cell_type": "CD14+ Monocytes", "files": [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p)} for p in (dest, folder / "counts.mtx", folder / "cell_metadata.csv", folder / "genes.csv")], "license": "Original public artifact; redistribution not enabled; original study citation required"})

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=["pbmc", "kang", "visium", "all"], default="all")
    args = parser.parse_args()
    for name, function in (("pbmc", prepare_pbmc), ("visium", prepare_visium), ("kang", prepare_kang)):
        if args.dataset in (name, "all"):
            function()
            print(f"Prepared {name}", flush=True)
