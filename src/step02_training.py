"""Step 02 — Reference data from ESA WorldCover 2021 + demo project parcels.

Reference labels are derived from ESA WorldCover 2021 (10 m) resampled to the
project grid, filtered to spectrally homogeneous cores (3x3 uniform windows)
to reduce boundary noise. This is documented as an assumption in the report.
"""
import json
import numpy as np
import rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling

import config as C
import s2utils as U


def worldcover_on_grid():
    shp = U.shape10()
    prof = U.grid_profile(shp)
    with rasterio.open(C.WORLDCOVER_URL) as src:
        with WarpedVRT(src, crs=prof["crs"], transform=prof["transform"],
                       width=prof["width"], height=prof["height"],
                       resampling=Resampling.nearest) as vrt:
            wc = vrt.read(1)
    labels = np.zeros_like(wc, dtype="uint8")
    for code, cls in C.WC_TO_CLASS.items():
        labels[wc == code] = cls
    return labels


def uniform_core(labels):
    """Keep only pixels whose 3x3 neighborhood has a single class."""
    ok = np.ones_like(labels, dtype=bool)
    c = labels[1:-1, 1:-1]
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ok[1:-1, 1:-1] &= labels[1 + dy:labels.shape[0] - 1 + dy,
                                     1 + dx:labels.shape[1] - 1 + dx] == c
    ok[[0, -1], :] = False
    ok[:, [0, -1]] = False
    return ok & (labels > 0)


def sample(labels, core):
    rng = np.random.default_rng(C.SEED)
    rows, cols, ys = [], [], []
    for cls in C.CLASS_NAMES:
        r, c = np.where(core & (labels == cls))
        n = min(len(r), C.SAMPLES_PER_CLASS)
        if n == 0:
            print(f"  WARNING: no samples for class {cls}")
            continue
        idx = rng.choice(len(r), n, replace=False)
        rows.append(r[idx]); cols.append(c[idx]); ys.append(np.full(n, cls))
        print(f"  class {cls} ({C.CLASS_NAMES[cls]}): {n} samples")
    return np.concatenate(rows), np.concatenate(cols), np.concatenate(ys)


def demo_parcels():
    """Six illustrative project parcels (fractions of AOI, rural areas)."""
    w, s, e, n = U.utm_bounds()
    W, H = e - w, n - s
    boxes = {  # (x0, y0, x1, y1) as fractions from SW corner
        "Parcel A": (0.55, 0.14, 0.68, 0.30),
        "Parcel B": (0.72, 0.20, 0.88, 0.34),
        "Parcel C": (0.62, 0.55, 0.76, 0.70),
        "Parcel D": (0.80, 0.58, 0.95, 0.74),
        "Parcel E": (0.08, 0.10, 0.22, 0.26),
        "Parcel F": (0.36, 0.82, 0.52, 0.95),
    }
    feats = []
    for name, (x0, y0, x1, y1) in boxes.items():
        ring = [[w + x0 * W, s + y0 * H], [w + x1 * W, s + y0 * H],
                [w + x1 * W, s + y1 * H], [w + x0 * W, s + y1 * H],
                [w + x0 * W, s + y0 * H]]
        feats.append({"type": "Feature", "properties": {"name": name},
                      "geometry": {"type": "Polygon", "coordinates": [ring]}})
    gj = {"type": "FeatureCollection",
          "crs": {"type": "name", "properties": {"name": f"EPSG:{C.EPSG_UTM}"}},
          "features": feats}
    (C.DATA / "parcels.geojson").write_text(json.dumps(gj))
    print(f"  -> parcels.geojson ({len(feats)} parcels)")


if __name__ == "__main__":
    print("WorldCover -> project grid...")
    labels = worldcover_on_grid()
    core = uniform_core(labels)
    print(f"core pixels: {core.sum():,} / {labels.size:,}")
    r, c, y = sample(labels, core)
    np.savez(C.DATA / "training.npz", rows=r, cols=c, labels=y)
    prof = U.grid_profile(U.shape10()) | {"count": 1, "dtype": "uint8", "nodata": 0}
    with rasterio.open(C.DATA / "worldcover_classes.tif", "w", **prof) as dst:
        dst.write(labels, 1)
    demo_parcels()
    print("DONE step02")
