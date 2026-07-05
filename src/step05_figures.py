"""Step 05 — Publication-quality figures for the case study."""
import json
import numpy as np
import pandas as pd
import rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch, Rectangle, FancyArrow

import config as C
import s2utils as U

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.titlesize": 11, "axes.titleweight": "bold",
    "figure.dpi": 200, "savefig.bbox": "tight", "savefig.facecolor": "white",
})
CREDIT = ("Data: Sentinel-2 L2A (ESA/Copernicus via Earth Search) · "
          "Reference: ESA WorldCover 2021 · EPSG:32721 · "
          "Analysis: A. N. Bruno")


def cmap_norm():
    ks = sorted(C.CLASS_NAMES)
    cmap = ListedColormap([C.CLASS_COLORS[k] for k in ks])
    norm = BoundaryNorm([k - .5 for k in ks] + [ks[-1] + .5], len(ks))
    return cmap, norm


def legend_handles():
    return [Patch(facecolor=C.CLASS_COLORS[k], edgecolor="k", linewidth=.3,
                  label=C.CLASS_NAMES[k]) for k in sorted(C.CLASS_NAMES)]


def add_scalebar(ax, ext, km=5):
    x0, x1, y0, y1 = ext
    bx = x0 + (x1 - x0) * 0.05
    by = y0 + (y1 - y0) * 0.045
    ax.add_patch(Rectangle((bx, by), km * 1000, (y1 - y0) * 0.012,
                           facecolor="k", edgecolor="k", zorder=6))
    ax.text(bx + km * 500, by + (y1 - y0) * 0.022, f"{km} km",
            ha="center", fontsize=7.5, zorder=6)


def add_north(ax, ext):
    x0, x1, y0, y1 = ext
    x = x1 - (x1 - x0) * 0.055
    y = y1 - (y1 - y0) * 0.13
    ax.add_patch(FancyArrow(x, y, 0, (y1 - y0) * 0.055, width=(x1 - x0) * 0.008,
                            head_width=(x1 - x0) * 0.025, facecolor="k", zorder=6))
    ax.text(x, y1 - (y1 - y0) * 0.035, "N", ha="center", fontsize=9,
            fontweight="bold", zorder=6)


def draw_parcels(ax, lw=1.2, label=True):
    gj = json.loads((C.DATA / "parcels.geojson").read_text())
    for f in gj["features"]:
        xs, ys = zip(*f["geometry"]["coordinates"][0])
        ax.plot(xs, ys, color="white", lw=lw + 1.2, zorder=5)
        ax.plot(xs, ys, color="#111111", lw=lw, zorder=5)
        if label:
            ax.text(np.mean(xs[:-1]), np.mean(ys[:-1]),
                    f["properties"]["name"].replace("Parcel ", ""),
                    ha="center", va="center", fontsize=10, fontweight="bold",
                    zorder=6, path_effects=[
                        matplotlib.patheffects.withStroke(linewidth=2.4,
                                                          foreground="white")])


def rgb_stretch(comp, lo=2, hi=98):
    rgb = np.stack([comp[C.ALL_BANDS.index(b)] for b in ("red", "green", "blue")])
    out = np.zeros_like(rgb)
    for i in range(3):
        a, b = np.nanpercentile(rgb[i], [lo, hi])
        out[i] = np.clip((rgb[i] - a) / (b - a), 0, 1)
    return np.moveaxis(out, 0, -1)


def extent():
    w, s, e, n = U.utm_bounds()
    return (w, e, s, n)


# ------------------------------------------------------------- figure 1 ----
def fig_study_area():
    with rasterio.open(C.DATA / "composite_current_2026.tif") as src:
        comp = src.read()
    ext = extent()
    fig, ax = plt.subplots(figsize=(8.2, 7.2))
    ax.imshow(rgb_stretch(comp), extent=ext, interpolation="bilinear")
    draw_parcels(ax)
    add_scalebar(ax, ext); add_north(ax, ext)
    ax.set_title("Study area — Luján, Buenos Aires, Argentina\n"
                 "Sentinel-2 true colour composite (summer 2025/26) "
                 "with example project parcels")
    ax.set_xlabel("Easting (m)"); ax.set_ylabel("Northing (m)")
    ax.ticklabel_format(style="plain")
    fig.text(0.5, -0.01, CREDIT, ha="center", fontsize=6.5, color="0.4")
    fig.savefig(C.OUT / "fig1_study_area.png")
    plt.close(fig)
    print("fig1 ok")


# ------------------------------------------------------------- figure 2 ----
def fig_landcover():
    maps = {}
    for name in C.PERIODS:
        with rasterio.open(C.DATA / f"landcover_{name}.tif") as src:
            maps[name] = src.read(1)
    cmap, norm = cmap_norm()
    ext = extent()
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.6))
    titles = {"baseline_2021": "Baseline — summer 2020/21",
              "current_2026": "Current — summer 2025/26"}
    for ax, (name, lc) in zip(axes, maps.items()):
        ax.imshow(np.ma.masked_equal(lc, 0), cmap=cmap, norm=norm, extent=ext,
                  interpolation="nearest")
        draw_parcels(ax, lw=1.0)
        add_scalebar(ax, ext)
        ax.set_title(titles[name])
        ax.set_xticks([]); ax.set_yticks([])
    add_north(axes[1], ext)
    fig.legend(handles=legend_handles(), loc="lower center", ncol=6, frameon=False,
               bbox_to_anchor=(0.5, -0.035))
    fig.suptitle("Land cover classification — Random Forest on Sentinel-2 "
                 "summer composites", fontweight="bold", y=0.98)
    fig.text(0.5, -0.075, CREDIT, ha="center", fontsize=6.5, color="0.4")
    fig.savefig(C.OUT / "fig2_landcover_2021_2026.png")
    plt.close(fig)
    print("fig2 ok")


# ------------------------------------------------------------- figure 3 ----
def fig_ndvi():
    df = pd.read_csv(C.OUT / "ndvi_monthly_by_class.csv", parse_dates=["month"])
    fig, ax = plt.subplots(figsize=(11, 4.6))
    series = ["Grassland / pasture", "Cropland", "Trees / woodland"]
    colors = {s: C.CLASS_COLORS[k] for k, s in C.CLASS_NAMES.items() if s in series}
    for s in series:
        if s in df.columns:
            ax.plot(df["month"], df[s], lw=1.4, marker="o", ms=2.6,
                    label=s, color=colors[s])
    ax.axvspan(pd.Timestamp("2022-05-01"), pd.Timestamp("2023-04-30"),
               color="#c2453b", alpha=0.10, zorder=0)
    ax.text(pd.Timestamp("2022-11-01"), ax.get_ylim()[0] + 0.03,
            "2022–23 drought\n(La Niña)", ha="center", fontsize=8,
            color="#8c2f28", fontstyle="italic")
    ax.set_title("Monthly NDVI by land-cover class — 2019–2026")
    ax.set_ylabel("Mean NDVI (SCL-masked)")
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, ncol=3, loc="lower left")
    fig.text(0.5, -0.03, CREDIT, ha="center", fontsize=6.5, color="0.4")
    fig.savefig(C.OUT / "fig3_ndvi_timeseries.png")
    plt.close(fig)
    print("fig3 ok")


# ------------------------------------------------------------- figure 4 ----
def fig_validation():
    m = json.loads((C.OUT / "validation.json").read_text())
    cm = np.array(m["confusion_matrix"], dtype=float)
    cmn = cm / cm.sum(axis=1, keepdims=True)
    names = [n.split(" /")[0] for n in m["class_names"]]
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    im = ax.imshow(cmn, cmap="Greens", vmin=0, vmax=1)
    for i in range(len(names)):
        for j in range(len(names)):
            ax.text(j, i, f"{int(cm[i, j])}", ha="center", va="center",
                    fontsize=8, color="black" if cmn[i, j] < 0.6 else "white")
    ax.set_xticks(range(len(names)), names, rotation=35, ha="right")
    ax.set_yticks(range(len(names)), names)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Reference")
    ax.set_title(f"Validation — independent 30% holdout (n={m['n_test']:,})\n"
                 f"Overall accuracy {m['overall_accuracy']:.1%} · "
                 f"Cohen's kappa {m['kappa']:.3f}")
    fig.colorbar(im, ax=ax, shrink=0.8, label="Row-normalised proportion")
    if "blocked_cv_5km" in m:
        b = m["blocked_cv_5km"]
        fig.text(0.5, -0.02,
                 f"Spatially blocked 5-km CV (guards against spatial "
                 f"autocorrelation): OA {b['overall_accuracy_mean']:.1%} "
                 f"± {b['overall_accuracy_std']:.1%} · kappa {b['kappa_mean']:.3f}",
                 ha="center", fontsize=7.5, color="0.35")
    fig.savefig(C.OUT / "fig4_validation.png")
    plt.close(fig)
    print("fig4 ok")


# ------------------------------------------------------------- figure 5 ----
def fig_parcels():
    rows = json.loads((C.OUT / "parcel_stats.json").read_text())
    parcels = [r["parcel"] for r in rows]
    ks = sorted(C.CLASS_NAMES)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for ax, yr in zip(axes, ("2021", "2026")):
        bottom = np.zeros(len(parcels))
        for k in ks:
            vals = np.array([r[f"{C.CLASS_NAMES[k]} {yr} (ha)"] for r in rows])
            ax.bar(parcels, vals, bottom=bottom, color=C.CLASS_COLORS[k],
                   width=0.62, label=C.CLASS_NAMES[k])
            bottom += vals
        ax.set_title(f"Summer {yr}")
        ax.set_ylabel("Area (ha)" if yr == "2021" else "")
        ax.grid(axis="y", alpha=0.25)
    axes[1].legend(frameon=False, fontsize=7.5, loc="upper right")
    fig.suptitle("Land cover per project parcel — baseline vs current",
                 fontweight="bold")
    fig.savefig(C.OUT / "fig5_parcel_stats.png")
    plt.close(fig)
    print("fig5 ok")


if __name__ == "__main__":
    import matplotlib.patheffects  # noqa: F401  (used in draw_parcels)
    fig_study_area()
    fig_landcover()
    fig_validation()
    fig_parcels()
    try:
        fig_ndvi()
    except FileNotFoundError:
        print("ndvi csv not ready — run step04 first")
    print("DONE step05")
