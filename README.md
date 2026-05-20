# Nocturnal Thermal Inequality in Phoenix

A spatial risk assessment of nocturnal heat in the City of Phoenix, Arizona — built end-to-end in Python, with ArcGIS Pro used only as the cartographic finishing layer.

The analysis answers a single question: **where in Phoenix do nocturnal hazard, population exposure, and social vulnerability coincide most strongly, and which intervention is appropriate to the dominant driver in each tract?**

![Composite heat-risk quintiles across 387 Phoenix tracts](output/ArcGIS%20Figures/Risk.png)

![Getis-Ord Gi* hot/cold spots at 90/95/99% confidence](output/ArcGIS%20Figures/Hotspot.png)

---

## What this repo does

For each of the 387 census tracts that intersect the City of Phoenix, the pipeline computes a multiplicative risk index

```
Risk = H_idx × E_idx × V_idx
```

where

| Component | What it measures | Source |
|---|---|---|
| **H_idx** — Hazard | Mean nocturnal land-surface temperature, 1 May – 30 Sep 2023 | MODIS Aqua MYD11A2 v061, 1 km |
| **E_idx** — Exposure | Population-weighted density (log-transformed) | WorldPop USA 2020 constrained, 100 m |
| **V_idx** — Vulnerability | Equal-weighted mean of four ACS indicators: %≥65, %poverty, %pre-1980 housing, %outdoor-worker share | ACS 2018–2022 5-year, tract level |

Each component is min-max normalised to [0, 1] before multiplication. The product is rescaled to quintiles for cartography, and a separate **dominant-driver classification** (z-score > 0.5 σ) tags each tract as H-led, E-led, V-led, or *mixed* — which is what drives the recommendation table in §5 of the report.

The full report (`Submission/content.md`, also rendered in `Submission/Nocturnal_Thermal_Inequality_in_Phoenix.pdf`) walks through the methodology and findings; the highlights are below.

---

## Pipeline

Scripts run in numeric order. Each writes its output into `output/` and is idempotent — rerunning a step regenerates only its own artefacts.

```
scripts/
├── earth_engine/                        # GEE export scripts (LST, DNB, NLCD)
├── 01_extract_phoenix_tracts.py         # TIGER 2025 → 387 tracts ∩ Phoenix
├── 02_fill_lst_holes.py                 # patch <30% MODIS coverage tracts
├── 03_compute_zonal_lst.py              # zonal mean MODIS LST per tract
├── 04_compute_zonal_dnb.py              # zonal mean VIIRS DNB per tract (context only)
├── 05_compute_pwd_exposure.py           # population-weighted density from WorldPop
├── 06_join_acs_indicators.py            # join V1–V4 from ACS B-tables
├── 07_normalise_and_integrate_risk.py   # min-max → multiplicative composite
├── 08_uncertainty_and_sensitivity.py    # PCA, additive vs multiplicative, Jaccard
├── 09_suitability_surfaces.py           # cool-roof + tree-canopy intervention layers
├── 10_export_arcgis_layers.py           # per-figure GeoPackages with pre-baked quintile fields
├── 11_clip_tracts_to_phoenix.py         # clip outputs to Phoenix municipal boundary
├── fetch_acs_tract_data.py              # Census API pull (ACS 5-year, 2018–2022)
├── figures/                             # matplotlib figures F1–F8
└── build_a2_pdf.py                      # full report → A4 PDF
```

The Python core uses `geopandas`, `rasterio`, `rasterstats`, `pandas`, `numpy`, `scipy`, `matplotlib`. ArcGIS Pro 3.x is used only for the final cartographic renders (`output/ArcGIS Figures/`) and the Getis-Ord Gi* hotspot statistic.

---

## Why these specific choices

A few methodological calls are load-bearing and worth flagging:

- **Night-time LST, not daytime.** Heat mortality is driven by failure of overnight physiological recovery, not daytime peak (Anderson and Bell, 2009; Hondula et al., 2015a). MODIS Aqua's nocturnal pass is the mortality-relevant signal.
- **DNB excluded from H_idx.** VIIRS night-light radiance peaks over the airport, freeway interchanges and downtown — non-residential locations where the receptor is absent. Retained as a contextual layer (Figure 2b) and a §4 caveat, but not multiplied into the index.
- **Population-weighted density, log-transformed.** Plain density understates exposure in arid cities because the city is averaged with the desert (Ottensmann, 2018). PWD measures the density experienced by the average resident. Urban density is approximately log-normal (Clark, 1951), so a single 206,000 res km⁻² outlier would compress the rest of the city to ~zero without the log transform.
- **Multiplicative aggregation.** A tract with zero exposed population carries no risk irrespective of hazard intensity. Additive aggregation produces ρ = 0.96 against the multiplicative version, but the zero-floor structure is conceptually correct for socially-experienced heat risk.
- **Pre-1980 housing as an AC-penetration proxy.** ACS does not publish tract-level air-conditioning data; the validated pre-1980 housing proxy (Hayden et al., 2017) substitutes.
- **Tracts as the analytical unit.** ACS sampling error blows up below the tract level; tracts also align with the administrative delivery units of the agencies named in the recommendations (§5).

---

![Tract-mean nocturnal LST (left) and the contextual DNB layer (right) — both flag the same urban core, but DNB peaks over non-residential infrastructure](output/ArcGIS%20Figures/LST.png)

![Vulnerability composite — V_idx becomes the discriminating component once H and E exceed minimum thresholds](output/ArcGIS%20Figures/Vulnerability.png)

---

## Headline findings

1. **The risk gradient is V-driven.** Once a tract clears minimum H and E thresholds, vulnerability is the only component whose distribution is non-saturating across the risk gradient. Top-quintile tracts have ~3× the V_idx of bottom-quintile tracts.
2. **A 99%-confidence Gi* hot cluster** spans south and south-central Phoenix (parts of South Mountain Village, Estrella corridor); a contiguous cold cluster covers the affluent north (Deer Valley, North Mountain). This is statistically significant spatial association, not a choropleth artefact.
3. **Driver-prescriptive interventions** follow directly from the dominant-driver tag: H-led tracts → cool-roof retrofit; V-led tracts → weatherisation + AC-installation grants for pre-1980 housing; E-led tracts → cooling-resource expansion; mixed tracts → integrated heat-action zones.
4. **28 priority tracts** fall in the top decile of both cool-roof and tree-canopy suitability — combined intervention zones where complementary surface-energy mechanisms compound.
5. **Cross-method convergence.** The high-risk tracts identified here overlap with those in Harlan et al. (2013) (additive SoVI + air-temperature monitoring) and Hondula et al. (2015a) (grid-cell mortality model), and match the Phoenix Office of Heat Response & Mitigation's existing investment priorities since 2021.

![Dominant-driver classification — Mixed 158, V-led 103, H-led 70, E-led 56](output/ArcGIS%20Figures/DD.png)

![Intervention-suitability surfaces — cool-roof retrofit and tree-canopy expansion](output/ArcGIS%20Figures/Recommendations.png)

---

## Repo layout

```
data/
├── raw/                      # MODIS, VIIRS, WorldPop, NLCD, TIGER, US states (ACS pulled via API)
└── processed/                # tract-level joins; risk composite

output/
├── figures/                  # matplotlib renders (F1–F8)
├── ArcGIS Figures/           # final cartographic exports used in the report
└── arcgis_pro_layers/        # per-figure GeoPackages (clipped + unclipped) for ArcGIS Pro

report/                       # markdown source, captions, references
Submission/                   # final PDF + HTML layout + content.md
docs/                         # working notes, blueprints
scripts/                      # see pipeline section above
```

Large rasters (WorldPop USA, NLCD CONUS) are gitignored — see `data/raw/README` if present, or rerun the GEE / WorldPop fetches.

---

## Reproducing the analysis

```bash
# 1. Fetch ACS 2018–2022 tables
python scripts/fetch_acs_tract_data.py

# 2. Run the pipeline in order
for s in scripts/0*.py scripts/1*.py; do python "$s"; done

# 3. Regenerate figures
for f in scripts/figures/f*.py; do python "$f"; done

# 4. Rebuild the report
python scripts/build_a2_pdf.py
```

Earth Engine exports (`scripts/earth_engine/`) are run separately in the GEE editor; their outputs are committed under `data/raw/`.

---

## Coursework metadata

- **Module:** GEOG70812 (University of Manchester)
- **Assignment:** A2 — Spatial Risk Assessment
- **Submission:** May 2026

Use of AI Disclosure: AI-based tools supported planning and proofreading. All spatial analysis, interpretation, methodological decisions and conclusions are the author's own work.
