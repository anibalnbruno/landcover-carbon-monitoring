"""Project configuration — Land Cover Baseline & Change Monitoring, Luján (AR).

Author: Anibal Nicolas Bruno
Data: Sentinel-2 L2A (Earth Search STAC, AWS), ESA WorldCover 2021 v200.
"""
from pathlib import Path

# ---------------------------------------------------------------- paths ----
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
LOGS = ROOT / "logs"
for d in (DATA, OUT, LOGS):
    d.mkdir(exist_ok=True)

# ------------------------------------------------------------------ AOI ----
# Rural / peri-urban belt around Luján, Buenos Aires, Argentina.
# Fully contained in Sentinel-2 tile 21HUB (EPSG:32721).
AOI_WGS84 = (-59.16, -34.66, -58.98, -34.51)  # W, S, E, N
EPSG_UTM = 32721
TILE = "21HUB"
RES = 10  # m

# ---------------------------------------------------------------- STAC -----
STAC_URL = "https://earth-search.aws.element84.com/v1"
COLLECTION = "sentinel-2-l2a"
WORLDCOVER_URL = (
    "https://esa-worldcover.s3.eu-central-1.amazonaws.com/"
    "v200/2021/map/ESA_WorldCover_10m_2021_v200_S36W060_Map.tif"
)

# ------------------------------------------------------------- periods -----
PERIODS = {
    "baseline_2021": ("2020-12-01", "2021-02-28"),
    "current_2026": ("2025-12-01", "2026-02-28"),
}
MAX_CLOUD_COMPOSITE = 15   # % scene cloud cover for composites
N_SCENES = 8               # lowest-cloud scenes per composite

# NDVI time series
TS_START, TS_END = "2019-01-01", "2026-06-30"
MAX_CLOUD_TS = 40

# ---------------------------------------------------------------- bands ----
BANDS_10 = ["blue", "green", "red", "nir"]
BANDS_20 = ["swir16", "swir22"]
ALL_BANDS = BANDS_10 + BANDS_20
# SCL classes to KEEP (4 veg, 5 not-veg, 6 water, 7 unclassified)
SCL_KEEP = {4, 5, 6, 7}

# -------------------------------------------------------------- classes ----
# Target legend (WorldCover code -> project class id)
WC_TO_CLASS = {
    10: 1,  # Tree cover            -> Trees / woodland
    20: 2,  # Shrubland             -> Grassland / pasture
    30: 2,  # Grassland             -> Grassland / pasture
    40: 3,  # Cropland              -> Cropland
    50: 4,  # Built-up              -> Built-up
    60: 5,  # Bare / sparse         -> Bare soil
    80: 6,  # Permanent water       -> Water
    90: 2,  # Herbaceous wetland    -> Grassland / pasture
}
CLASS_NAMES = {
    1: "Trees / woodland",
    2: "Grassland / pasture",
    3: "Cropland",
    4: "Built-up",
    5: "Bare soil",
    6: "Water",
}
CLASS_COLORS = {
    1: "#1b6b34",
    2: "#a8d26d",
    3: "#e0c368",
    4: "#c2453b",
    5: "#b9a08c",
    6: "#3a7bd5",
}
SAMPLES_PER_CLASS = 2000
TEST_FRACTION = 0.30
RF_TREES = 300
SEED = 42
