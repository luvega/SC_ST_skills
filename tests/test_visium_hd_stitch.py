"""Behavior checks for overlap deduplication and unique Visium HD bin ownership."""
import json
from pathlib import Path
import sys

import pytest

np = pytest.importorskip("numpy")
pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
pytest.importorskip("scipy")
pytest.importorskip("h5py")

SPATIAL = Path(__file__).resolve().parents[1] / "examples/spatial"
sys.path.insert(0, str(SPATIAL))
try:
    from visium_hd_stitch import Tile, run, stitch
finally:
    sys.path.remove(str(SPATIAL))


def test_stitch_keeps_one_owner_and_preserves_distinct_nuclei(tmp_path):
    spatial = tmp_path / "binned_outputs/square_002um/spatial"
    spatial.mkdir(parents=True)
    (spatial / "scalefactors_json.json").write_text(json.dumps({
        "bin_size_um": 2, "tissue_hires_scalef": 1, "microns_per_pixel": 1,
    }))
    centers = [(3, 1), (4, 1), (3, 0), (4, 0), (7, 3), (8, 3), (-1, 0)]
    barcodes = [f"s_002um_{index}" for index in range(len(centers))]
    xs, ys = zip(*centers)
    pq.write_table(pa.table({"barcode": barcodes, "in_tissue": [1] * len(centers),
                             "pxl_col_in_fullres": xs, "pxl_row_in_fullres": ys}),
                   spatial / "tissue_positions.parquet")
    labels = np.zeros((4, 8), dtype=np.int32)
    labels[1:3, 3:5] = 1
    labels[0, 3:5] = [2, 3]
    labels[2, 7] = 4
    manifest = tmp_path / "tiles.json"
    tiles = []
    for tile_id, start, end in (("left", 0, 4), ("right", 4, 8)):
        left, right = max(start - 1, 0), min(end + 1, 8)
        mask = f"{tile_id}.npy"
        np.save(tmp_path / mask, labels[:, left:right])
        tiles.append({"id": tile_id, "core_xyxy": [start, 0, end, 4],
                      "context_xyxy": [left, 0, right, 4], "context_mask": mask})
    manifest.write_text(json.dumps({"image_size_xy": [8, 4], "core_hires_px": 4,
                                    "halo_hires_px": 1, "upsample": 1, "tiles": tiles}))
    output = tmp_path / "result"
    summary = run(tmp_path, manifest, output, expand_um=1, min_shared=1)
    bins = pq.read_table(output / "assignments.parquet").to_pydict()
    assert bins["barcode"] == barcodes
    assert bins["tile"] == ["left", "right", "left", "right", "right", "", ""]
    assert bins["inside_image"] == [True] * 5 + [False, False]
    assert bins["seam_distance_um"][:5] == [0.5, 0.5, 0.5, 0.5, 3.5]
    assert all(np.isnan(value) for value in bins["seam_distance_um"][5:])
    assert bins["premerge_cell_id"][0] != bins["premerge_cell_id"][1]
    a, b, close_left, close_right, expanded, right, left = bins["cell_id"]
    assert a == b > 0
    assert len({a, close_left, close_right, expanded}) == 4 and min(close_left, close_right, expanded) > 0
    assert right == left == bins["nucleus_id"][4] == 0
    assert summary["stitched_nuclei_with_multiple_core_parts"] == 1
    assert summary["outside_image_bins"] == 2

    # Three pairwise matches form a path from distinct local nuclei in A. The last union must be refused.
    a_mask, b_mask, c_mask = (np.zeros((5, 5), dtype=np.int32) for _ in range(3))
    a_mask[1, 4], a_mask[4, 1] = 1, 2
    b_mask[1, 1] = b_mask[4, 1] = 1
    c_mask[1, 1] = c_mask[1, 4] = 1
    boxes = [(0, 0, 5, 5), (3, 0, 8, 5), (0, 3, 5, 8)]
    grid = [Tile(tile, box, box, mask, offset, None) for tile, box, mask, offset in
            zip("ABC", boxes, (a_mask, b_mask, c_mask), (0, 2, 3), strict=True)]
    lookup, _, counts = stitch(grid, 1, 4, 1, 0.5)
    assert lookup[1] == lookup[3] == lookup[4] != lookup[2]
    assert counts["same_tile_conflict"] == 1
