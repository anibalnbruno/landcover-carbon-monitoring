"""Step 06 — Case study PDF (EN) + Upwork portfolio text, with real metrics."""
import json
import subprocess
from docx import Document
from docx.shared import Pt, Inches, RGBColor

import config as C

GREEN = RGBColor(0x1B, 0x5E, 0x20)
GRAY = RGBColor(0x5F, 0x6A, 0x6A)


def load():
    v = json.loads((C.OUT / "validation.json").read_text())
    ch = json.loads((C.OUT / "change_matrix_ha.json").read_text())
    return v, ch


def top_changes(ch, n=4):
    diffs = {k: v for k, v in ch.items() if k.split(" -> ")[0] != k.split(" -> ")[1]}
    return sorted(diffs.items(), key=lambda kv: -kv[1])[:n]


def build_pdf(v, ch):
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"; st.font.size = Pt(10)
    for lvl, sz in (("Heading 1", 15), ("Heading 2", 11.5)):
        h = doc.styles[lvl]; h.font.name = "Calibri"; h.font.size = Pt(sz)
        h.font.bold = True; h.font.color.rgb = GREEN

    def p(t, bold=False, italic=False, size=10, color=None):
        par = doc.add_paragraph(); r = par.add_run(t)
        r.bold, r.italic, r.font.size = bold, italic, Pt(size)
        if color: r.font.color.rgb = color
        return par

    def img(name, w=6.3):
        doc.add_picture(str(C.OUT / name), width=Inches(w))

    p("CASE STUDY", bold=True, size=9, color=GRAY)
    p("Land Cover Baseline & Change Monitoring for Carbon Projects",
      bold=True, size=17, color=GREEN)
    p("Luján, Buenos Aires, Argentina · Sentinel-2 · Random Forest · 2019–2026",
      size=11, color=GRAY)
    p("Anibal Nicolas Bruno — Environmental Information Science | GIS & Remote "
      "Sensing", italic=True, size=9, color=GRAY)

    doc.add_heading("The problem", level=1)
    p("Carbon farming and other nature-based projects must demonstrate, with "
      "verifiable evidence, what the land looked like at baseline and how it "
      "changes during the project. Carbon certification schemes "
      "require land cover / land use mapping of project parcels, "
      "vegetation condition monitoring, and area accounting — delivered as "
      "defensible, reproducible analysis rather than one-off maps.")

    doc.add_heading("What I built", level=1)
    p("An end-to-end, fully reproducible workflow over a 28,600-ha peri-urban "
      "agricultural landscape (Luján, Argentina), streaming Sentinel-2 data "
      "directly from AWS cloud archives — no bulk downloads, portable to any "
      "site worldwide:")
    for t in (
        "Cloud-free summer median composites (SCL cloud masking): baseline "
        "2020/21 vs current 2025/26.",
        "Random Forest classification (300 trees; 6 bands + NDVI/NDWI/NDBI) "
        "into 6 land-cover classes, reference data derived from ESA WorldCover "
        "2021 filtered to homogeneous cores.",
        "Independent validation on a 30% holdout: confusion matrix, overall "
        "accuracy and Cohen's kappa.",
        "Change matrix (ha) and per-parcel area accounting for six example "
        "project parcels.",
        "Monthly NDVI time series 2019–2026 per class — capturing the 2022–23 "
        "La Niña drought and recovery.",
        "Same pipeline implemented twice: Python (rasterio, scikit-learn) and "
        "Google Earth Engine (JavaScript).",
    ):
        par = doc.add_paragraph(style="List Bullet"); r = par.add_run(t)
        r.font.size = Pt(10)

    doc.add_heading("Results", level=1)
    p(f"Validation: overall accuracy {v['overall_accuracy']:.1%}, Cohen's "
      f"kappa {v['kappa']:.3f} on {v['n_test']:,} independent test points.",
      bold=True)
    b = v.get("blocked_cv_5km")
    if b:
        p(f"A stricter spatially blocked (5-km) cross-validation yields "
          f"{b['overall_accuracy_mean']:.1%} ± {b['overall_accuracy_std']:.1%} "
          f"(kappa {b['kappa_mean']:.3f}) — reported alongside the random "
          f"holdout because random pixel splits are optimistic under spatial "
          f"autocorrelation.")
    tc = top_changes(ch)
    p("Largest land-cover transitions 2021 → 2026: " +
      "; ".join(f"{k.lower()} ({v_:,.0f} ha)" for k, v_ in tc) + ".")
    img("fig2_landcover_2021_2026.png")
    img("fig3_ndvi_timeseries.png")
    img("fig4_validation.png", w=4.4)

    doc.add_heading("Why it is defensible", level=1)
    p("Radiometric comparability across dates was explicitly verified: "
      "post-2022 Sentinel-2 processing adds a DN offset, harmonised by the "
      "data provider and confirmed empirically over stable targets (water "
      "NIR difference 35 DN; grassland median NDVI 0.550 vs 0.548).")
    p("Every number in this study can be traced to code and open data: "
      "documented assumptions, versioned scripts, independent accuracy "
      "assessment, and a method that transfers to any project area. For an "
      "operational engagement, reference data would be refined with "
      "photo-interpretation or field points — the validation design stays "
      "the same.")

    doc.add_heading("Deliverables in a client engagement", level=1)
    p("Baseline + monitoring land-cover maps (GeoTIFF/QGIS-ready), change "
      "matrix and per-parcel area accounting (CSV), NDVI monitoring series, "
      "validation report, cartographic layouts, and the reproducible "
      "pipeline (Python or GEE).")
    p("Contact: upwork.com/freelancers/~01b27a4a72f03ee63f", italic=True,
      size=9, color=GRAY)

    path = C.OUT / "case_study.docx"
    doc.save(path)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    "--outdir", str(C.OUT), str(path)], check=True,
                   capture_output=True)
    print("case_study.pdf ok")


def build_upwork_text(v, ch):
    tc = top_changes(ch, 3)
    txt = f"""TITLE (Upwork portfolio item):
Land Cover Baseline & Change Monitoring for Carbon Projects — Sentinel-2 + Random Forest

ROLE: GIS / Remote Sensing Analyst (self-directed case study)

DESCRIPTION:
Carbon projects need defensible baseline and monitoring maps of their parcels. I built a complete, reproducible pipeline over a 28,600-ha agricultural landscape in Luján, Argentina:

• Cloud-free Sentinel-2 summer composites (baseline 2020/21 vs current 2025/26), streamed from AWS — no bulk downloads, portable to any site worldwide.
• Random Forest land-cover classification (6 classes) with an independent accuracy assessment: {v['overall_accuracy']:.1%} overall accuracy, Cohen's kappa {v['kappa']:.3f} on {v['n_test']:,} test points.
• Change matrix and per-parcel area accounting (largest transitions: {"; ".join(f"{k.lower()}, {v_:,.0f} ha" for k, v_ in tc)}).
• Monthly NDVI time series 2019–2026 per land-cover class, capturing the 2022–23 drought and recovery.
• Implemented twice: Python (rasterio, scikit-learn) and Google Earth Engine (JavaScript) — code on GitHub.

SKILLS TAGS: GIS · Remote Sensing · QGIS · Google Earth Engine · Python · Sentinel-2 · Land Cover Classification · NDVI · Carbon Projects
"""
    (C.OUT / "upwork_portfolio_text.md").write_text(txt)
    print("upwork text ok")


if __name__ == "__main__":
    v, ch = load()
    build_pdf(v, ch)
    build_upwork_text(v, ch)
    print("DONE step06")
