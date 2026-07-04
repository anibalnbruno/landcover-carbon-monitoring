"""Shared helpers: STAC search, windowed COG reads, cloud masking."""
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from pystac_client import Client

import config as C

_UTM_BOUNDS = None


def utm_bounds():
    """AOI bounds in the tile UTM CRS, snapped to the 10 m grid."""
    global _UTM_BOUNDS
    if _UTM_BOUNDS is None:
        w, s, e, n = transform_bounds("EPSG:4326", f"EPSG:{C.EPSG_UTM}", *C.AOI_WGS84)
        snap = lambda v, up: (np.ceil(v / 10) if up else np.floor(v / 10)) * 10
        _UTM_BOUNDS = (snap(w, False), snap(s, False), snap(e, True), snap(n, True))
    return _UTM_BOUNDS


def search_items(datetime_range, max_cloud, tile=C.TILE):
    cat = Client.open(C.STAC_URL)
    s = cat.search(
        collections=[C.COLLECTION],
        bbox=list(C.AOI_WGS84),
        datetime=f"{datetime_range[0]}/{datetime_range[1]}",
        query={"eo:cloud_cover": {"lt": max_cloud}},
    )
    items = [it for it in s.items() if it.id.split("_")[1] == tile]
    items.sort(key=lambda it: it.properties["eo:cloud_cover"])
    return items


def read_asset(item, asset, out_shape=None):
    """Windowed read of one asset over the AOI (native grid, EPSG:32721)."""
    href = item.assets[asset].href
    w, s, e, n = utm_bounds()
    with rasterio.open(href) as src:
        win = from_bounds(w, s, e, n, transform=src.transform)
        data = src.read(1, window=win, out_shape=out_shape, boundless=True,
                        fill_value=0, resampling=rasterio.enums.Resampling.bilinear
                        if asset != "scl" else rasterio.enums.Resampling.nearest)
    return data


def scene_stack(item, shape10):
    """Read all bands + SCL for one scene, masked to valid pixels. Returns
    float32 array (bands, h, w) with NaN where cloudy/invalid."""
    h, w = shape10
    scl = read_asset(item, "scl", out_shape=(h, w))
    valid = np.isin(scl, list(C.SCL_KEEP))
    layers = []
    for b in C.ALL_BANDS:
        arr = read_asset(item, b, out_shape=(h, w)).astype("float32")
        arr[(arr == 0) | ~valid] = np.nan
        layers.append(arr)
    return np.stack(layers)


def grid_profile(shape10):
    w, s, e, n = utm_bounds()
    transform = rasterio.transform.from_origin(w, n, C.RES, C.RES)
    return {
        "driver": "GTiff", "height": shape10[0], "width": shape10[1],
        "crs": f"EPSG:{C.EPSG_UTM}", "transform": transform,
        "compress": "deflate", "tiled": True,
    }


def shape10():
    w, s, e, n = utm_bounds()
    return int((n - s) / C.RES), int((e - w) / C.RES)
