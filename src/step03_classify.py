"""Step 03 — Random Forest classification, validation and change statistics.

The model is trained on the 2021 baseline composite against reference points
derived from ESA WorldCover 2021, validated on an independent 30% holdout,
then transferred to the 2025/26 composite (both are BOA reflectance medians
of the same season). The transfer is visually audited (see report).
"""
import json
import numpy as np
import rasterio
from rasterio.features import rasterize
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, cohen_kappa_score,
                             confusion_matrix, classification_report)
from sklearn.model_selection import train_test_split

import config as C
import s2utils as U

FEAT_NAMES = C.ALL_BANDS + ["NDVI", "NDWI", "NDBI"]


def features(comp):
    """comp: (bands, h, w) -> (feat, h, w). Adds NDVI, NDWI, NDBI."""
    b = {name: comp[i] for i, name in enumerate(C.ALL_BANDS)}
    eps = 1e-6
    ndvi = (b["nir"] - b["red"]) / (b["nir"] + b["red"] + eps)
    ndwi = (b["green"] - b["nir"]) / (b["green"] + b["nir"] + eps)
    ndbi = (b["swir16"] - b["nir"]) / (b["swir16"] + b["nir"] + eps)
    return np.concatenate([comp, ndvi[None], ndwi[None], ndbi[None]])


def classify(feat, model):
    f2d = feat.reshape(feat.shape[0], -1).T
    valid = ~np.isnan(f2d).any(axis=1)
    pred = np.zeros(f2d.shape[0], dtype="uint8")
    pred[valid] = model.predict(f2d[valid])
    return pred.reshape(feat.shape[1:])


def main():
    tr = np.load(C.DATA / "training.npz")
    comps = {}
    for name in C.PERIODS:
        with rasterio.open(C.DATA / f"composite_{name}.tif") as src:
            comps[name] = features(src.read())

    # ----- train / validate on baseline ------------------------------------
    X = comps["baseline_2021"][:, tr["rows"], tr["cols"]].T
    y = tr["labels"]
    ok = ~np.isnan(X).any(axis=1)
    X, y = X[ok], y[ok]
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=C.TEST_FRACTION, stratify=y, random_state=C.SEED)
    rf = RandomForestClassifier(n_estimators=C.RF_TREES, n_jobs=-1,
                                random_state=C.SEED)
    rf.fit(Xtr, ytr)
    pred = rf.predict(Xte)
    names = [C.CLASS_NAMES[k] for k in sorted(C.CLASS_NAMES)]
    metrics = {
        "overall_accuracy": round(float(accuracy_score(yte, pred)), 4),
        "kappa": round(float(cohen_kappa_score(yte, pred)), 4),
        "n_train": int(len(ytr)), "n_test": int(len(yte)),
        "confusion_matrix": confusion_matrix(yte, pred).tolist(),
        "class_names": names,
        "report": classification_report(yte, pred, target_names=names,
                                        output_dict=True),
        "feature_importances": dict(zip(FEAT_NAMES,
                                        np.round(rf.feature_importances_, 4))),
    }
    # Spatially blocked validation (5-km blocks): random pixel splits are
    # optimistic under spatial autocorrelation; report both for transparency.
    from sklearn.model_selection import GroupShuffleSplit
    blocks = (tr["rows"][ok] // 500) * 100 + (tr["cols"][ok] // 500)
    gss = GroupShuffleSplit(n_splits=3, test_size=C.TEST_FRACTION,
                            random_state=C.SEED)
    b_oa, b_kp = [], []
    for tri, tei in gss.split(X, y, groups=blocks):
        m = RandomForestClassifier(n_estimators=C.RF_TREES, n_jobs=-1,
                                   random_state=C.SEED).fit(X[tri], y[tri])
        pp = m.predict(X[tei])
        b_oa.append(float(accuracy_score(y[tei], pp)))
        b_kp.append(float(cohen_kappa_score(y[tei], pp)))
    metrics["blocked_cv_5km"] = {
        "overall_accuracy_mean": round(sum(b_oa) / 3, 4),
        "overall_accuracy_std": round((sum((x - sum(b_oa)/3)**2 for x in b_oa)/3)**.5, 4),
        "kappa_mean": round(sum(b_kp) / 3, 4),
        "n_splits": 3, "block_size_m": 5000,
    }
    (C.OUT / "validation.json").write_text(json.dumps(metrics, indent=1))
    print(f"OA={metrics['overall_accuracy']:.3f} kappa={metrics['kappa']:.3f} "
          f"| blocked 5km OA={metrics['blocked_cv_5km']['overall_accuracy_mean']:.3f}")

    # ----- classify both dates ---------------------------------------------
    prof = U.grid_profile(U.shape10()) | {"count": 1, "dtype": "uint8", "nodata": 0}
    maps = {}
    for name, feat in comps.items():
        lc = classify(feat, rf)
        maps[name] = lc
        with rasterio.open(C.DATA / f"landcover_{name}.tif", "w", **prof) as dst:
            dst.write(lc, 1)
            dst.write_colormap(1, {k: tuple(int(C.CLASS_COLORS[k][i:i+2], 16)
                               for i in (1, 3, 5)) for k in C.CLASS_COLORS})
        print(f"classified {name}")

    # ----- change matrix (ha) ----------------------------------------------
    a, b = maps["baseline_2021"], maps["current_2026"]
    ha = (C.RES * C.RES) / 10_000
    change = {}
    for k1 in C.CLASS_NAMES:
        for k2 in C.CLASS_NAMES:
            n = int(np.sum((a == k1) & (b == k2)))
            if n:
                change[f"{C.CLASS_NAMES[k1]} -> {C.CLASS_NAMES[k2]}"] = round(n * ha, 1)
    (C.OUT / "change_matrix_ha.json").write_text(json.dumps(change, indent=1))

    # ----- per-parcel statistics -------------------------------------------
    gj = json.loads((C.DATA / "parcels.geojson").read_text())
    shapes_by_name = {f["properties"]["name"]: f["geometry"] for f in gj["features"]}
    rows = []
    for pname, geom in shapes_by_name.items():
        mask = rasterize([(geom, 1)], out_shape=a.shape,
                         transform=prof["transform"]).astype(bool)
        rec = {"parcel": pname, "area_ha": round(mask.sum() * ha, 1)}
        for period, lc in (("2021", a), ("2026", b)):
            for k, nm in C.CLASS_NAMES.items():
                rec[f"{nm} {period} (ha)"] = round(np.sum(lc[mask] == k) * ha, 1)
        rows.append(rec)
    (C.OUT / "parcel_stats.json").write_text(json.dumps(rows, indent=1))
    print("DONE step03")


if __name__ == "__main__":
    main()
