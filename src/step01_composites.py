"""Step 01 — Cloud-free summer median composites (baseline & current)."""
import numpy as np
import rasterio

import config as C
import s2utils as U


def build_composite(period_name, date_range):
    items = U.search_items(date_range, C.MAX_CLOUD_COMPOSITE)[: C.N_SCENES]
    print(f"[{period_name}] {len(items)} scenes:",
          [f"{it.id.split('_')[2]}({it.properties['eo:cloud_cover']:.0f}%)" for it in items])
    shp = U.shape10()
    stacks = []
    for it in items:
        print("  reading", it.id, flush=True)
        stacks.append(U.scene_stack(it, shp))
    cube = np.stack(stacks)                       # (scene, band, h, w)
    comp = np.nanmedian(cube, axis=0)             # (band, h, w)
    n_valid = np.sum(~np.isnan(cube[:, 0]), axis=0)
    print(f"  valid obs per pixel: min={n_valid.min()} median={np.median(n_valid):.0f}")

    profile = U.grid_profile(shp) | {"count": len(C.ALL_BANDS), "dtype": "float32",
                                     "nodata": np.nan}
    path = C.DATA / f"composite_{period_name}.tif"
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(comp.astype("float32"))
        dst.descriptions = tuple(C.ALL_BANDS)
    print(f"  -> {path.name}  {comp.shape}")


if __name__ == "__main__":
    for name, rng in C.PERIODS.items():
        build_composite(name, rng)
    print("DONE step01")
