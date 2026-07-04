TITLE (Upwork portfolio item):
Land Cover Baseline & Change Monitoring for Carbon Projects — Sentinel-2 + Random Forest

ROLE: GIS / Remote Sensing Analyst (self-directed case study)

DESCRIPTION:
Carbon projects need defensible baseline and monitoring maps of their parcels. I built a complete, reproducible pipeline over a 28,600-ha agricultural landscape in Luján, Argentina:

• Cloud-free Sentinel-2 summer composites (baseline 2020/21 vs current 2025/26), streamed from AWS — no bulk downloads, portable to any site worldwide.
• Random Forest land-cover classification (6 classes) with an independent accuracy assessment: 87.0% overall accuracy, Cohen's kappa 0.843 on 3,418 test points.
• Change matrix and per-parcel area accounting (largest transitions: cropland -> grassland / pasture, 3,057 ha; grassland / pasture -> cropland, 1,999 ha; trees / woodland -> cropland, 1,065 ha).
• Monthly NDVI time series 2019–2026 per land-cover class, capturing the 2022–23 drought and recovery.
• Implemented twice: Python (rasterio, scikit-learn) and Google Earth Engine (JavaScript) — code on GitHub.

SKILLS TAGS: GIS · Remote Sensing · QGIS · Google Earth Engine · Python · Sentinel-2 · Land Cover Classification · NDVI · Carbon Projects
