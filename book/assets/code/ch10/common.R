# SCST original example helpers. New packages live in environments/core-r.
args <- commandArgs(trailingOnly = TRUE)
arg_value <- function(name, default) {
  i <- match(name, args)
  if (is.na(i)) default else args[i + 1L]
}
case_name <- switch(basename(script_file), "pbmc3k.R"="pbmc", "kang_pseudobulk.R"="kang", "visium.R"="visium", stop("Unknown core script name; pass a supported core entrypoint"))
repository <- normalizePath(file.path(script_dir,"../.."),winslash="/",mustWork=TRUE)
input_dir <- arg_value("--input", file.path(repository, "outputs/core_validation/data", case_name))
output_dir <- arg_value("--output", file.path(repository,"outputs/core_validation","../teaching_rewrite/ch10/r"))
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
explicit_library <- arg_value("--r-library", "")
if (nzchar(explicit_library)) {
  .libPaths(c(explicit_library, .Library))
} else if (dir.exists(file.path(repository,"environments/core-r/renv/library"))) {
  library_paths <- list.dirs(file.path(repository,"environments/core-r/renv/library"), recursive = TRUE, full.names = TRUE)
  library_paths <- library_paths[file.exists(file.path(library_paths, "Seurat/DESCRIPTION"))]
  if (!length(library_paths)) stop("Project R library incomplete; run environments/core-r/setup.R")
  .libPaths(c(library_paths, .Library))
}
suppressPackageStartupMessages(library(Matrix))
suppressPackageStartupMessages(library(jsonlite))
write_counts <- function(counts, genes, cells, prefix="input") {
  writeMM(as(counts, "generalMatrix"), file.path(output_dir, paste0(prefix, "_counts.mtx")))
  writeLines(genes, file.path(output_dir, paste0(prefix, "_genes.tsv")))
  writeLines(cells, file.path(output_dir, paste0(prefix, "_cells.tsv")))
}
write_manifest <- function(case_id, shape, checks, parameters, ...) {
  packages <- c("Seurat", "DESeq2", "SpatialExperiment", "scDblFinder", "Matrix")
  versions <- lapply(packages, function(p) if (requireNamespace(p, quietly=TRUE)) as.character(packageVersion(p)) else NULL)
  names(versions) <- packages
  content <- c(list(case_id=case_id, language="R", status="passed", completed_at=format(Sys.time(), tz="UTC", usetz=TRUE), input_shape_cells_by_genes=unname(shape), environment=c(list(R=R.version.string), versions), checks=checks, parameters=parameters), list(...))
  write_json(content, file.path(output_dir, "validation_manifest.json"), auto_unbox=TRUE, pretty=TRUE, null="null", digits=NA)
  writeLines(capture.output(sessionInfo()), file.path(output_dir, "sessionInfo.txt"))
}
