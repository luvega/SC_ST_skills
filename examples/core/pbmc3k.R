# Fixed PBMC3k baseline from same raw 10x files as pbmc3k.py.
# Original SCST adaptation: https://satijalab.org/seurat/articles/pbmc3k_tutorial
# QC cutoffs are specific to this tutorial dataset. Markers require review.
script_file <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value=TRUE)[1])
script_dir <- dirname(normalizePath(script_file, winslash="/", mustWork=TRUE))
source(file.path(script_dir, "common.R"))
suppressPackageStartupMessages(library(Seurat))
set.seed(42)
source_dir <- file.path(input_dir, "filtered_gene_bc_matrices/hg19")
genes <- read.delim(file.path(source_dir, "genes.tsv"), header=FALSE, stringsAsFactors=FALSE)
cells <- readLines(file.path(source_dir, "barcodes.tsv"))
counts <- as(readMM(file.path(source_dir, "matrix.mtx")), "CsparseMatrix")
rownames(counts) <- genes$V1; colnames(counts) <- cells
stopifnot(identical(dim(counts), c(32738L, 2700L)), all(counts@x == round(counts@x)), !anyDuplicated(cells), !anyDuplicated(genes$V1))
write_counts(counts, genes$V1, cells)
obj <- CreateSeuratObject(counts, project="PBMC3k", min.cells=0, min.features=0)
mt <- genes$V1[grepl("^MT-", genes$V2)]
obj[["percent.mt"]] <- PercentageFeatureSet(obj, features=mt)
obj$passes_QC <- obj$nFeature_RNA > 200 & obj$nFeature_RNA < 2500 & obj$percent.mt < 5
png(file.path(output_dir,"qc.png"), width=1200,height=400)
par(mfrow=c(1,3)); hist(obj$nFeature_RNA, breaks=60, main="Detected genes",xlab="genes"); abline(v=c(200,2500),col="red",lty=2)
hist(obj$nCount_RNA,breaks=60,main="Raw counts",xlab="UMIs"); hist(obj$percent.mt,breaks=60,main="Mitochondrial percent",xlab="percent");abline(v=5,col="red",lty=2);dev.off()
# Doublet calls remain audit flags. This baseline does not add a caller-based filter.
if (!requireNamespace("scDblFinder",quietly=TRUE)) stop("scDblFinder missing in project library")
sce <- SingleCellExperiment::SingleCellExperiment(assays=list(counts=counts))
sce <- scDblFinder::scDblFinder(sce, samples=rep("PBMC3k", ncol(sce)), BPPARAM=BiocParallel::SerialParam())
flags <- data.frame(scDblFinder_score=sce$scDblFinder.score, scDblFinder_class=sce$scDblFinder.class, row.names=cells)
write.csv(flags, file.path(output_dir,"doublet_flags.csv"))
obj <- AddMetaData(obj, flags)
write.csv(obj[[]],file.path(output_dir,"qc_all_cells.csv"))
obj <- subset(obj, cells=colnames(obj)[obj$passes_QC])
count_filtered <- GetAssayData(obj,layer="counts")
obj <- subset(obj,features=rownames(obj)[Matrix::rowSums(count_filtered>0)>=3])
obj <- NormalizeData(obj,normalization.method="LogNormalize",scale.factor=10000,verbose=FALSE)
obj <- FindVariableFeatures(obj,selection.method="vst",nfeatures=2000,verbose=FALSE)
obj <- ScaleData(obj,features=VariableFeatures(obj),verbose=FALSE)
obj <- RunPCA(obj,features=VariableFeatures(obj),npcs=30,seed.use=42,verbose=FALSE)
obj <- FindNeighbors(obj,dims=1:20,k.param=15,verbose=FALSE)
obj <- FindClusters(obj,resolution=0.5,random.seed=42,verbose=FALSE)
obj <- RunUMAP(obj,dims=1:20,seed.use=42,verbose=FALSE)
markers <- FindAllMarkers(obj,only.pos=TRUE,min.pct=0.25,logfc.threshold=0.25,verbose=FALSE)
markers$symbol <- genes$V2[match(markers$gene,genes$V1)]
write.csv(markers,file.path(output_dir,"markers.csv"),row.names=FALSE)
panels <- list(T_cell_support=c("CD3D","CD3E","IL7R"), B_cell_support=c("MS4A1","CD79A"), Monocyte_support=c("LYZ","S100A8","S100A9"), NK_support=c("NKG7","GNLY"))
for (name in names(panels)) {
  ids <- intersect(rownames(obj),genes$V1[genes$V2 %in% panels[[name]]])
  obj[[name]] <- Matrix::colMeans(GetAssayData(obj,layer="data")[ids,,drop=FALSE])
}
obj$annotation_status <- "marker_support_only_unreviewed"
write.csv(obj[[]],file.path(output_dir,"metadata.csv"))
write.csv(Embeddings(obj,"umap"),file.path(output_dir,"umap.csv"))
ggplot2::ggsave(file.path(output_dir,"umap.png"),DimPlot(obj,reduction="umap",label=TRUE),width=6,height=5,dpi=150)
saveRDS(obj,file.path(output_dir,"pbmc3k.rds"))
stopifnot(ncol(obj)>2000, length(unique(obj$seurat_clusters))>1, all(is.finite(Embeddings(obj,"umap"))), all(GetAssayData(obj,layer="counts")@x==round(GetAssayData(obj,layer="counts")@x)), nrow(markers)>0)
write_manifest("scst-core-pbmc-r",rev(dim(counts)), checks=list(raw_integer_counts=TRUE,raw_counts_preserved=TRUE,unique_ids=TRUE,metadata_aligned=TRUE,pca_graph_clusters_markers=TRUE,scDblFinder_flags=TRUE), parameters=list(seed=42,qc="200 < genes < 2500; mt < 5%; baseline-specific",hvg=2000,pcs=20,neighbors=15,resolution=0.5),output_cells=ncol(obj),output_genes=nrow(obj),clusters=length(unique(obj$seurat_clusters)),doublet_flags=sum(flags$scDblFinder_class=="doublet"),limitations=c("Single-donor tutorial; no condition differential inference","Ambient RNA correction unavailable without unfiltered droplets","Doublet calls kept as flags and not used as additional filter","Marker support requires annotation review"))
