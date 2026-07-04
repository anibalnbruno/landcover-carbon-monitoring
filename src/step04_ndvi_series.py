"""Step 04 — Monthly NDVI time series 2019–2026 per land-cover class.

One lowest-cloud scene per month, read at 20 m (COG overview), SCL-masked.
Class strata come from the 2021 baseline map (downsampled, nearest).
"""
import json
import numpy as np
import pandas as pd
import rasterio

import config as C
import s2utils as U


def month_ranges():
    dates = pd.period_range(C.TS_START, C.TS_END, freq="M")
    return [(str(p.start_time.date()), str(p.end_time.date())) for p in dates]


def process_month(args):
    start, end = args
    rec = {"month": start[:7]}
    try:
        items = U.search_items((start, end), C.MAX_CLOUD_TS)
        if not items:
            return rec
        it = items[0]  # lowest cloud
        h, w = U.shape10()
        shp20 = (h // 2, w // 2)
        with rasterio.open(C.DATA / "landcover_baseline_2021.tif") as src:
            lc20 = src.read(1, out_shape=shp20)
        scl = U.read_asset(it, "scl", out_shape=shp20)
        red = U.read_asset(it, "red", out_shape=shp20).astype("float32")
        nir = U.read_asset(it, "nir", out_shape=shp20).astype("float32")
        valid = np.isin(scl, list(C.SCL_KEEP)) & (red > 0) & (nir > 0)
        ndvi = np.where(valid, (nir - red) / (nir + red + 1e-6), np.nan)
        rec["scene"] = it.id
        rec["cloud"] = round(it.properties["eo:cloud_cover"], 1)
        for k in C.CLASS_NAMES:
            sel = (lc20 == k) & valid
            rec[C.CLASS_NAMES[k]] = (round(float(np.nanmean(ndvi[sel])), 4)
                                     if sel.sum() > 50 else None)
    except Exception as exc:  # network hiccup on one scene: skip month
        rec["error"] = str(exc)[:80]
    print(rec.get("month"), rec.get("scene", "no scene"), flush=True)
    return rec


def main():
    from multiprocessing import Pool
    months = month_ranges()
    with Pool(6) as pool:
        rows = pool.map(process_month, months)
    rows.sort(key=lambda r: r["month"])
    pd.DataFrame(rows).to_csv(C.OUT / "ndvi_monthly_by_class.csv", index=False)
    print("DONE step04")


if __name__ == "__main__":
    main()
