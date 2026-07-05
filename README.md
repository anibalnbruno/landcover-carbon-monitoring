# Land Cover Baseline & Change Monitoring for Carbon Projects
### Luján, Buenos Aires, Argentina — Sentinel-2, Random Forest, NDVI time series

![Land cover 2021 vs 2026](outputs/fig2_landcover_2021_2026.png)

Carbon farming and nature-based projects need **defensible baseline and
ongoing land-cover mapping** for their project areas. This repository
implements a complete, reproducible workflow — the kind of baseline and
monitoring evidence that carbon certification schemes require from project
proponents — over a peri-urban agricultural landscape in Luján, Buenos Aires
(≈28,600 ha):

📄 **[Read the full case study (PDF)](outputs/case_study.pdf)**

1. **Cloud-free summer composites** — Sentinel-2 L2A medians (SCL-masked),
   baseline 2020/21 vs current 2025/26, streamed directly from AWS COGs
   (no bulk download).
2. **Supervised classification** — Random Forest (300 trees) over 6 spectral
   bands + NDVI/NDWI/NDBI; 6 land-cover classes.
3. **Independent validation** — 30% random holdout (OA 87.0%, kappa 0.843)
   **plus** a spatially blocked 5-km cross-validation (OA 81.6% ± 3.9%,
   kappa 0.77), reported together because random pixel splits are optimistic
   under spatial autocorrelation (see `outputs/validation.json`).
4. **Change statistics** — full change matrix (ha) and per-parcel area
   breakdown for six example project parcels.
5. **Monthly NDVI time series 2019–2026** per land-cover class — clearly
   capturing the 2022–23 La Niña drought.

A [Google Earth Engine version](gee/landcover_lujan.js) of the full pipeline
is included.

## Method notes & assumptions
- Reference labels are derived from **ESA WorldCover 2021** (10 m), remapped
  to 6 project classes and filtered to homogeneous 3×3 cores. For an
  operational engagement these would be replaced/refined with photo-interpreted
  or field reference data — the validation design stays the same.
- The RF model is trained on the baseline composite and **transferred** to the
  2025/26 composite (both are same-season BOA reflectance medians); the
  transferred map was visually audited.
- Example parcels are illustrative project boundaries, not cadastral data.
- **Radiometric comparability across dates** was verified empirically
  (post-2022 BOA offset is harmonised by Earth Search; water-target NIR
  differs by 35 DN, grassland median NDVI 0.550 vs 0.548) —
  see `src/check_radiometry.py`.
- In an operational engagement, the accuracy assessment would follow the
  good-practice protocol of Olofsson et al. (2014), with independent,
  design-based reference samples.

## Stack
Python · rasterio · pystac-client · scikit-learn · geopandas · matplotlib ·
QGIS (cartography) · Google Earth Engine (JS)

## Reproduce
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cd src
python step01_composites.py   # ~15 min (streams from AWS)
python step02_training.py
python step03_classify.py
python step04_ndvi_series.py  # ~15 min
python step05_figures.py
```

## Outputs
| File | Description |
|---|---|
| `outputs/fig1_study_area.png` | True-colour composite + project parcels |
| `outputs/fig2_landcover_2021_2026.png` | Classified maps, both dates |
| `outputs/fig3_ndvi_timeseries.png` | Monthly NDVI by class, 2019–2026 |
| `outputs/fig4_validation.png` | Confusion matrix, OA, kappa |
| `outputs/fig5_parcel_stats.png` | Per-parcel land cover, both dates |
| `outputs/validation.json` | Full validation metrics |
| `outputs/change_matrix_ha.json` | Class-to-class change (ha) |
| `outputs/parcel_stats.json` | Per-parcel areas by class and date |

---
**Anibal Nicolas Bruno** — Environmental Information Science ·
GIS & Remote Sensing · [Upwork profile](https://www.upwork.com/freelancers/~01b27a4a72f03ee63f)
