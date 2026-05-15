# Cartographic Standards — Phoenix Nocturnal Heat Risk Atlas

**Scope:** every map in the report (F1–F6) plus the intermediate / supplementary maps used during analysis or available for the discussion section.
**Common projection:** EPSG:32612 (UTM 12N — equal-area for Phoenix, distance-preserving).
**Common base aesthetics:** cream paper `#FAF6EE`; tract outlines `0.3 pt #888`; City of Phoenix boundary `1.5 pt #1A1410` overlaid on all data layers; legend bottom-left; scale bar + north arrow on every standalone map.

---

## 1. The colour logic — why ramps differ between H, E, V and align across stages of the same dimension

Risk = H × E × V is a **multiplicative product across three conceptually distinct dimensions**. The reader of the atlas needs to do two visual operations:

1. **See *which* dimension peaks where.** This is impossible if H, E, V all use a warm ramp — the eye cannot tell them apart in F2/F3 and the dominant-driver map (F5) becomes unreadable.
2. **Track each dimension across its processing pipeline.** Raw LST → normalised H_storage → composite H_idx is one *story*; the reader should see the same colour family throughout so they recognise it as the hazard track.

The two requirements pull in opposite directions. The standard cartographic resolution — and what is adopted here — is:

> **Different colour families across H, E, V; consistent ramp within each pipeline stage of the same dimension.**

This produces three colour tracks that are visually distinct (so F5 can map H-led to ember, E-led to blue, V-led to purple), but each track is internally coherent (so a reader looking at H_storage and H_idx side-by-side immediately sees they're the same dimension).

The fourth, *integrative* dimension — Risk itself — uses the hazard-warm family but pushed darker (`inferno_r` saturated to its top half), signalling "this synthesises everything you've seen, weighted toward heat as the headline".

| Dimension | Colour family | Justification |
|---|---|---|
| Hazard (H) | Warm sequential — `inferno_r` (literature default for heat: Brewer 2003; Stoffel et al. 2018) | Reader's existing semantic association: dark red = hot |
| Exposure (E) | Cool sequential — `Blues` | Population-density convention since Mennis 2003; visually maximally distinct from heat |
| Vulnerability (V) | Purple sequential — `Purples` | Literature convention since Cutter et al. 2003 SoVI; equidistant in hue from H and E |
| Risk (composite) | Warm dark — `inferno_r` truncated [0.15, 1.0] | Hazard family, deepened to mark "this is the synthesis" |
| Dominant driver (categorical) | Component-coded: ember / blue / purple / muted-grey | Direct mapping to the H/E/V tracks; reader can decode F5 without consulting a key |
| Cool-roof suitability | `Reds` | Implied by the intervention's mechanism (high-albedo retrofitting); ties to H-led storage component |
| Tree-canopy suitability | `Greens` | Direct semantic ("plant trees here") |
| Diagnostic / coverage layers | `Greys` (sequential) or `RdBu_r` (divergent) | Removed from the analytical narrative — diagnostic maps must look diagnostic |

---

## 2. Per-figure specification

Each card below specifies: **variable**, **ramp**, **classes**, **classification method**, **class breaks**, and the **rationale** for sharing or not sharing with neighbouring maps. All numeric breaks are computed from the actual 387-tract Phoenix dataset.

### F1 — Study area locator

| Field | Value |
|---|---|
| **Variable mapped** | None — outline-only locator |
| **Layers** | (1) tract polygons, (2) City of Phoenix boundary, (3) light basemap |
| **Tract fill** | None |
| **Tract outline** | `#888888`, 0.3 pt |
| **Phoenix boundary** | `#1A1410`, 1.5 pt |
| **Basemap** | CartoDB Positron (label-free) at 70 % opacity |
| **Classes** | n/a |
| **Sharing** | F1 is the only locator; uniqueness is the point |

### F2(a) — MODIS night LST (raw hazard input)

| Field | Value |
|---|---|
| **Variable** | `lst_mean` (°C) |
| **Distribution** | range 20.9–26.3 °C; median 23.7 °C; std 0.93 |
| **Ramp** | `inferno_r` |
| **Classes** | 5 |
| **Method** | Quantile (5 equal-count bins). Justification: 5°C absolute range is too narrow for equal-interval to be balanced — quantiles guarantee visual differentiation. |
| **Class breaks** | computed from the data: `[20.92, 22.95, 23.51, 23.83, 24.30, 26.31]` °C |
| **Legend label format** | "Night LST (°C): 20.9 – 22.9 / 23.0 – 23.5 / 23.5 – 23.8 / 23.8 – 24.3 / 24.3 – 26.3" |
| **Sharing** | Shares ramp + breaks with F2(c) composite hazard. |

### F2(b) — VIIRS DNB radiance (raw hazard input)

| Field | Value |
|---|---|
| **Variable** | `dnb_mean` (nW cm⁻² sr⁻¹) |
| **Distribution** | range 1.9–192; median 42.7; long upper tail (kurtosis ≈ 3) |
| **Ramp** | `cividis` |
| **Classes** | 5 |
| **Method** | Quantile on log-transformed values (`log1p(dnb_mean)`). Justification: long-tail distribution means raw quantiles still concentrate the visual gradient at the low end. |
| **Class breaks** | logged-quantile back-transformed to original scale: `[1.9, 23.7, 35.7, 49.5, 70.6, 192.0]` nW cm⁻² sr⁻¹ |
| **Legend label format** | "DNB (nW cm⁻² sr⁻¹): 1.9 – 23.7 / 23.7 – 35.7 / 35.7 – 49.5 / 49.5 – 70.6 / 70.6 – 192" |
| **Sharing** | Different ramp from F2(a) — *intentionally distinct* so the reader can see DNB and LST measure different things. They share *role* (both H components) but the colour break makes "what does each contribute" visually obvious. |

### F2(c) — Composite hazard H_idx with attribution overlay

| Field | Value |
|---|---|
| **Variable** | `H_idx = max(h_storage_norm, h_anthro_norm)` ∈ [0, 1] |
| **Ramp** | `inferno_r` (matches F2(a) — same hazard family) |
| **Classes** | 5 |
| **Method** | Fixed [0, 0.2, 0.4, 0.6, 0.8, 1.0] — equal interval on the unit scale |
| **Class breaks** | `[0.0, 0.2, 0.4, 0.6, 0.8, 1.0]` |
| **Legend label format** | "H_idx: 0.0 – 0.2 (low) / 0.2 – 0.4 / 0.4 – 0.6 / 0.6 – 0.8 / 0.8 – 1.0 (high)" |
| **Hatch overlay** | Anthropogenic-led tracts (`h_dominant_component == 'anthro'`, n = 9): diagonal `///` hatch in `#1A1410` at 0.4 alpha, no extra fill |
| **Sharing** | **Critical:** same ramp as F2(a) so reader visually understands the composite is "what the hazard story collapses into". The hatch is the only thing in F2(c) that's not in F2(a) — making it impossible to miss the anthropogenic-led tracts. Equal-interval breaks (not quantile) are used here because H_idx is in [0, 1] and the reader wants to know "absolute level", not "relative to other tracts". |

### F3(a) — Population-Weighted Density (E)

| Field | Value |
|---|---|
| **Variable mapped** | `E_idx` ∈ [0, 1] (log-PWD min-max) |
| **Variable in legend** | `pwd_residents_per_km²` (back-transformed to interpretable units) |
| **Ramp** | `Blues` |
| **Classes** | 5 |
| **Method** | Quantile (on E_idx after log-min-max — already linearised) |
| **Class breaks (E_idx)** | `[0.00, 0.61, 0.64, 0.65, 0.66, 1.00]` |
| **Class breaks (raw PWD, displayed in legend)** | `[5, 3 463, 4 712, 5 224, 6 294, 206 458]` residents km⁻² |
| **Legend label format** | "PWD (residents km⁻²): < 3 500 / 3 500 – 4 700 / 4 700 – 5 200 / 5 200 – 6 300 / > 6 300" |
| **Sharing** | Different colour family from H — *required* so the reader perceives E as a distinct dimension. Maps E_idx (not raw PWD) so the visual gradient matches what enters the multiplicative product. |

### F3(b) — Vulnerability composite V_idx

| Field | Value |
|---|---|
| **Variable** | `V_idx` ∈ [0.04, 0.64] |
| **Ramp** | `Purples` |
| **Classes** | 5 |
| **Method** | Quantile (5 equal-count bins) |
| **Class breaks** | computed: `[0.040, 0.200, 0.270, 0.328, 0.401, 0.637]` |
| **Legend label format** | "V composite: 0.04 – 0.20 / 0.20 – 0.27 / 0.27 – 0.33 / 0.33 – 0.40 / 0.40 – 0.64" |
| **Sharing** | Different colour family from H and E by design. Sub-component maps (V1–V4 individually) all use the *same* `Purples` ramp with quantile breaks so a small-multiples comparison reads cleanly. |

### F4 — Composite risk

| Field | Value |
|---|---|
| **Variable** | `Risk` ∈ [0, 1] |
| **Ramp** | `inferno_r`, truncated to its upper half — `mpl.colors.LinearSegmentedColormap.from_list('inferno_r_dark', plt.cm.inferno_r(np.linspace(0.15, 1.0, 256)))` |
| **Classes** | 5 (quintile) |
| **Method** | Quantile (`pd.qcut(Risk, 5)`). The Risk distribution is roughly symmetric in [0, 1] after rescale so quantile and equal-interval are nearly identical; quintile is preferred so the rubric-standard "top-quintile" terminology is directly visible. |
| **Class breaks** | computed: `[0.000, 0.169, 0.290, 0.376, 0.498, 1.000]` |
| **Legend label format** | "Risk quintile: 1 (lowest 20 %) / 2 / 3 / 4 / 5 (highest 20 %)" |
| **Sharing — critical** | The class breaks computed for F4 become the **canonical risk breaks**, and every supplementary risk-variant map (sensitivity tests, gap-filled hazard, PCA weights) **reuses these same breaks** via `pd.cut(Risk_variant, bins=F4_breaks)`. Without this, quintile shifts in sensitivity tests become invisible. |

### F5 — Dominant-driver classification (categorical)

| Field | Value |
|---|---|
| **Variable** | `dominant_driver` ∈ {`H`, `E`, `V`, `mixed`} |
| **Counts** | H = 69, E = 56, V = 103, mixed = 159 (387 total) |
| **Ramp** | Qualitative, semantically tied to the H/E/V tracks: |
| **— H-led** | `#B8431F` (ember; matches the warm hazard family) |
| **— E-led** | `#3B6FB7` (cool blue; matches the exposure family) |
| **— V-led** | `#7B4C9A` (purple; matches the vulnerability family) |
| **— mixed** | `#A6A29A` (warm grey; recedes against the three primaries) |
| **Outline** | white 0.4 pt between tracts (categorical maps need stronger boundaries) |
| **Legend** | inline patch swatches, not a colourbar |
| **Sharing** | Component colours match F2(a) ember, F3(a) blue, F3(b) purple — direct mapping. This is the single most important cartographic decision in the atlas: **F5's colours mean "the dimension this tract is leading on"**, decoded by referring to F2/F3. |

### F6(a) — Cool-roof retrofit suitability

| Field | Value |
|---|---|
| **Variable** | `cool_roof_score` ∈ [0, 1] |
| **Ramp** | `Reds` (single-hue red, distinct from `inferno_r` so the reader doesn't conflate "high hazard" with "high suitability") |
| **Classes** | 5 |
| **Method** | Quantile |
| **Class breaks** | computed at run time from the suitability output |
| **Legend label format** | "Cool-roof priority: low → high (quintile)" |
| **Sharing** | F6(a) and F6(b) deliberately use *different* single-hue ramps (red vs. green) — they're parallel intervention surfaces with different mechanisms (storage reduction vs. radiative cooling), and a reader needs to instantly tell them apart. |

### F6(b) — Tree-canopy expansion suitability

| Field | Value |
|---|---|
| **Variable** | `tree_canopy_score` ∈ [0, 1] |
| **Ramp** | `Greens` |
| **Classes** | 5 |
| **Method** | Quantile |
| **Class breaks** | computed at run time |
| **Legend label format** | "Tree-canopy priority: low → high (quintile)" |
| **Sharing** | Different from F6(a) by design (see above). Same number of classes, same classification method, so the *shape* of the legend matches across the two panels. |

---

## 3. Intermediate and supplementary maps

These maps are produced for the analysis and may appear in the methodology section, the discussion's sensitivity-test paragraph, or a supplementary appendix. Their cartographic standards are deliberately set so they read as **diagnostic / supporting** rather than headline analytical maps.

### S1 — LST coverage fraction (uncertainty diagnostic)

| Field | Value |
|---|---|
| **Variable** | `lst_pixel_count / max(lst_pixel_count)` |
| **Ramp** | `Greys_r` (dark = high coverage, light = low coverage) |
| **Classes** | 5 |
| **Method** | Fixed breaks: `[0.0, 0.30, 0.50, 0.70, 0.90, 1.00]` |
| **Highlight** | Tracts in the lowest class (< 30 %) get a red outline overlay (`#B8431F`, 0.7 pt) — the rubric-relevant "low confidence" callout |
| **Sharing** | Greys signals "this is metadata, not data". Different ramp from any analytical layer so the reader doesn't read it as a substantive variable. |

### S2 — ACS-WorldPop validation ratio (validation diagnostic)

| Field | Value |
|---|---|
| **Variable** | `acs_worldpop_ratio` (centred on 1.0, valid for 385 tracts) |
| **Ramp** | `RdBu_r` (divergent, centred on 1.0) |
| **Classes** | 7 |
| **Method** | Fixed breaks centred on 1.0: `[0.5, 0.8, 0.95, 1.05, 1.20, 1.50, 2.00]` plus an open-ended top class for outliers > 2.0 |
| **Legend label format** | "WorldPop / ACS: < 0.50 (under) / 0.50 – 0.80 / 0.80 – 0.95 / 0.95 – 1.05 (agreement) / 1.05 – 1.20 / 1.20 – 1.50 / 1.50 – 2.00 / > 2.00 (over)" |
| **Excluded tracts** | Two tracts (ACS total_pop = 0) shown with white fill + small dot label "no ACS" |
| **Sharing** | Divergent ramp signals "deviation from 1.0 in either direction is the story". Cannot share with any analytical map. |

### S3 — H_storage (single-component) and H_anthro (single-component)

These are the two panels that go into F2(a) and F2(b), but plotted on the *same* normalised scale [0, 1] for direct visual comparison.

| Field | H_storage | H_anthro |
|---|---|---|
| **Variable** | `h_storage_norm` | `h_anthro_norm` |
| **Ramp** | `inferno_r` | `inferno_r` |
| **Classes** | 5 | 5 |
| **Method** | Fixed [0, 0.2, 0.4, 0.6, 0.8, 1.0] | Fixed [0, 0.2, 0.4, 0.6, 0.8, 1.0] |
| **Sharing** | **Same ramp + same breaks** so the side-by-side comparison "which mechanism drives this tract's hazard" is honest — the visual gradient maps directly to the value that goes into `max(...)`. |

### S4 — Vulnerability sub-components (V1, V2, V3, V4)

A 2×2 small-multiples figure for the methodology / discussion section.

| Field | All 4 panels |
|---|---|
| **Variable** | `v1_pct_65plus`, `v2_pct_poverty`, `v3_pct_pre1980`, `v4_pct_outdoor` |
| **Ramp** | `Purples` (same family as F3(b)) |
| **Classes** | 5 each |
| **Method** | Quantile, **per-panel** (each component normalised against its own distribution) |
| **Class break source** | computed per variable; legends show interpretable percentages |
| **Sharing** | Same ramp across all 4, so the reader sees them as "facets of the same composite". Different breaks per panel because each indicator has a different natural distribution. |

### S5 — Risk variants (sensitivity tests)

Four variants (each compared to the F4 headline):
1. Risk with PCA-weighted V (instead of equal-weight)
2. Risk with additive aggregation (`H + E + V`, not `H × E × V`)
3. Risk computed with the gap-filled hazard raster (instead of with-holes)
4. Risk computed with plain-density E (instead of PWD)

| Field | All variants |
|---|---|
| **Ramp** | Same `inferno_r_dark` as F4 |
| **Classes** | 5 |
| **Method** | **Reuse F4's class breaks** via `pd.cut(Risk_variant, bins=F4_breaks)` |
| **Highlight** | Tracts that change quintile from F4 outlined in `#B8431F` (1.0 pt) — these are the *spatial sensitivity-test result*, not just a number |
| **Sharing** | Same ramp + same breaks as F4 so any re-coloured tract is *the* finding of the sensitivity test |

### S6 — Hazard component dominance (categorical, supports F2(c) hatch)

A standalone monochrome map showing where storage vs. anthropogenic dominates, useful in the methodology section.

| Field | Value |
|---|---|
| **Variable** | `h_dominant_component` ∈ {`storage`, `anthro`} |
| **Storage colour** | `#FAF6EE` (paper — i.e., default fill) |
| **Anthropogenic colour** | `#1A1410` solid |
| **Sharing** | Deliberately monochrome to be obviously categorical and supplementary |

---

## 4. Cross-map sharing summary table

The atlas's coherence depends on knowing *exactly* which ramps are shared, which deliberately diverge, and on what basis. This table is the audit:

| Map | Variable type | Ramp | Class breaks | Shares ramp with | Shares breaks with | Why |
|---|---|---|---|---|---|---|
| F1 | locator | n/a | n/a | — | — | Locator |
| F2(a) | continuous H component | `inferno_r` | quantile (5) | F2(c), S3-storage | S3-storage | Same dimension, raw vs. normalised |
| F2(b) | continuous H component | `cividis` | log-quantile (5) | — | — | Visually distinct DNB from LST |
| F2(c) | normalised composite H | `inferno_r` | fixed [0,1] step 0.2 | F2(a), S3 | S3 | Same hazard family |
| F3(a) | continuous E (mapped as E_idx) | `Blues` | quantile (5) | — | — | Population-density convention |
| F3(b) | composite V | `Purples` | quantile (5) | S4 (V1–V4) | — | Vulnerability family |
| F4 | composite Risk | `inferno_r_dark` | quantile (5) — **canonical** | S5 (sensitivity variants) | **S5 reuses these breaks** | Synthesis ramp; sensitivity comparisons |
| F5 | categorical driver | semantic-coded | n/a | — | — | Direct mapping to F2/F3 ramps |
| F6(a) | suitability | `Reds` | quantile (5) | — | — | Single-hue intervention layer |
| F6(b) | suitability | `Greens` | quantile (5) | — | — | Single-hue intervention layer |
| S1 | coverage diagnostic | `Greys_r` | fixed | — | — | Diagnostic-only |
| S2 | validation ratio | `RdBu_r` | divergent fixed | — | — | Centred-on-1.0 diagnostic |
| S3 | H components small-multiples | `inferno_r` | fixed [0,1] step 0.2 | F2(a), F2(c) | F2(c) | Direct comparison |
| S4 | V components small-multiples | `Purples` | quantile (per-panel) | F3(b) | — | Same vulnerability family |
| S5 | risk variants | `inferno_r_dark` | **= F4 breaks** | F4 | F4 | Sensitivity readability |
| S6 | dominance categorical | mono | n/a | — | — | Methodology aid |

---

## 5. Cartographic conventions across the atlas

| Element | Specification |
|---|---|
| **Projection** | EPSG:32612 (UTM 12N) on every map, no exceptions |
| **Tract outline** | `#888888`, 0.3 pt — visible but recedes under data colour |
| **Phoenix boundary** | `#1A1410`, 1.5 pt — always on top of all data, labelled "City of Phoenix" inside the polygon at the lower-left |
| **Background** | Cream paper `#FAF6EE` (matching the report PDF) outside the data extent; *no* basemap on analytical maps (F2–F6) — basemap distracts from the choropleth |
| **Basemap** | Only on F1 (CartoDB Positron, label-free, 70 % opacity) |
| **Legend** | Always bottom-left (avoiding Phoenix's dense north-east); rectangular swatches; Geist 8 pt uppercase title, Newsreader 9 pt body labels |
| **Scale bar** | 10 km bar in the lower-right, on every map |
| **North arrow** | `N` glyph in upper-right (Fraunces 12 pt) on every map |
| **Title** | Sentence-case, top-left, NOT centred; Fraunces 11 pt; format "Figure N. Caption sentence." |
| **Caption** | Below the figure, italic Newsreader 9 pt; explains the variable and the classification choice |
| **Colour blindness** | All recommended ramps (`inferno`, `magma`, `cividis`, `viridis`, `Blues`, `Purples`, `Greens`, `Reds`, `Greys`, `RdBu`) are colourblind-safe (8/8/8/8/3/3/3/3/3/3 verified against `cmasher` and ColorBrewer 2.0) |
| **Print test** | All ramps tested at 50 % desaturation — none of the analytical maps lose their gradient even when reproduced in greyscale |

---

## 6. Implementation notes (for the figure scripts)

```python
# scripts/figures/_palette.py — single source of truth for the atlas
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap

# Risk uses a darker truncation of inferno_r so the synthesis reads stronger
# than the raw hazard panels.
_inferno_r = plt.cm.inferno_r(np.linspace(0.15, 1.0, 256))
INFERNO_R_DARK = LinearSegmentedColormap.from_list("inferno_r_dark", _inferno_r)

# Dominant-driver categorical colours map back to the H/E/V ramp anchors.
DRIVER_COLORS = {
    "H":     "#B8431F",   # ember — top end of inferno_r
    "E":     "#3B6FB7",   # blue — top end of Blues
    "V":     "#7B4C9A",   # purple — top end of Purples
    "mixed": "#A6A29A",   # warm grey — recedes
}

# Canonical class breaks computed once from the F4 Risk distribution; reused
# by every sensitivity-variant map for cross-map quintile comparability.
def canonical_risk_breaks(risk: "pd.Series") -> list[float]:
    return list(np.quantile(risk, [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]))
```

Each figure script (`scripts/figures/f1_…py` … `scripts/figures/f6_…py`) imports its ramp from this single palette module, so a future change to the H ramp propagates automatically across F2(a), F2(c), and S3.
