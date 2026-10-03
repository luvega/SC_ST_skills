chapter_warnings <- character()
globalCallingHandlers(warning=function(w) { chapter_warnings <<- c(chapter_warnings, conditionMessage(w)) })
# Original SCST SpatialExperiment adapter for fixed OSTA breast Visium files.
# Official source: https://bioconductor.org/packages/OSTA.data
# Coordinates are full-resolution image pixels; x=column, y=row, origin top left.
script_file <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value=TRUE)[1])
script_dir <- dirname(normalizePath(script_file, winslash="/", mustWork=TRUE))
source(file.path(script_dir, "common.R"))
suppressPackageStartupMessages(library(SpatialExperiment))
suppressPackageStartupMessages(library(Seurat))
folder <- file.path(input_dir,"Visium_HumanBreast_Janesick/outs")
counts <- Read10X_h5(file.path(folder,"filtered_feature_bc_matrix.h5"),use.names=FALSE,unique.features=FALSE)
symbols <- rownames(Read10X_h5(file.path(folder,"filtered_feature_bc_matrix.h5"),use.names=TRUE,unique.features=FALSE))
stopifnot(identical(dim(counts),c(18085L,4992L)),!anyDuplicated(rownames(counts)),!anyDuplicated(colnames(counts)),all(counts@x==round(counts@x)))
positions <- read.csv(file.path(folder,"spatial/tissue_positions.csv"),row.names=1)
positions <- positions[colnames(counts),,drop=FALSE]
stopifnot(identical(rownames(positions),colnames(counts)))
factors <- fromJSON(file.path(folder,"spatial/scalefactors_json.json"))
coords <- as.matrix(positions[,c("pxl_col_in_fullres","pxl_row_in_fullres")])
spe <- SpatialExperiment(assays=list(counts=counts),rowData=S4Vectors::DataFrame(gene_id=rownames(counts),symbol=symbols),colData=S4Vectors::DataFrame(positions,sample_id="Visium_HumanBreast_Janesick"),spatialCoords=coords)
spe <- addImg(spe,imageSource=file.path(folder,"spatial/tissue_lowres_image.png"),sample_id="Visium_HumanBreast_Janesick",image_id="lowres",scaleFactor=factors$tissue_lowres_scalef,load=TRUE)
spe$total_counts <- Matrix::colSums(counts);spe$n_genes_by_counts <- Matrix::colSums(counts>0)
spe$pct_counts_mt <- 100*Matrix::colSums(counts[grepl("^MT-",symbols),,drop=FALSE])/spe$total_counts
spe$QC_review_required <- TRUE
metadata(spe)$scalefactors <- factors
write_counts(counts,rownames(counts),colnames(counts))
write.csv(as.data.frame(colData(spe)),file.path(output_dir,"metadata.csv"))
write.csv(positions,file.path(output_dir,"coordinates.csv"))
image <- png::readPNG(file.path(folder,"spatial/tissue_lowres_image.png"))
xy <- coords*factors$tissue_lowres_scalef
stopifnot(all(is.finite(xy)),max(xy[,1])<dim(image)[2],max(xy[,2])<dim(image)[1],nrow(imgData(spe))==1)
png(file.path(output_dir,"spatial_qc.png"),width=1000,height=900)
par(mar=c(1,1,3,1));plot(NA,xlim=c(0,dim(image)[2]),ylim=c(dim(image)[1],0),asp=1,xlab="",ylab="",axes=FALSE,main="Breast Visium: counts aligned with image")
rasterImage(image,0,dim(image)[1],dim(image)[2],0)
values <- log10(spe$total_counts+1)
palette <- grDevices::hcl.colors(100,"viridis")
col <- palette[cut(values,100,labels=FALSE)]
points(xy[,1],xy[,2],pch=16,cex=.55,col=adjustcolor(col,alpha.f=.7))
legend("topright",legend=round(seq(max(values),min(values),length.out=5),2),col=palette[round(seq(100,1,length.out=5))],pch=16,cex=.8,bg="white",title="log10(counts + 1)")
dev.off()
saveRDS(spe,file.path(output_dir,"visium.rds"))
write_json(factors,file.path(output_dir,"scalefactors.json"),auto_unbox=TRUE,pretty=TRUE,digits=NA)
write_manifest("scst-ch17-visium-r",rev(dim(counts)),checks=list(raw_integer_counts=TRUE,unique_gene_and_spot_ids=TRUE,coordinate_barcode_alignment=TRUE,coordinates_inside_lowres_image=TRUE,image_and_scalefactors_stored=TRUE),parameters=list(x="pxl_col_in_fullres",y="pxl_row_in_fullres",scale=factors$tissue_lowres_scalef,image_origin="upper"),image_shape=dim(image),limitations=c("One breast Visium section; no biological replication","No deconvolution, registration, domains, neighborhoods or communication inference validated","Does not validate Xenium, CosMx or Visium HD"))

writeLines(unique(chapter_warnings),file.path(output_dir,"warnings.txt"))
