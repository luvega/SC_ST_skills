"""Original SCST AnnData importer for fixed OSTA breast Visium files.

Validate image, coordinates, scale and raw counts together; coordinates use
image pixel x=column, y=row with origin at the image's top left.
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
import scanpy as sc
from common import arguments, write_counts, manifest, assert_integer_counts

def main():
    args=arguments("visium")
    folder=args.input / "Visium_HumanBreast_Janesick/outs"
    a=sc.read_10x_h5(folder / "filtered_feature_bc_matrix.h5")
    a.var["symbol"]=a.var_names
    a.var_names=a.var.gene_ids.astype(str)
    assert a.obs_names.is_unique and a.var_names.is_unique
    assert a.shape==(4992,18085)
    assert_integer_counts(a.X)
    positions=pd.read_csv(folder / "spatial/tissue_positions.csv", index_col=0)
    positions=positions.loc[a.obs_names]
    a.obs=a.obs.join(positions)
    a.obs["sample_id"]="Visium_HumanBreast_Janesick"
    a.obsm["spatial"]=positions[["pxl_col_in_fullres","pxl_row_in_fullres"]].to_numpy()
    factors=json.loads((folder / "spatial/scalefactors_json.json").read_text())
    image=np.asarray(Image.open(folder / "spatial/tissue_lowres_image.png"))
    a.uns["spatial"]={"Visium_HumanBreast_Janesick":{"images":{"lowres":image},"scalefactors":factors,"metadata":{"source":"OSTA.data OSF 5n4q3"}}}
    a.layers["counts"]=a.X.copy()
    write_counts(a.X,a.var_names,a.obs_names,args.output)
    a.var["mt"]=a.var.symbol.str.startswith("MT-")
    sc.pp.calculate_qc_metrics(a,qc_vars=["mt"],percent_top=None,log1p=False,inplace=True)
    a.obs["QC_review_required"]=True  # distribution review; no universal hard cutoff
    a.obs.to_csv(args.output / "metadata.csv",index_label="spot_id")
    positions.to_csv(args.output / "coordinates.csv",index_label="spot_id")
    fig,ax=plt.subplots(figsize=(6,6)); ax.imshow(image)
    xy=a.obsm["spatial"]*factors["tissue_lowres_scalef"]
    assert np.isfinite(xy).all() and xy[:,0].max()<image.shape[1] and xy[:,1].max()<image.shape[0]
    scatter=ax.scatter(xy[:,0],xy[:,1],c=np.log10(a.obs.total_counts+1),s=3,alpha=.65,cmap="viridis")
    fig.colorbar(scatter,ax=ax,label="log10(total counts + 1)"); ax.set_title("Breast Visium: counts aligned with image"); ax.set_axis_off()
    fig.tight_layout(); fig.savefig(args.output / "spatial_qc.png",dpi=180); plt.close(fig)
    a.write_h5ad(args.output / "visium.h5ad",compression="gzip")
    (args.output / "scalefactors.json").write_text(json.dumps(factors,indent=2))
    manifest(args.output,"scst-ch17-visium-python",a.shape, checks={"raw_integer_counts":True,"unique_gene_and_spot_ids":True,"coordinate_barcode_alignment":True,"coordinates_inside_lowres_image":True,"image_and_scalefactors_stored":True}, parameters={"x":"pxl_col_in_fullres","y":"pxl_row_in_fullres","scale":factors["tissue_lowres_scalef"],"image_origin":"upper"}, image_shape=list(image.shape),limitations=["One breast Visium section; no biological replication", "No deconvolution, registration, spatial domain, neighborhood or communication inference validated", "Does not validate Xenium, CosMx or Visium HD"])

if __name__ == "__main__": main()
