# Count annotated TLS by maturation state within each section, then within
# each observed section and original Location. One input table per run:
# Rscript tls_maturation_by_section.R ST_CRC_maturation_location.csv crc_summary.csv
# Supported cohort names: CRC, LIHC, BLCA. The two summary levels describe
# the same TLS; select one level before adding counts. No patient is inferred.
# Fig. 5C reports location proportions within each Cluster. Here the
# denominator is all annotated TLS in the section or section/Location pair,
# so the fractions describe the distribution of Cluster in that group.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2L) {
  stop("Usage: Rscript tls_maturation_by_section.R ST_{CRC,LIHC,BLCA}_maturation_location.csv output.csv")
}
input <- args[1]
output <- args[2]
filename <- basename(input)
pattern <- "^ST_(CRC|LIHC|BLCA)_maturation_location[.]csv$"
if (!grepl(pattern, filename)) stop("Expected one named author cohort table: CRC, LIHC or BLCA")
cancer <- sub(pattern, "\\1", filename)
if (file.exists(output) && identical(normalizePath(input), normalizePath(output))) {
  stop("Choose an output distinct from the input table")
}

# Keep the author's literal NA and Out_of_tissue locations visible for audit.
tls <- read.csv(input, colClasses = "character", na.strings = character(),
                check.names = FALSE, fileEncoding = "UTF-8")
required <- c("ST_ID", "sample_key", "TLS_ID", "Cluster", "Location")
if (!nrow(tls) || anyDuplicated(names(tls)) || !all(required %in% names(tls))) {
  stop("Expected a nonempty table with distinct columns: ", paste(required, collapse = ", "))
}
unknown <- function(x) is.na(x) | tolower(trimws(x)) %in% c("", "na", "n/a", "unknown")
if (any(vapply(tls[c("ST_ID", "sample_key", "TLS_ID")], function(x) any(unknown(x)), logical(1)))) {
  stop("A section, sample or TLS identifier is missing")
}
if (anyDuplicated(unique(tls[c("ST_ID", "sample_key")])$ST_ID)) {
  stop("One ST_ID maps to multiple sample_key values")
}
if (anyDuplicated(tls[c("ST_ID", "TLS_ID")])) stop("Duplicate TLS_ID within a section")
states <- c("Immature", "Primary Mature", "Secondary Mature")
if (!all(tls$Cluster %in% states)) stop("Missing or unrecognized Cluster; review before counting")

summarize_counts <- function(data, keys) {
  groups <- c(keys, "Cluster")
  counts <- aggregate(list(n_tls = rep.int(1L, nrow(data))), data[groups], sum)
  totals <- aggregate(list(denominator_tls = counts$n_tls), counts[keys], sum)
  counts <- merge(counts, totals, by = keys)
  counts$fraction <- counts$n_tls / counts$denominator_tls
  counts
}

section_keys <- c("ST_ID", "sample_key")
sections <- summarize_counts(tls, section_keys)
sections$level <- "section"
sections$Location <- ""
sections$location_status <- "all_locations"
regions <- summarize_counts(tls, c(section_keys, "Location"))
regions$level <- "section_location"
known_regions <- list(CRC = c("Adenoma", "Carcinoma", "Smooth muscle", "Normal mucosa"),
                      LIHC = c("Normal", "Tumor_region", "Tumor_Boundary"),
                      BLCA = c("Stroma", "Tumor"))
regions$location_status <- "unreviewed"
regions$location_status[regions$Location %in% known_regions[[cancer]]] <- "tissue"
regions$location_status[regions$Location == "Out_of_tissue"] <- "out_of_tissue"
regions$location_status[unknown(regions$Location)] <- "unannotated"

# Counts and fractions are emitted only for observed groups and states.
# Section totals include unannotated and out-of-tissue TLS. Use the original
# Location and location_status to select the tissue regions for comparison.
result <- rbind(sections, regions[names(sections)])
result$cancer <- cancer
columns <- c("cancer", section_keys, "level", "Location", "location_status",
             "Cluster", "n_tls", "denominator_tls", "fraction")
write.csv(result[columns], output, row.names = FALSE, fileEncoding = "UTF-8")
