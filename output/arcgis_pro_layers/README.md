# ArcGIS Pro layers — A2 figures

One file per map. Each is supplied as both **GeoPackage (`.gpkg`)** and
**Shapefile (`.shp` + sidecars)** — pick whichever your project uses.

All layers are in **EPSG:32612 (UTM Zone 12N, metres)** — same projection
as the matplotlib figures, so distances and scale bars read in km.

---

## Layer index

| File | Map shows | Symbolise on | Suggested cmap |
|---|---|---|---|
| `F2a_lst` | F2(a) MODIS night LST — H_idx input | `lst_q` (Unique Values, 1→5) | `magma_r` reversed (cool→hot) |
| `F2b_dnb` | F2(b) VIIRS DNB context — NOT in H_idx | `dnb_q` (Unique Values, 1→5) | `cividis` |
| `F3a_pwd` | F3(a) Population-weighted density (Exposure) | `pwd_q` (Unique Values, 1→5) | `Blues` |
| `F3b_vulnerability` | F3(b) Vulnerability composite + V1–V4 inputs | `vidx_q` (Unique Values, 1→5) | `Purples` |
| `F4_risk` | F4 Composite risk = H × E × V | `risk_quintile` (Unique Values, 1→5) | `YlOrRd` |
| `F5_dominant_driver` | F5 Dominant-driver classification | `dominant_driver` (Unique Values, categorical) | ColorBrewer Set2 (see below) |
| `F6a_cool_roof` | F6(a) Cool-roof retrofit suitability | `cool_roof_q` (Unique Values, 1→5) | `Reds` |
| `F6b_tree_canopy` | F6(b) Tree-canopy expansion suitability | `canopy_q` (Unique Values, 1→5) | `Greens` |

> **Why pre-computed quintile columns (`*_q`)?**
> ArcGIS Pro can classify on the fly, but using the integer 1–5 columns
> lets you symbolise via *Symbology → Unique Values* in one click and
> guarantees the bins are identical to the matplotlib figures.
> The matching `*_label` column has human-readable bin ranges
> (e.g., `"23.40 – 24.51 °C"`) — paste these straight into the legend
> labels.

---

## Per-figure quickstart

For all quintile maps the workflow is identical; the differences are
just the field name and the colour ramp.

### F2a — MODIS LST (H_idx input)
1. Add `F2a_lst.gpkg`.
2. Symbology → **Unique Values**, field = `lst_q`.
3. Colour ramp = `magma_r` (or any sequential warm ramp).
4. For legend labels, edit each class's label using the value of
   `lst_label` (each row in that class shares the same range string).
5. Title: *"H_idx hazard input — MODIS night LST mean, 1 May – 30 Sep 2023"*.

### F2b — VIIRS DNB context
- Field = `dnb_q`. Ramp = `cividis`. Use legend labels from `dnb_label`.
- Title note: *"shown for context — NOT included in H_idx"*.

### F3a — Population-Weighted Density
- Field = `pwd_q`. Ramp = `Blues`. Legend labels from `pwd_label`
  (formatted as residents / km²).
- Useful supporting columns in the table: `worldpop_total`,
  `pwd_residents_per_km2`.

### F3b — Vulnerability composite
- Field = `vidx_q`. Ramp = `Purples`. Legend labels from `vidx_label`.
- Useful supporting columns: `v1_pct_65plus`, `v2_pct_poverty`,
  `v3_pct_pre1980`, `v4_pct_outdoor`, `V_idx`.

### F4 — Composite risk (centrepiece)
- Field = `risk_quintile`. Ramp = `YlOrRd`. Legend labels from
  `risk_label`.
- Useful supporting columns: `H_idx`, `E_idx`, `V_idx`, `Risk`.

### F5 — Dominant driver (categorical, NOT quintiles)
- Symbology → **Unique Values**, field = `dominant_driver`.
- Suggested colourblind-safe palette (ColorBrewer Set2):
    | Value     | Hex      | Label in legend                    |
    |-----------|----------|-------------------------------------|
    | `H`       | `#fc8d62`| H-led — hazard (70 tracts)          |
    | `E`       | `#66c2a5`| E-led — exposure (56 tracts)        |
    | `V`       | `#8da0cb`| V-led — vulnerability (103 tracts)  |
    | `mixed`   | `#cccccc`| Mixed (158 tracts)                  |

### F6a — Cool-roof suitability
- Field = `cool_roof_q`. Ramp = `Reds`. Legend labels from
  `cool_roof_label`.
- Optional overlay: filter on `priority_reason IN ('cool_roof', 'both')`
  to show the 7 + 28 = **35 cool-roof priority tracts** as a hatched
  layer on top.

### F6b — Tree-canopy suitability
- Field = `canopy_q`. Ramp = `Greens`. Legend labels from
  `canopy_label`.
- Optional overlay: filter on `priority_reason IN ('tree_canopy', 'both')`
  to show the 11 + 28 = **39 canopy priority tracts**.

---

## Common cartographic settings (apply to every map)

- **Projected CRS:** EPSG:32612 (UTM 12N). Already set in every layer.
- **Polygon outline:** white, 0.3 pt for tract grid; 1.6 pt black for the
  Phoenix municipal boundary (use your existing boundary layer on top).
- **Background:** white or `CartoDB Positron` web basemap if you want
  street context.
- **North arrow & scale bar:** drop at the same screen position on each
  map for layout consistency.
- **Class break method:** *Manual* with breaks already implied by the
  `*_q` integer field; ArcGIS Pro will treat 1–5 as discrete categories.

---

## Notes

- The 387 tracts are the same Phoenix-overlapping tract set used in the
  matplotlib figures. No tracts are pre-filtered.
- `priority_reason` (in F6a + F6b) is a sparse column: only the 46
  priority tracts have a value (`cool_roof`, `tree_canopy`, or `both`);
  the remaining 341 tracts are NULL. Use `Definition Query` or
  *Symbology → Use feature is selected for filtering* to render them.
- Reproducible from `scripts/10_export_arcgis_layers.py`.
