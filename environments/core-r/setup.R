# Run from the repository root. Use only the project library for new installs.
# Existing packages are hydrated into the project, then renv records versions.
repository <- normalizePath(".", winslash = "/", mustWork = TRUE)
project <- file.path(repository, "environments/core-r")
options(repos = c(CRAN = "https://cloud.r-project.org"), timeout = 1200)
if (!requireNamespace("renv", quietly = TRUE)) stop("Install renv in a separate bootstrap library first")
renv::init(project = project, bare = TRUE, restart = FALSE)
renv::hydrate(project = project, packages = c("Seurat", "DESeq2", "jsonlite", "Matrix", "BiocManager", "ggplot2", "png"))
project_library <- renv::paths$library(project = project)
.libPaths(c(project_library, .Library))
if (!requireNamespace("BiocManager", quietly = TRUE)) install.packages("BiocManager", lib = project_library)
if (!requireNamespace("hdf5r", quietly = TRUE)) install.packages("hdf5r", lib = project_library)
missing <- c("SpatialExperiment", "DropletUtils", "scDblFinder")
missing <- missing[!vapply(missing, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing)) BiocManager::install(missing, lib = project_library, ask = FALSE, update = FALSE)
required <- c("Seurat", "DESeq2", "SpatialExperiment", "DropletUtils", "scDblFinder", "hdf5r", "jsonlite", "Matrix", "ggplot2", "png")
stopifnot(all(vapply(required, requireNamespace, logical(1), quietly = TRUE)))
renv::snapshot(project = project, packages = required, prompt = FALSE)
writeLines(capture.output(sessionInfo()), file.path(repository, "outputs/core_validation/logs/r_environment.txt"))
