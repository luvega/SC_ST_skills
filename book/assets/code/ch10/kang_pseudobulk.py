"""Eight paired donors, CD14+ monocytes: raw count sums and PyDESeq2.

SCST adaptation of Single-cell best practices and PyDESeq2 documentation.
The paired design explicitly includes replicate regardless of exploratory PCA.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.io import mmread
from scipy.sparse import csr_matrix
from pydeseq2.dds import DeseqDataSet
from pydeseq2.ds import DeseqStats
from common import arguments, write_counts, manifest, assert_integer_counts

def aggregate_counts(matrix, meta):
    """Sample-by-gene sums; cell IDs and metadata order must already match."""
    design = meta[["replicate", "label", "cell_type"]].drop_duplicates().sort_values(["replicate","label"])
    design["sample_id"] = design.replicate.astype(str) + "_" + design.label.astype(str)
    rows=[]
    for row in design.itertuples():
        selected = (meta.replicate.astype(str) == str(row.replicate)) & (meta.label == row.label) & (meta.cell_type == row.cell_type)
        rows.append(np.asarray(matrix[selected.to_numpy()].sum(axis=0)).ravel())
    design["n_cells"]=[int(((meta.replicate.astype(str)==str(row.replicate)) & (meta.label==row.label)).sum()) for row in design.itertuples()]
    return np.vstack(rows).astype("int64"), design.set_index("sample_id")

def main():
    args = arguments("kang")
    meta=pd.read_csv(args.input / "cell_metadata.csv", index_col=0, dtype={"replicate":str})
    genes=pd.read_csv(args.input / "genes.csv")
    matrix=csr_matrix(mmread(args.input / "counts.mtx").T)
    assert_integer_counts(matrix)
    select=(meta.cell_type == "CD14+ Monocytes") & (np.asarray((matrix>0).sum(axis=1)).ravel()>=200)
    meta=meta.loc[select].copy(); matrix=matrix[select.to_numpy()]
    counts, design=aggregate_counts(matrix, meta)
    assert design.shape[0] == 16 and design.replicate.nunique() == 8
    assert design.groupby("replicate").label.apply(set).eq({"ctrl","stim"}).all()
    assert (design.n_cells>=10).all() and (counts.sum(axis=1)>=1000).all()
    write_counts(csr_matrix(counts), genes.gene_id, design.index, args.output, "pseudobulk")
    design.to_csv(args.output / "design.csv")
    # Modest count filter, identical in R: >=10 counts in >=8 samples.
    keep=(counts>=10).sum(axis=0)>=8
    y=pd.DataFrame(counts[:,keep], index=design.index, columns=genes.gene_id[keep])
    metadata=design[["replicate","label"]].copy()
    dds=DeseqDataSet(counts=y, metadata=metadata, design="~ replicate + label", refit_cooks=True, n_cpus=2)
    dds.deseq2()
    stats=DeseqStats(dds, contrast=["label","stim","ctrl"], alpha=0.05, n_cpus=2)
    stats.summary()
    result=stats.results_df
    pd.DataFrame({"size_factor":dds.obs["size_factors"]},index=design.index).to_csv(args.output/"size_factors.csv")
    pd.DataFrame(dds.layers["normed_counts"].T,index=y.columns,columns=design.index).to_csv(args.output/"normalized_counts.csv")
    dds.var.to_csv(args.output/"gene_diagnostics.csv")
    result.to_csv(args.output / "differential_expression.csv", index_label="gene_id")
    pd.DataFrame(dds.obsm["design_matrix"], index=design.index).to_csv(args.output / "model_matrix.csv")
    import anndata as ad
    ad.AnnData(csr_matrix(counts), obs=design, var=genes.set_index("gene_id")).write_h5ad(args.output / "pseudobulk.h5ad")
    fig,ax=plt.subplots(figsize=(5,4)); ax.scatter(result.log2FoldChange,-np.log10(result.padj.clip(lower=1e-300)),s=3,alpha=.5)
    ax.set(xlabel="log2 fold change (stim / ctrl)",ylabel="-log10 adjusted p-value"); fig.tight_layout(); fig.savefig(args.output / "volcano.png",dpi=150); plt.close(fig)
    assert result.shape[0] == int(keep.sum()) and np.isfinite(result.log2FoldChange).all()
    manifest(args.output,"scst-ch10-pseudobulk-python",matrix.shape, checks={"eight_complete_donor_pairs":True,"raw_integer_sum_aggregation":True,"paired_design_full_rank":np.linalg.matrix_rank(dds.obsm["design_matrix"])==9,"contrast_stim_vs_ctrl":True}, parameters={"cell_type":"CD14+ Monocytes","cell_min_genes":200,"gene_filter":">=10 counts in >=8 pseudobulks","design":"~ replicate + label","contrast":["label","stim","ctrl"]}, pseudobulks=16, modeled_genes=int(keep.sum()), significant_genes=int((result.padj<.05).sum()), limitations=["Specific CD14+ monocyte subset; does not validate other cell types", "DESeq2/PyDESeq2 numerical and Cook's outlier implementations may differ", "No clinical efficacy inference"])

if __name__ == "__main__": main()
