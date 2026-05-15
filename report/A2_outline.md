# A2 — Spatial Risk Assessment of Nocturnal Heat Risk in Phoenix

**Course code:** GEOG70812
**Student ID:** 14339293
**Word count:** *<to be filled at submission, target ≤ 2,000 excluding figure captions, numbers in tables, references and data acknowledgements>*

---

## 1. Introduction (~280 words)

- Heat as urban environmental hazard (Oke, 1982; Arnfield, 2003).
- Phoenix as a desert metropolis exhibiting a thermal-battery effect.
- **A1 acknowledgement (one explicit sentence):** *"This assessment builds on Assignment 1 (\<author surname\>, 2026), which characterised Phoenix's nocturnal thermal-battery effect using MODIS land-surface temperature; A2 extends that hazard characterisation into a full hazard–exposure–vulnerability risk assessment for heat-vulnerable subgroups."*
- IPCC AR6 risk framing (Reisinger et al., 2020): Risk = f(H, E, V).
- Population of concern: heat-vulnerable subgroups (≥65, low-income, outdoor workers).
- Research question: *Where in Phoenix do nocturnal hazard, exposure, and vulnerability coincide, and which interventions are spatially appropriate?*

## 2. Methodology (~620 words)

### 2.1 Hazard data — building on A1 (~80w)

- MODIS Aqua MYD11A2 v061, night-time mean, **1 May – 30 September 2023** (single-year case-study composite; record summer per Zachariah et al. 2023; standard U.S. Southwest heat-health window per Anderson & Bell 2009). Source / dates / CRS.
- ESA WorldCover layer used in A1 *not* re-used for A2's exposure denominator (replaced by WorldPop, see § 2.3).

### 2.2 Hazard processing for risk integration — new work (~120w)

- Two-component hazard with VIIRS Black Marble VNP46A2 night-light radiance as anthropogenic-heat proxy (Stathopoulou & Cartalis 2007; Levin et al. 2020).
- `H_idx = minmax(LST)` (LST-only). DNB acquired but excluded from H_idx on principled grounds (receptor mismatch + commensurability; Sailor 2011) — kept as Figure 2b context only.
- Per-tract `lst_coverage_fraction` retained as confidence layer (<30 % flagged low-confidence).
- F2 distinct from A1: tract-aggregated 3-panel quintile choropleth, not a continuous swipe.

### 2.3 Exposure (~120w)

- Population-weighted density (PWD) computed from WorldPop USA 2020 100 m constrained.
- `PWD_t = Σ(pop_p × density_p) / Σ pop_p` over 100 m sub-tract pixels with centroid in tract `t`.
- **Log-transform applied to PWD before normalisation** (urban density is approximately log-normal — Clark 1951; Ottensmann 2018). Without it, a single very-dense Phoenix tract (~206 k residents/km²) compresses every other tract's E_idx into [0, 0.05] and makes the multiplicative product H × E × V dominated by H purely as a normalisation artefact. With the log, median E_idx ≈ 0.64 and the long upper tail is reined in.
- Cite Stevens et al. 2015; Tatem 2017; Tuholske et al. 2021; Ottensmann 2018; Boterman 2021; Craig 1980; Clark 1951.
- ACS B01003 cross-validation: median ratio 1.14 (WorldPop ~14 % higher than ACS, IQR 1.02–1.26, 385/387 tracts with non-zero ACS).

### 2.4 Vulnerability (~160w)

| # | Indicator | ACS table | Mechanism |
|---|---|---|---|
| V1 | % residents ≥ 65 | B01001 | Reduced thermoregulation (Reid et al. 2009) |
| V2 | % below 100% poverty | B17001 | Energy burden / AC affordability (Cutter et al. 2003) |
| V3 | Direct AC if available else **% pre-1980 housing** | S2504 / B25034 | Adaptive-capacity gap (Hayden et al. 2017) |
| V4 | % outdoor-worker occupation | B24050 | Exposure-recovery deficit (Roelofs & Wegman 2014; Park et al. 2021) |

- All four min-max normalised; `V_idx = mean(V1_norm, V2_norm, V3_norm, V4_norm)`.

### 2.5 Integration, classification, uncertainty, sensitivity (~140w)

- `Risk_t = H_idx × E_idx × V_idx`, rescaled to [0, 1].
- Quintile classification.
- **Dominant-driver categorical map** uses **per-component z-scores** across the 387 tracts (driver = component with largest positive z; "mixed" if no component ≥ 0.5σ above the city mean). Z-scoring answers *which dimension makes this tract stand out relative to its peers?*, which is the meaningful question after PWD log-transform makes E_idx universally high in absolute terms. Cite Anselin 1995 for the 0.5σ "notably above average" convention.
- Resulting category counts: V = 103, H = 69, E = 56, mixed = 159. **Top-quintile risk subset (n = 78) is V-led for 47 tracts, H-led for 20, E-led for 11** — vulnerability is the dominant driver in the highest-risk Phoenix tracts.
- Uncertainty: LST coverage fraction, ACS MOE flags.
- Sensitivity tests (results in § 4): PCA-vs-equal weights for V; multiplicative-vs-additive aggregation; *(optional, word-count permitting)* gap-filled vs. with-holes hazard; PWD vs. plain ACS÷ALAND.

## 3. Results (~380 words)

- F2 walkthrough: panel (a) MODIS LST = H_idx input; panel (b) VIIRS DNB context (excluded from H_idx). DNB peaks over Sky Harbor / downtown / freeway interchanges — non-residential signature that motivated the exclusion. Tract-mean DNB range: 1.9–192 nW/cm²/sr (median 43).
- F3 walkthrough: PWD pattern (central core vs. fringe); V composite distribution. PWD median 4,713 residents/km², Q3 6,294, max 206 k (one tract concentrated in a single high-density pixel; flagged as a known limitation).
- F4: composite risk quintile distribution; named top-decile tracts.
- F5: dominant-driver mix — **mixed = 159 tracts, V = 103, H = 69, E = 56**; in the top risk quintile (n = 78) the split inverts to **V = 47, H = 20, E = 11**, indicating that vulnerability is the dominant driver in the highest-risk Phoenix tracts.
- Coverage-fraction caveats inline (e.g., "(n = 78 tracts in top quintile, mean LST coverage = 0.84)").

## 4. Discussion (~360 words)

- Spatial-pattern interpretation (where does the multiplicative product peak?).
- Agreement / divergence with **Hondula et al. 2014**, **Keith et al. 2021**, **Harlan, Declet-Barreto et al. 2013**.
- Sensitivity-test results (S1 Jaccard, S2 Spearman ρ, optional S3/S4 numbers from script 08).
- A1-derived limitation: LST ↔ T_air gap explicitly carried forward.
- ACS sampling-uncertainty implications (Spielman & Singleton 2015).
- One sentence: race-via-occupation pathway — V4 captures the structural mechanism through which Hispanic/Latino residents experience elevated heat-mortality risk in Phoenix (Harlan, Declet-Barreto et al. 2013).

## 5. Recommendations (~260 words)

| Dominant driver | Primary intervention | Actor |
|---|---|---|
| H-led (storage) | Cool-roof retrofit (F6a top-decile tracts) | Phoenix Office of Heat Response & Mitigation |
| H-led (anthropogenic) | Targeted urban-form interventions; HVAC efficiency | Office of Heat Response + local utilities |
| E-led | Heat-warning outreach + overnight cooling resources | City + Maricopa Association of Governments |
| V-led (pre-1980 housing share) | Weatherisation + AC-installation grants | Maricopa County Public Health + LIHEAP |
| Mixed / low canopy | Tree-canopy expansion (F6b top-decile tracts) | Phoenix Trees Equity Initiative |

- Named priority tracts from `priority_intervention_tracts.csv`.
- Brief comparison to Keith et al. 2021 (Phoenix Heat Action Plan): agreement on tree-canopy and cool-roof targets; divergence in spatial granularity.

## 6. Conclusion (~100 words) — 4-beat scientific template

1. **Finding** — one sentence: where the H × E × V product concentrates in Phoenix.
2. **Scientific contribution** — one sentence: the analytical value of nocturnal-receptor framing combined with PWD-based exposure for a hot-arid city.
3. **Methodological caveats → research-agenda implications** — one sentence: LST↔T_air gap, ACS uncertainty, single-year temporal frame.
4. **Policy translation** — one sentence: named actor (Phoenix Office of Heat Response & Mitigation) and named mechanism (driver-disaggregated intervention targeting).

---

## Data acknowledgements (excluded from word count)

See `report/data_acknowledgements.md`.

## References (excluded from word count)

See `report/references.bib`.
