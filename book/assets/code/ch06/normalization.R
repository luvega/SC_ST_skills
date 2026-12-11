# SCST original chapter 6 teaching implementation. Input: archived PBMC3k hg19.
# Source anchors: Seurat PBMC3k tutorial, OSCA.basic and OSCA.advanced.
# Usage: Rscript normalization.R --input <hg19> --output <directory>
args <- commandArgs(trailingOnly=TRUE)
arg_value <- function(name, default="") {
  i <- match(name, args)
  if (is.na(i)) return(default)
  if (i == length(args)) stop(paste("Missing value for", name))
  args[i + 1L]
}
input_dir <- arg_value("--input")
output_dir <- arg_value("--output")
if (!nzchar(input_dir) || !nzchar(output_dir)) stop("Pass --input and --output")
input_dir <- normalizePath(input_dir, winslash="/", mustWork=TRUE)
dir.create(output_dir, recursive=TRUE, showWarnings=FALSE)
explicit_library <- arg_value("--r-library")
if (nzchar(explicit_library)) .libPaths(c(explicit_library, .Library))
suppressPackageStartupMessages(library(Seurat))
suppressPackageStartupMessages(library(Matrix))
suppressPackageStartupMessages(library(jsonlite))
set.seed(42)
chapter_warnings <- character()
globalCallingHandlers(warning=function(w) {
    chapter_warnings <<- c(chapter_warnings, conditionMessage(w))
})
sha256 <- function(path) digest::digest(file=path, algo="sha256")

# region read
genes <- read.delim(file.path(input_dir, "genes.tsv"), header=FALSE,
                   col.names=c("gene_id", "symbol"), stringsAsFactors=FALSE)
barcodes <- readLines(file.path(input_dir, "barcodes.tsv"))
counts <- as(readMM(file.path(input_dir, "matrix.mtx")), "CsparseMatrix")
rownames(counts) <- genes$gene_id
colnames(counts) <- barcodes
stopifnot(identical(dim(counts), c(32738L, 2700L)),
          !anyDuplicated(rownames(counts)), !anyDuplicated(colnames(counts)),
          all(is.finite(counts@x)), all(counts@x >= 0),
          all(counts@x == round(counts@x)))
obj <- CreateSeuratObject(counts, project="PBMC3k", min.cells=0, min.features=0)
obj$sample_id <- "PBMC3k"
# endregion read

# region qc
mt_ids <- genes$gene_id[grepl("^MT-", genes$symbol)]
obj[["percent.mt"]] <- PercentageFeatureSet(obj, features=mt_ids)
keep <- obj$nFeature_RNA > 200 & obj$nFeature_RNA < 2500 & obj$percent.mt < 5
obj <- subset(obj, cells=colnames(obj)[keep])
counts_qc <- GetAssayData(obj, assay="RNA", layer="counts")
obj <- subset(obj, features=rownames(obj)[Matrix::rowSums(counts_qc > 0) >= 3])
counts_qc <- GetAssayData(obj, assay="RNA", layer="counts")
normalization_library_size <- Matrix::colSums(counts_qc)
stopifnot(all(normalization_library_size > 0))
# endregion qc

# region normalize
obj <- NormalizeData(obj, assay="RNA", normalization.method="LogNormalize",
                     scale.factor=10000, verbose=FALSE)
log_data <- GetAssayData(obj, assay="RNA", layer="data")
scaled_counts <- counts_qc %*% Diagonal(x=10000 / normalization_library_size)
dimnames(scaled_counts) <- dimnames(counts_qc)
stopifnot(max(abs(Matrix::colSums(scaled_counts) - 10000)) < 1e-7,
          max(abs(log_data - log1p(scaled_counts))) < 1e-10,
          identical(GetAssayData(obj, assay="RNA", layer="counts"), counts_qc))
# endregion normalize

# region hvg
obj <- FindVariableFeatures(obj, assay="RNA", selection.method="vst",
                            nfeatures=2000, verbose=FALSE)
hvg <- VariableFeatures(obj, assay="RNA")
hvg_info <- HVFInfo(obj, assay="RNA", method="vst", status=TRUE)
hvg_info$highly_variable <- rownames(hvg_info) %in% hvg
hvg_info$symbol <- genes$symbol[match(rownames(hvg_info), genes$gene_id)]
write.csv(hvg_info, file.path(output_dir, "hvg.csv"))
stopifnot(length(hvg) == 2000L, nrow(obj) == nrow(counts_qc))
# endregion hvg

# region scran
suppressPackageStartupMessages(library(SingleCellExperiment))
suppressPackageStartupMessages(library(scran))
suppressPackageStartupMessages(library(scuttle))
sce <- SingleCellExperiment(assays=list(counts=counts_qc))
set.seed(42)
initial_groups <- quickCluster(sce, min.size=100,
                              BPPARAM=BiocParallel::SerialParam())
sce <- computeSumFactors(sce, clusters=initial_groups, min.mean=0.1,
                         BPPARAM=BiocParallel::SerialParam())
stopifnot(all(is.finite(sizeFactors(sce))), all(sizeFactors(sce) > 0))
sce <- logNormCounts(sce)
decomposition <- modelGeneVar(sce)
rowData(sce)$highly_variable <- rownames(sce) %in% getTopHVGs(decomposition, n=2000)
stopifnot(identical(counts(sce), counts_qc), all(is.finite(logcounts(sce)@x)))
# endregion scran
write.csv(data.frame(library_size_factor=normalization_library_size / mean(normalization_library_size),
                     scran_size_factor=sizeFactors(sce), initial_group=initial_groups,
                     row.names=colnames(sce)), file.path(output_dir, "scran_factors.csv"))
write.csv(as.data.frame(decomposition), file.path(output_dir, "scran_variance.csv"))
saveRDS(sce, file.path(output_dir, "pbmc3k_scran.rds"))

# region sct
obj_sct <- SCTransform(obj, assay="RNA", new.assay.name="SCT",
    variable.features.n=2000, vst.flavor="v2", seed.use=42,
    return.only.var.genes=TRUE, verbose=FALSE)
stopifnot(identical(GetAssayData(obj_sct, assay="RNA", layer="counts"), counts_qc))
sct_residuals <- GetAssayData(obj_sct, assay="SCT", layer="scale.data")
stopifnot(all(is.finite(sct_residuals)), length(VariableFeatures(obj_sct)) == 2000L)
# endregion sct
write.csv(data.frame(residual_mean=rowMeans(sct_residuals),
    residual_variance=apply(sct_residuals, 1, var), row.names=rownames(sct_residuals)),
    file.path(output_dir, "sct_residual_summary.csv"))
saveRDS(obj_sct, file.path(output_dir, "pbmc3k_sct.rds"))

raw_mean <- Matrix::rowMeans(counts_qc)
log_mean <- Matrix::rowMeans(log_data)
raw_variance <- pmax((Matrix::rowSums(counts_qc^2) - ncol(counts_qc) * raw_mean^2) /
                    (ncol(counts_qc) - 1), 0)
log_variance <- pmax((Matrix::rowSums(log_data^2) - ncol(log_data) * log_mean^2) /
                    (ncol(log_data) - 1), 0)
write.csv(data.frame(symbol=genes$symbol[match(rownames(obj), genes$gene_id)],
    raw_mean=raw_mean, raw_variance=raw_variance, log_mean=log_mean,
    log_variance=log_variance, highly_variable=rownames(obj) %in% hvg,
    row.names=rownames(obj)), file.path(output_dir, "gene_moments.csv"))
write.csv(data.frame(normalization_library_size=normalization_library_size,
    scaled_sum=Matrix::colSums(scaled_counts), log1p_sum=Matrix::colSums(log_data),
    detected_genes_retained=Matrix::colSums(counts_qc > 0), row.names=colnames(obj)),
    file.path(output_dir, "cell_metrics.csv"))
write.csv(obj[[]], file.path(output_dir, "metadata.csv"))
writeLines(rownames(obj), file.path(output_dir, "genes.tsv"))
writeLines(colnames(obj), file.path(output_dir, "cells.tsv"))
writeMM(counts_qc, file.path(output_dir, "counts_qc.mtx"))
writeMM(scaled_counts, file.path(output_dir, "normalized.mtx"))
writeMM(log_data, file.path(output_dir, "log_normalized.mtx"))

# region save
obj@misc$normalization_record <- list(
    method="LogNormalize + natural log1p", scale.factor=10000,
    assay="RNA", raw_layer="counts", expression_layer="data",
    hvg_method="vst", hvg_input="RNA counts", nfeatures=2000,
    sample_id="PBMC3k", all_qc_genes_retained=TRUE)
saveRDS(obj, file.path(output_dir, "pbmc3k_normalization.rds"))
# endregion save

script_file <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value=TRUE)[1])
packages <- c("Seurat", "Matrix", "SingleCellExperiment", "scran", "scuttle", "sctransform")
versions <- setNames(lapply(packages, function(x) as.character(packageVersion(x))), packages)
files <- c("matrix.mtx", "genes.tsv", "barcodes.tsv")
record <- list(case_id="scst-ch06-normalization-r", status="passed",
    completed_at=format(Sys.time(), tz="UTC", usetz=TRUE), script_sha256=sha256(script_file),
    input_shape_cells_by_genes=c(ncol(counts), nrow(counts)),
    output_shape_cells_by_genes=c(ncol(obj), nrow(obj)),
    input_files=lapply(files, function(x) list(name=x, sha256=sha256(file.path(input_dir, x)))),
    environment=c(list(R=R.version.string), versions),
    checks=list(unique_ids=TRUE, counts_unchanged_after_normalization=TRUE,
        finite_log_values=TRUE, target_sum_before_log=TRUE, all_qc_genes_retained=TRUE,
        hvg_count=TRUE, scran_positive_factors=TRUE, scran_counts_preserved=TRUE,
        sct_finite_residuals=TRUE, sct_raw_rna_counts_preserved=TRUE),
    parameters=list(scale.factor=10000, n_hvg=2000, seed=42,
        qc="200 < detected genes < 2500; mt < 5%; then min_cells=3",
        scran_min_mean=0.1, scran_min_cluster_size=100, sct_flavor="v2"),
    limitations=c("One fixed PBMC3k dataset; no biological DE or multi-batch validation",
        "SCT and analytic Pearson residuals are different models",
        "Zeisel, Richard, 416B and CellBench source cases not rerun"))
writeLines(unique(chapter_warnings), file.path(output_dir, "warnings.txt"))
record$warnings <- unique(chapter_warnings)
artifacts <- list.files(output_dir, full.names=TRUE)
artifacts <- artifacts[basename(artifacts) != "validation.json" & !dir.exists(artifacts)]
record$artifacts <- lapply(artifacts, function(p) list(name=basename(p), sha256=sha256(p)))
write_json(record, file.path(output_dir, "validation.json"), auto_unbox=TRUE, pretty=TRUE)
writeLines(capture.output(sessionInfo()), file.path(output_dir, "sessionInfo.txt"))
cat(toJSON(list(case_id=record$case_id, status="passed", cells=ncol(obj),
               genes=nrow(obj), hvg=length(hvg)), auto_unbox=TRUE), "\n")
