"""PBMC3k Scanpy baseline, from the SAME archived 10x files as pbmc3k.R.

Method references: Scanpy PBMC3k tutorial and Seurat guided tutorial. Original
SCST implementation; tutorial QC cutoffs are for this fixed baseline only.
Marker scores support a coarse interpretation, not a validated annotation.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scanpy as sc
from scipy.io import mmread
from scipy.sparse import csr_matrix
from common import arguments, write_counts, manifest, assert_integer_counts

def main():
    args = arguments("pbmc")
    source = args.input / "filtered_gene_bc_matrices/hg19"
    genes = pd.read_csv(source / "genes.tsv", sep="\t", header=None, names=["gene_id", "symbol"])
    cells = pd.read_csv(source / "barcodes.tsv", sep="\t", header=None)[0].astype(str)
    counts = csr_matrix(mmread(source / "matrix.mtx").T)
    assert_integer_counts(counts)
    assert counts.shape == (2700, 32738)
    a = sc.AnnData(counts, obs=pd.DataFrame(index=pd.Index(cells, name="cell_id")), var=genes.set_index("gene_id"))
    a.layers["counts"] = a.X.copy()
    write_counts(a.X, a.var_names, a.obs_names, args.output)
    a.var["mt"] = a.var["symbol"].str.startswith("MT-")
    sc.pp.calculate_qc_metrics(a, qc_vars=["mt"], percent_top=None, log1p=False, inplace=True)
    a.obs["passes_QC"] = (a.obs.n_genes_by_counts > 200) & (a.obs.n_genes_by_counts < 2500) & (a.obs.pct_counts_mt < 5)
    flags = args.input.parent.parent / "pbmc_r/doublet_flags.csv"
    if flags.exists():
        doublets = pd.read_csv(flags, index_col=0)
        assert doublets.index.is_unique and a.obs_names.isin(doublets.index).all()
        a.obs = a.obs.join(doublets, how="left")
    a.obs.to_csv(args.output / "qc_all_cells.csv", index_label="cell_id")
    fig, axes = plt.subplots(1, 3, figsize=(11, 3))
    for ax, key, bounds in zip(axes, ["n_genes_by_counts", "total_counts", "pct_counts_mt"], [(200,2500), (), (5,)]):
        ax.hist(a.obs[key], bins=60)
        for bound in bounds: ax.axvline(bound, color="red", linestyle="--")
        ax.set_xlabel(key)
    fig.tight_layout(); fig.savefig(args.output / "qc.png", dpi=150); plt.close(fig)
    a = a[a.obs.passes_QC].copy()
    sc.pp.filter_genes(a, min_cells=3)
    sc.pp.normalize_total(a, target_sum=1e4)
    sc.pp.log1p(a)
    a.raw = a.copy()
    sc.pp.highly_variable_genes(a, n_top_genes=2000, flavor="seurat")
    sc.pp.scale(a, max_value=10)
    sc.tl.pca(a, n_comps=30, random_state=42, mask_var="highly_variable")
    sc.pp.neighbors(a, n_neighbors=15, n_pcs=20, random_state=42)
    sc.tl.leiden(a, resolution=0.5, random_state=42, flavor="igraph", n_iterations=2)
    sc.tl.umap(a, random_state=42)
    sc.tl.rank_genes_groups(a, "leiden", method="wilcoxon", use_raw=True)
    sc.get.rank_genes_groups_df(a, group=None).to_csv(args.output / "markers.csv", index=False)
    panel = {"T_cell_support": ["CD3D","CD3E","IL7R"], "B_cell_support": ["MS4A1","CD79A"], "Monocyte_support": ["LYZ","S100A8","S100A9"], "NK_support": ["NKG7","GNLY"]}
    raw = a.raw.to_adata()
    for label, symbols in panel.items():
        ids = raw.var_names[raw.var.symbol.isin(symbols)]
        a.obs[label] = np.asarray(raw[:,ids].X.mean(axis=1)).ravel()
    a.obs["annotation_status"] = "marker_support_only_unreviewed"
    a.obs.to_csv(args.output / "metadata.csv", index_label="cell_id")
    pd.DataFrame(a.obsm["X_umap"], index=a.obs_names, columns=["UMAP1","UMAP2"]).to_csv(args.output / "umap.csv", index_label="cell_id")
    sc.pl.umap(a, color="leiden", show=False)
    plt.savefig(args.output / "umap.png", dpi=150, bbox_inches="tight"); plt.close("all")
    a.write_h5ad(args.output / "pbmc3k.h5ad", compression="gzip")
    assert a.n_obs > 2000 and len(a.obs.leiden.unique()) > 1
    assert np.isfinite(a.obsm["X_umap"]).all()
    assert_integer_counts(a.layers["counts"])
    manifest(args.output, "scst-core-pbmc-python", counts.shape, checks={"raw_integer_counts": True, "raw_counts_preserved": True, "unique_ids": a.obs_names.is_unique and a.var_names.is_unique, "metadata_aligned": True, "pca_graph_clusters_markers": True, "scDblFinder_flags_joined": flags.exists()}, parameters={"seed":42,"qc":"200 < genes < 2500; mt < 5%; baseline-specific", "hvg":2000,"pcs":20,"neighbors":15,"resolution":0.5}, output_cells=a.n_obs, output_genes=a.n_vars, clusters=len(a.obs.leiden.unique()), limitations=["Single-donor tutorial; no condition differential inference", "Ambient RNA correction unavailable without unfiltered droplets", "R scDblFinder flags joined if available; flags not applied as additional filter", "Marker support requires human annotation review"])

if __name__ == "__main__": main()
