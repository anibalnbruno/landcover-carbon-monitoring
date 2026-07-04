"""Build the QGIS project (landcover.qgz) — run with system python3 (PyQGIS).

Usage:  python3 qgis/build_project.py
"""
import sys
from pathlib import Path

from qgis.core import (QgsApplication, QgsProject, QgsRasterLayer,
                       QgsVectorLayer, QgsCoordinateReferenceSystem)

ROOT = Path(__file__).resolve().parents[1]

qgs = QgsApplication([], False)
qgs.initQgis()

project = QgsProject.instance()
project.setCrs(QgsCoordinateReferenceSystem("EPSG:32721"))
project.setTitle("Land Cover Baseline & Change — Lujan carbon-project demo")

layers = [
    ("Parcels (demo)", ROOT / "data/parcels.geojson", "vector", None),
    ("Land cover 2025/26", ROOT / "data/landcover_current_2026.tif", "raster",
     ROOT / "qgis/landcover_style.qml"),
    ("Land cover 2020/21", ROOT / "data/landcover_baseline_2021.tif", "raster",
     ROOT / "qgis/landcover_style.qml"),
    ("Sentinel-2 2025/26 (bands)", ROOT / "data/composite_current_2026.tif",
     "raster", None),
]
for name, path, kind, style in layers:
    if not path.exists():
        print("skip (missing):", path.name); continue
    lyr = (QgsRasterLayer(str(path), name) if kind == "raster"
           else QgsVectorLayer(str(path), name, "ogr"))
    if not lyr.isValid():
        print("INVALID:", name); continue
    if style:
        lyr.loadNamedStyle(str(style))
    project.addMapLayer(lyr)
    print("added:", name)

out = ROOT / "qgis/landcover_lujan.qgz"
project.write(str(out))
print("->", out)
qgs.exitQgis()
