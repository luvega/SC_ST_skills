chapter_warnings <- character()
globalCallingHandlers(warning=function(w) { chapter_warnings <<- c(chapter_warnings, conditionMessage(w)) })
# Original SCST DESeq2 paired-donor adaptation. All 8 ctrl/stim pairs retained.
# Sources: sc-best-practices differential gene expression; DESeq2 vignette.
script_file <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value=TRUE)[1])
script_dir <- dirname(normalizePath(script_file, winslash="/", mustWork=TRUE))
source(file.path(script_dir, "common.R"))
suppressPackageStartupMessages(library(DESeq2))
meta <- read.csv(file.path(input_dir,"cell_metadata.csv"),row.names=1,stringsAsFactors=FALSE,colClasses=c(replicate="character"))
genes <- read.csv(file.path(input_dir,"genes.csv"),stringsAsFactors=FALSE)
counts <- as(readMM(file.path(input_dir,"counts.mtx")),"CsparseMatrix")
rownames(counts) <- genes$gene_id; colnames(counts) <- rownames(meta)
stopifnot(all(counts@x==round(counts@x)), ncol(counts)==nrow(meta))
selected <- meta$cell_type=="CD14+ Monocytes" & Matrix::colSums(counts>0)>=200
meta <- meta[selected,,drop=FALSE]; counts <- counts[,selected,drop=FALSE]
design <- unique(meta[,c("replicate","label","cell_type")]);design <- design[order(design$replicate,design$label),]
design$sample_id <- paste(design$replicate,design$label,sep="_");rownames(design)<-design$sample_id
aggregate <- matrix(0L,nrow=nrow(counts),ncol=nrow(design),dimnames=list(rownames(counts),rownames(design)))
design$n_cells <- 0L
for (i in seq_len(nrow(design))) {
  selected <- meta$replicate==design$replicate[i] & meta$label==design$label[i] & meta$cell_type==design$cell_type[i]
  aggregate[,i] <- Matrix::rowSums(counts[,selected,drop=FALSE]);design$n_cells[i]<-sum(selected)
}
stopifnot(nrow(design)==16L,length(unique(design$replicate))==8L,all(table(design$replicate,design$label)==1L),all(design$n_cells>=10),all(colSums(aggregate)>=1000))
write_counts(as(aggregate,"sparseMatrix"),rownames(aggregate),colnames(aggregate),"pseudobulk")
write.csv(design[,setdiff(names(design),"sample_id")],file.path(output_dir,"design.csv"))
keep <- rowSums(aggregate>=10)>=8
design$replicate <- factor(design$replicate);design$label <- factor(design$label,levels=c("ctrl","stim"))
model <- model.matrix(~replicate+label,data=design)
stopifnot(qr(model)$rank==9)
write.csv(model,file.path(output_dir,"model_matrix.csv"))
dds <- DESeqDataSetFromMatrix(countData=aggregate[keep,,drop=FALSE],colData=design,design=~replicate+label)
dds <- DESeq(dds,quiet=TRUE,parallel=FALSE)
result <- results(dds,contrast=c("label","stim","ctrl"),alpha=0.05)
table <- as.data.frame(result)
write.csv(table,file.path(output_dir,"differential_expression.csv"))
write.csv(data.frame(size_factor=sizeFactors(dds), row.names=colnames(dds)),file.path(output_dir,"size_factors.csv"))
write.csv(counts(dds,normalized=TRUE),file.path(output_dir,"normalized_counts.csv"))
write.csv(as.data.frame(mcols(dds)),file.path(output_dir,"gene_diagnostics.csv"))
saveRDS(dds,file.path(output_dir,"pseudobulk_dds.rds"))
png(file.path(output_dir,"volcano.png"),width=750,height=600)
plot(table$log2FoldChange,-log10(pmax(table$padj,1e-300)),pch=16,cex=.4,xlab="log2 fold change (stim / ctrl)",ylab="-log10 adjusted p-value");dev.off()
stopifnot(nrow(table)==sum(keep),all(is.finite(table$log2FoldChange)))
write_manifest("scst-ch10-pseudobulk-r",rev(dim(counts)),checks=list(eight_complete_donor_pairs=TRUE,raw_integer_sum_aggregation=TRUE,paired_design_full_rank=TRUE,contrast_stim_vs_ctrl=TRUE),parameters=list(cell_type="CD14+ Monocytes",cell_min_genes=200,gene_filter=">=10 counts in >=8 pseudobulks",design="~ replicate + label",contrast=c("label","stim","ctrl")),pseudobulks=16,modeled_genes=sum(keep),significant_genes=sum(table$padj<.05,na.rm=TRUE),limitations=c("CD14+ monocyte subset only","R and Python numerical and Cook's outlier implementations can differ","No clinical efficacy inference"))

writeLines(unique(chapter_warnings),file.path(output_dir,"warnings.txt"))
