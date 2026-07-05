"""Radiometric comparability check between the two composites.

Sentinel-2 processing baseline >= 04.00 (post-Jan-2022) adds a +1000 DN
offset to L2A. Earth Search harmonises it (earthsearch:boa_offset_applied),
which this script verifies empirically over stable targets.
"""
import numpy as np
import rasterio

import config as C

BANDS = C.ALL_BANDS

if __name__ == "__main__":
    stats = {}
    for name in C.PERIODS:
        with rasterio.open(C.DATA / f"composite_{name}.tif") as src:
            comp = src.read()
        with rasterio.open(C.DATA / f"landcover_{name}.tif") as src:
            lc = src.read(1)
        water = lc == 6
        stats[name] = {b: float(np.nanmedian(comp[i][water]))
                       for i, b in enumerate(BANDS)}
        ndvi = (comp[3] - comp[2]) / (comp[3] + comp[2] + 1e-6)
        stats[name]["grass_ndvi"] = float(np.nanmedian(ndvi[lc == 2]))
        print(name, {k: round(v, 1) for k, v in stats[name].items()})
    a, b = stats.values()
    d = abs(b["nir"] - a["nir"])
    print(f"NIR-over-water difference: {d:.0f} DN "
          f"({'comparable' if d < 300 else 'OFFSET PROBLEM'})")
