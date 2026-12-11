"""Stitch overlapping H&E nucleus masks and assign Visium HD 2 µm bin centers."""

import argparse
from collections import Counter
from hashlib import file_digest
from importlib.metadata import version
from itertools import combinations
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from typing import NamedTuple

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from scipy import ndimage

from visium_hd_bin_to_cell import BIN_DIR, POSITIONS, write_tsv


class Tile(NamedTuple):
    id: str
    core: tuple
    context: tuple
    mask: np.ndarray
    offset: int
    counts: np.ndarray


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def read_grid(path):
    spec = json.loads(path.read_text(encoding="utf-8"))
    width, height = spec["image_size_xy"]
    step, halo, resize = (spec[key] for key in ("core_hires_px", "halo_hires_px", "upsample"))
    if any(type(value) is not int or value < 1 for value in (width, height, step, halo, resize)) or halo * 2 >= step:
        raise ValueError("Use positive integer image and grid sizes and a halo smaller than half a core.")
    cores = [(x, y, min(x + step, width), min(y + step, height))
             for y in range(0, height, step) for x in range(0, width, step)]
    tiles = {tuple(tile["core_xyxy"]): tile for tile in spec["tiles"]}
    if len(tiles) != len(spec["tiles"]) or set(cores) != tiles.keys() or len({tile["id"] for tile in tiles.values()}) != len(cores):
        raise ValueError("Tile cores must partition the entire image and have distinct IDs.")
    grid = []
    next_id = 0
    for core in cores:
        tile = tiles[core]
        x, y, right, bottom = core
        context = max(0, x - halo), max(0, y - halo), min(width, right + halo), min(height, bottom + halo)
        if tuple(tile["context_xyxy"]) != context:
            raise ValueError(f"Wrong context extent for tile {tile['id']}.")
        mask_path = path.parent / tile["context_mask"]
        if tile.get("mask_sha256") and digest(mask_path) != tile["mask_sha256"]:
            raise ValueError(f"Mask hash mismatch for tile {tile['id']}.")
        mask = np.load(mask_path, mmap_mode="r", allow_pickle=False)
        cl, ct, cr, cb = context
        if mask.shape != ((cb - ct) * resize, (cr - cl) * resize) or not np.issubdtype(mask.dtype, np.integer):
            raise ValueError(f"Wrong mask shape or type for tile {tile['id']}.")
        local_max = int(mask.max())
        if mask.min() < 0 or next_id + local_max > np.iinfo(np.uint32).max or local_max > mask.size:
            raise ValueError(f"Invalid local labels for tile {tile['id']}.")
        counts = np.bincount(mask.ravel().astype(np.intp, copy=False), minlength=local_max + 1)
        grid.append(Tile(tile["id"], core, context, mask, next_id, counts))
        next_id += local_max
    return grid, (width, height), step, halo, resize, next_id, spec.get("image_sha256")


def in_box(mask, context, box, resize):
    x, y, right, bottom = box
    cl, ct = context[:2]
    return mask[(y - ct) * resize:(bottom - ct) * resize, (x - cl) * resize:(right - cl) * resize]


def overlap_candidates(first, second, resize, min_shared, min_iou):
    _, _, a, first_mask, _, _ = first
    _, _, b, second_mask, _, _ = second
    x, y, xr, yb = box = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    if x >= xr or y >= yb:
        return 0, [], 0
    left, right = in_box(first_mask, a, box, resize).ravel(), in_box(second_mask, b, box, resize).ravel()
    shared = (left > 0) & (right > 0)
    keys, counts = np.unique((left[shared].astype(np.uint64) << 32) | right[shared].astype(np.uint64), return_counts=True)
    if not len(keys):
        return 0, [], 0
    left_count, right_count = (np.bincount(values.astype(np.intp, copy=False)) for values in (left, right))
    eligible = []
    left_hits, right_hits = Counter(), Counter()
    for key, pixels in zip(keys.tolist(), counts.tolist(), strict=True):
        i, j = key >> 32, key & 0xFFFFFFFF
        iou = float(pixels / (left_count[i] + right_count[j] - pixels))
        if pixels >= min_shared and iou >= min_iou:
            eligible.append((iou, pixels, i, j))
            left_hits[i] += 1
            right_hits[j] += 1
    pairs = [row for row in eligible if left_hits[row[2]] == right_hits[row[3]] == 1]
    return len(keys), pairs, len(eligible) - len(pairs)


def stitch(grid, resize, highest_id, min_shared, min_iou):
    pair_edges = []
    counts = Counter(dict.fromkeys(("overlapping_label_pairs", "below_threshold_pairs", "ambiguous_pairs", "merged",
                                    "already_linked", "same_tile_conflict"), 0))
    for first, second in combinations(grid, 2):
        intersecting, pairs, ambiguous = overlap_candidates(first, second, resize, min_shared, min_iou)
        counts["overlapping_label_pairs"] += intersecting
        counts["below_threshold_pairs"] += intersecting - len(pairs) - ambiguous
        counts["ambiguous_pairs"] += ambiguous
        pair_edges.extend((iou, shared, first.offset + i, second.offset + j, first.id, second.id)
                          for iou, shared, i, j in pairs)
    parents = list(range(highest_id + 1))
    member_tiles = {}

    def root(label):
        while label != parents[label]:
            parents[label] = parents[parents[label]]
            label = parents[label]
        return label

    decisions = []
    for iou, shared, i, j, first_id, second_id in sorted(pair_edges, key=lambda row: (-row[0], -row[1], row[2], row[3])):
        a, b = root(i), root(j)
        a_tiles, b_tiles = member_tiles.get(a, {first_id}), member_tiles.get(b, {second_id})
        if a == b:
            decision = "already_linked"
        elif a_tiles & b_tiles:
            decision = "same_tile_conflict"
        else:
            low, high = sorted((a, b))
            parents[high] = low
            member_tiles.pop(high, None)
            member_tiles[low] = a_tiles | b_tiles
            decision = "merged"
        counts[decision] += 1
        decisions.append((i, j, shared, iou, decision))
    lookup = np.fromiter((root(i) for i in range(highest_id + 1)), dtype=np.uint32, count=highest_id + 1)
    return lookup, decisions, dict(counts)


def bin_geometry(path, image_size, step, resize, scale, pitch):
    slots = pq.read_table(path, columns=list(POSITIONS), filters=[("in_tissue", "=", 1)])
    barcodes = slots["barcode"]
    if (barcodes.null_count or not slots.num_rows or pc.count_distinct(barcodes).as_py() != slots.num_rows
            or not pc.all(pc.starts_with(barcodes, "s_002um_")).as_py()):
        raise ValueError("Expected unique 2 µm barcodes for all in-tissue positions.")
    x, y = (slots[name].to_numpy() * scale + 0.5 for name in POSITIONS[2:])
    if not np.all(np.isfinite(x) & np.isfinite(y)):
        raise ValueError("Bin center coordinates must be finite.")
    width, height = image_size
    inside = (x >= 0) & (y >= 0) & (x < width) & (y < height)
    if not np.any(inside):
        raise ValueError("No in-tissue bin centers fall inside the registered H&E image.")
    tile = np.full(len(x), -1, dtype=np.int32)
    column, row = x[inside] // step, y[inside] // step
    tile[inside] = row * ((width + step - 1) // step) + column
    seam = np.full(len(x), np.nan, dtype=np.float64)
    xl, yt = column * step, row * step
    xr, yb = xl + step, yt + step
    distance = np.minimum.reduce((np.where(xl > 0, x[inside] - xl, np.inf),
                                  np.where(yt > 0, y[inside] - yt, np.inf),
                                  np.where(xr < width, xr - x[inside], np.inf),
                                  np.where(yb < height, yb - y[inside], np.inf)))
    seam[inside] = distance * pitch
    pixels = [np.full(len(x), -1, dtype=np.int64) for _ in range(2)]
    for indices, coord in zip(pixels, (x, y), strict=True):
        indices[inside] = np.floor(coord[inside] * resize).astype(np.int64)
    return slots, *pixels, tile, seam


def sample_nearest(mask, rows, columns, radius_px):
    if radius_px == 0:
        return mask[rows, columns]
    if not np.any(mask):
        return np.zeros(len(rows), dtype=np.uint32)
    distance, nearest = ndimage.distance_transform_edt(mask == 0, return_indices=True)
    closest = tuple(axis[rows, columns] for axis in nearest)
    return np.where(distance[rows, columns] <= radius_px, mask[closest], 0)


def run(outs, manifest, output, expand_um=2.0, min_shared=16, min_iou=0.5):
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    if not (np.isfinite(expand_um) and expand_um >= 0 and min_shared >= 1 and 0 < min_iou <= 1):
        raise ValueError("Use a finite nonnegative radius, at least one shared pixel and IoU in (0, 1].")
    spatial = outs / BIN_DIR / "spatial"
    factors = json.loads((spatial / "scalefactors_json.json").read_text(encoding="utf-8"))
    scale, mpp = (float(factors[key]) for key in ("tissue_hires_scalef", "microns_per_pixel"))
    if not (factors["bin_size_um"] == 2 and all(np.isfinite(v) and v > 0 for v in (scale, mpp))):
        raise ValueError("Expected positive scale and pixel size for Space Ranger 2 µm output.")
    pitch = mpp / scale
    grid, image_size, step, halo, resize, highest, image_sha = read_grid(manifest)
    registered = next((path for path in (spatial / "tissue_hires_image.png", outs / "spatial/tissue_hires_image.png")
                       if path.is_file()), None)
    if image_sha and registered is not None and digest(registered) != image_sha:
        raise ValueError("The segmentation and Space Ranger outs use different hires images.")
    if expand_um > halo * pitch:
        raise ValueError("Expansion must fit inside the configured tile halo.")
    lookup, decisions, pair_counts = stitch(grid, resize, highest, min_shared, min_iou)
    slots, columns, rows, owners, seam = bin_geometry(spatial / "tissue_positions.parquet", image_size, step, resize, scale, pitch)
    assembled = np.zeros((image_size[1] * resize, image_size[0] * resize), dtype=np.uint32)
    provisional, independent = (np.zeros(slots.num_rows, dtype=np.uint32) for _ in range(2))
    members = []
    whole_box = (0, 0, *image_size)
    for tile_id, core, context, mask, offset, counts in grid:
        block = in_box(mask, context, core, resize)
        active = np.bincount(block.ravel().astype(np.intp, copy=False), minlength=len(counts))
        in_box(assembled, whole_box, core, resize)[:] = np.where(block > 0, block.astype(np.uint32) + offset, 0)
        local_ids = np.flatnonzero(counts[1:]) + 1
        members.extend((tile_id, int(i), offset + int(i), int(lookup[offset + i]), int(active[i])) for i in local_ids)
    radius_px = expand_um * resize / pitch
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "stitched"
        stage.mkdir()
        final = np.lib.format.open_memmap(stage / "nuclei.npy", mode="w+", dtype=np.uint32, shape=assembled.shape)
        for owner, (_, core, context, mask, offset, _) in enumerate(grid):
            block = in_box(assembled, whole_box, core, resize)
            in_box(final, whole_box, core, resize)[:] = lookup[block]
            keep = np.flatnonzero(owners == owner)
            if not len(keep):
                continue
            y, x = rows[keep] - context[1] * resize, columns[keep] - context[0] * resize
            provisional[keep] = sample_nearest(in_box(assembled, whole_box, context, resize), y, x, radius_px)
            local = sample_nearest(mask, y, x, radius_px)
            independent[keep] = np.where(local > 0, local.astype(np.uint32) + offset, 0)
        final.flush()
        del final
        inside = owners >= 0
        nucleus = np.zeros(slots.num_rows, dtype=np.uint32)
        nucleus[inside] = lookup[assembled[rows[inside], columns[inside]]]
        cells = lookup[provisional]
        if np.any((nucleus > 0) & (nucleus != cells)) or np.any((provisional > 0) != (cells > 0)):
            raise ValueError("Expansion or relabeling changed a bin already inside a stitched nucleus.")
        changed = (independent > 0) != (cells > 0)
        # Bins sample their containing pixel, so allow one mask pixel of rounding at the seam.
        if np.any(changed & ~(seam <= expand_um + pitch / resize)):
            raise ValueError("Local-vs-global expansion changed assignment beyond the seam radius.")
        tiles = np.asarray([tile.id for tile in grid] + [""])
        table = pa.table({"barcode": slots["barcode"], "x_fullres": slots[POSITIONS[2]], "y_fullres": slots[POSITIONS[3]],
                          "inside_image": inside, "tile": tiles[owners], "seam_distance_um": seam,
                          "nucleus_id": nucleus, "unstitched_cell_id": independent,
                          "premerge_cell_id": provisional, "cell_id": cells})
        pq.write_table(table, stage / "assignments.parquet")
        write_tsv(stage / "components.tsv", ("tile", "local_nucleus_id", "provisional_id", "stitched_id", "core_pixels"), members)
        write_tsv(stage / "matches.tsv", ("provisional_a", "provisional_b", "overlap_pixels", "overlap_iou", "decision"), decisions)
        core_members = [record for record in members if record[4] > 0]
        core_sizes = Counter(record[3] for record in core_members)
        result = {
            "image_size_xy": image_size, "core_hires_px": step, "halo_hires_px": halo, "upsample": resize,
            "image_sha256": image_sha, "registered_outs_image_hash_verified": bool(image_sha and registered is not None),
            "manifest_sha256": digest(manifest), "script_sha256": digest(Path(__file__)),
            "environment": {"python": platform.python_version(),
                            **{name: version(name) for name in ("numpy", "scipy", "pyarrow", "h5py")}},
            "tiles": len(grid), "fullres_um_per_pixel": mpp, "hires_scale": scale, "mask_um_per_pixel": pitch / resize,
            "expand_um": expand_um, "min_overlap_pixels": min_shared, "min_overlap_iou": min_iou,
            "in_tissue_bins": slots.num_rows, "inside_image_bins": int(inside.sum()), "outside_image_bins": int((~inside).sum()),
            "bins_in_nucleus": int(np.count_nonzero(nucleus)), "bins_expanded": int(np.count_nonzero(cells)),
            "bins_expanded_unstitched": int(np.count_nonzero(independent)),
            "local_vs_stitched_assignment_support_changed_bins": int(changed.sum()),
            "bin_labels_unstitched": int(np.count_nonzero(np.unique(independent))),
            "bin_labels_premerge": int(np.count_nonzero(np.unique(provisional))),
            "bin_labels_stitched": int(np.count_nonzero(np.unique(cells))),
            "local_nuclei": len(members), "pair_decisions": pair_counts,
            "local_nuclei_with_core_pixels": len(core_members), "stitched_nuclei_with_core_pixels": len(core_sizes),
            "stitched_nuclei_with_multiple_core_parts": sum(size > 1 for size in core_sizes.values()),
            "core_owner": "one disjoint half-open core per in-frame bin; nearest seed evaluated with a halo",
            "comparison": "unique reciprocal overlap partner above both cutoffs; no duplicate tile inside a stitched component",
            "checks": {"unique_in_tissue_barcodes": True, "outside_image_bins_retained_unassigned": True,
                       "canonicalization_preserves_assignment_support": True, "nuclear_bin_ownership_unchanged_by_expansion": True,
                       "support_changes_within_expansion_plus_one_mask_pixel_of_internal_seam": True},
        }
        (stage / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outs", type=Path, required=True, help="Extracted Space Ranger output directory")
    parser.add_argument("--tiles", type=Path, required=True, help="Segmentation manifest with context masks")
    parser.add_argument("--outdir", type=Path, required=True, help="New directory for assignments and seam audit")
    parser.add_argument("--expand-um", type=float, default=2.0)
    parser.add_argument("--min-overlap-pixels", type=int, default=16)
    parser.add_argument("--min-overlap-iou", type=float, default=0.5)
    args = parser.parse_args()
    try:
        result = run(args.outs, args.tiles, args.outdir, args.expand_um, args.min_overlap_pixels, args.min_overlap_iou)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
