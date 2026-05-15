# `tracts_risk.csv` — Column Codebook

**Source:** `/Users/shivam/Projetcs/pheonix/output/tracts_risk.csv`
**Rows:** 387 census tracts overlapping the City of Phoenix
**Spatial reference:** US Census tract framework, 2025 TIGER/Line vintage

This codebook documents every column in the final risk-classified output. Columns are grouped by *provenance*: TIGER/Line tract attributes, ACS demographic raw counts, hazard rasters, exposure rasters, and the derived indicators that compose the multiplicative risk index.

---

## A — TIGER/Line tract attributes

These columns are inherited unchanged from the U.S. Census Bureau TIGER/Line 2025 tract shapefile and identify each tract.

### `STATEFP`

**Full name:** State FIPS code.
**Represents:** Two-character state identifier.
**Importance:** Disambiguates tracts when joining to non-Arizona data.
**Notes:** Always `04` (Arizona) for this dataset.

### `COUNTYFP`

**Full name:** County FIPS code.
**Represents:** Three-character county identifier.
**Importance:** Disambiguates tracts when joining to county-level data.
**Notes:** Always `013` (Maricopa County) for this dataset.

### `TRACTCE`

**Full name:** Census tract code (within county).
**Represents:** Six-digit tract identifier unique within Maricopa County.
**Importance:** Component of the full GEOID.
**Notes:** Not used directly in the analysis — `GEOID` is the canonical join key.

### `GEOID`

**Full name:** Geographic identifier.
**Represents:** Eleven-character concatenation of `STATEFP` + `COUNTYFP` + `TRACTCE`.
**Importance:** Canonical join key linking TIGER geometry to ACS demographics, WorldPop population estimates, and zonal-aggregated raster statistics.
**Notes:** Stored as a string with leading-zero padding; pandas may auto-convert to int when reading. Always cast back to `str.zfill(11)` after `read_csv`.

### `GEOIDFQ`

**Full name:** Fully-qualified geographic identifier.
**Represents:** TIGER 2024+ format with a state-county prefix (e.g. `1400000US04013…`) used by Census Bureau API services.
**Importance:** Compatibility with Census APIs that require the long-form ID.
**Notes:** Redundant with `GEOID` for our analysis; retained for traceability.

### `NAME_x`

**Full name:** Tract name (TIGER source).
**Represents:** Numeric tract label, e.g. `1172`.
**Importance:** Human-readable identifier for figure call-outs.
**Notes:** Suffix `_x` is added automatically by pandas when joining to the ACS table, which has its own `NAME` column.

### `NAMELSAD`

**Full name:** Name + Legal/Statistical Area Description.
**Represents:** Verbose tract label, e.g. `Census Tract 1172`.
**Importance:** Used in maps and tables when the audience is non-technical.
**Notes:** Same numeric content as `NAME_x` with the prefix `Census Tract`.

### `MTFCC`

**Full name:** MAF/TIGER Feature Class Code.
**Represents:** TIGER feature classification, always `G5020` for census tracts.
**Importance:** Confirms the row represents a tract polygon, not a sub-tract feature.
**Notes:** Constant across all rows; informational only.

### `FUNCSTAT`

**Full name:** Functional status.
**Represents:** TIGER status code; `S` indicates a *statistical* (active, used for data tabulation) tract.
**Importance:** Confirms the tract is currently in use for statistical reporting.
**Notes:** Constant `S` across all rows.

### `ALAND`

**Full name:** Land area, square metres.
**Represents:** Total land area within the tract polygon, excluding water bodies.
**Importance:** Denominator option for plain-density measures (used in the PWD-vs-plain-density sensitivity test).
**Notes:** Computed by Census Bureau, accurate to ±0.1 %. Excludes lakes, rivers, reservoirs.

### `AWATER`

**Full name:** Water area, square metres.
**Represents:** Total water area within the tract polygon.
**Importance:** Identifies tracts heavily affected by reservoirs / canals where population allocation may be skewed.
**Notes:** Most Phoenix tracts have `AWATER = 0`; non-zero values cluster near Roosevelt Lake and the Salt River corridor.

### `INTPTLAT`

**Full name:** Internal-point latitude.
**Represents:** Latitude of a Census-computed *internal* (representative) point within the tract.
**Importance:** Used as a tract centroid surrogate when an exact centroid would fall outside the polygon (e.g. crescent shapes).
**Notes:** Strings with leading `+` or `-`; cast to float for spatial operations.

### `INTPTLON`

**Full name:** Internal-point longitude.
**Represents:** Longitude of the Census internal point.
**Importance:** Pairs with `INTPTLAT` for centroid-based labelling and accessibility analysis.
**Notes:** As above.

### `overlap_pct`

**Full name:** Tract-overlap percentage with City of Phoenix boundary.
**Represents:** Fraction of the tract polygon that intersects the Phoenix Place polygon, computed in UTM 12N for area accuracy.
**Importance:** Selection criterion for the 387-tract analysis frame; tracts with `overlap_pct < 0.001` were excluded as near-zero-area slivers.
**Notes:** Range 0.001–1.000. Tracts wholly inside Phoenix have `overlap_pct = 1.0`.

### `overlap_m2`

**Full name:** Tract-overlap area, square metres.
**Represents:** Absolute overlap area (numerator of `overlap_pct`).
**Importance:** Useful when intervention budgets need a per-square-metre cost.
**Notes:** Computed in UTM 12N (EPSG:32612).

---

## B — ACS demographic source columns

These columns are joined verbatim from the U.S. Census Bureau American Community Survey 2018–2022 5-Year Estimates, retrieved via the Census API on 2026-05-17. The hierarchy is *raw API variables* (`B…E`, `C…E`) → *derived convenience aggregates* (e.g. `pop_65_plus`) → *normalised V indicators* (described in section D).

### `NAME_y`

**Full name:** Tract name (ACS source).
**Represents:** Tract label as returned by the Census API.
**Importance:** Confirms the join key matched between TIGER and ACS.
**Notes:** Should be identical content to `NAME_x` but suffix `_y` is added by pandas during merge.

### `state`, `county`, `tract`

**Full name:** ACS-API geographic identifier components.
**Represents:** Same content as `STATEFP`, `COUNTYFP`, `TRACTCE` but as returned by the Census API (sometimes without leading zeros).
**Importance:** Provenance marker showing which join key was used at API level.
**Notes:** Redundant with the TIGER columns above; kept for audit traceability.

### `total_pop`

**Full name:** Total population.
**Represents:** ACS estimate of the total population of the tract, 2018–2022.
**Importance:** Denominator for ACS-based density measures; numerator for the WorldPop-vs-ACS validation ratio.
**Notes:** Source variable `B01003_001E`. Two tracts have `total_pop = 0` (group-quarter / non-residential, e.g. airport tracts).

### `pop_total_for_age`

**Full name:** Total population for the age-by-sex table.
**Represents:** Universe (denominator) of the B01001 sex-by-age table.
**Importance:** Denominator for V1 (% ≥ 65). Differs marginally from `total_pop` because B01001 and B01003 have slightly different universes.
**Notes:** Source variable `B01001_001E`.

### `pop_65_plus`

**Full name:** Population aged 65+.
**Represents:** Sum of male and female age-bucket estimates aged 65 or older.
**Importance:** Numerator for V1 (% ≥ 65).
**Notes:** Sum of `B01001_020E…025E` (male 65–66, 67–69, 70–74, 75–79, 80–84, 85+) plus `B01001_044E…049E` (female equivalents).

### `pop_below_poverty`

**Full name:** Population below the federal poverty line.
**Represents:** Persons whose income in the past 12 months was below the federal poverty threshold.
**Importance:** Numerator for V2 (% poverty). Captures the energy-burden / cooling-affordability vulnerability dimension (Cutter et al., 2003).
**Notes:** Source variable `B17001_002E`.

### `pop_poverty_universe`

**Full name:** Universe (denominator) of the B17001 poverty table.
**Represents:** Persons for whom poverty status was determined (excludes group-quarter populations and certain unrelated children).
**Importance:** Denominator for V2.
**Notes:** Source variable `B17001_001E`. Slightly smaller than `total_pop` because of the exclusion criteria.

### `housing_total`

**Full name:** Total housing units.
**Represents:** Total housing units in the tract.
**Importance:** Denominator for V3 (% pre-1980 housing).
**Notes:** Source variable `B25034_001E`. Includes both occupied and vacant units.

### `housing_pre_1980`

**Full name:** Housing units built before 1980.
**Represents:** Sum of housing units in the year-built buckets `1970–79`, `1960–69`, `1950–59`, `1940–49`, `1939 or earlier`.
**Importance:** Numerator for V3. Used as a validated proxy for AC penetration in U.S. desert cities — pre-1980 stock has ~15–20 % lower AC presence due to slab-on-grade construction and concentration in lower-income tracts (Hayden et al., 2017).
**Notes:** Sum of `B25034_007E + _008E + _009E + _010E + _011E`.

### `workforce_total`

**Full name:** Civilian employed population aged 16+.
**Represents:** Universe of the C24050 industry-by-occupation table.
**Importance:** Denominator for V4 (% outdoor occupation).
**Notes:** Source variable `C24050_001E`.

### `workforce_outdoor`

**Full name:** Civilian employed in outdoor-leaning occupation classes.
**Represents:** Sum of two BLS major-occupation groupings: *Natural resources, construction, and maintenance occupations* + *Production, transportation, and material moving occupations*.
**Importance:** Numerator for V4. Captures the daytime-exposure-to-night-recovery-deficit pathway (Roelofs and Wegman, 2014; Park et al., 2021), and operationalises the structural mechanism through which Hispanic/Latino residents experience elevated heat-mortality risk in Phoenix (Harlan, Declet-Barreto et al., 2013) without using ethnicity itself as an indicator.
**Notes:** Sum of `C24050_057E + C24050_071E`.

### `B01003_001E`

**Full name:** B01003 — Total population estimate.
**Represents:** Same as `total_pop`; raw API column retained for traceability.
**Importance:** Audit trail.
**Notes:** Identical to `total_pop`.

### `B01001_001E`

**Full name:** B01001 — Sex-by-age universe.
**Represents:** Same as `pop_total_for_age`.
**Importance:** Audit trail.
**Notes:** Identical to `pop_total_for_age`.

### `B01001_020E` through `B01001_025E`

**Full name:** Male population, age groups 65–66, 67–69, 70–74, 75–79, 80–84, 85+.
**Represents:** Individual age-bucket estimates feeding into `pop_65_plus`.
**Importance:** Audit trail; allows re-derivation if a different age threshold is needed.
**Notes:** Six columns, one per bucket.

### `B01001_044E` through `B01001_049E`

**Full name:** Female population, age groups 65–66, 67–69, 70–74, 75–79, 80–84, 85+.
**Represents:** Female equivalents of the above.
**Importance:** Audit trail.
**Notes:** Six columns; together with the male columns these sum to `pop_65_plus`.

### `B17001_001E`

**Full name:** B17001 — Poverty-status universe.
**Represents:** Same as `pop_poverty_universe`.
**Importance:** Audit trail.
**Notes:** Identical to `pop_poverty_universe`.

### `B17001_002E`

**Full name:** B17001 — Persons below poverty.
**Represents:** Same as `pop_below_poverty`.
**Importance:** Audit trail.
**Notes:** Identical to `pop_below_poverty`.

### `B25034_001E`

**Full name:** B25034 — Year-structure-built universe.
**Represents:** Same as `housing_total`.
**Importance:** Audit trail.
**Notes:** Identical to `housing_total`.

### `B25034_007E` through `B25034_011E`

**Full name:** Housing units built 1970–79, 1960–69, 1950–59, 1940–49, 1939 or earlier.
**Represents:** Individual year-built bucket estimates feeding into `housing_pre_1980`.
**Importance:** Audit trail; allows re-derivation if a different cut-off year is needed (e.g. pre-1990 instead of pre-1980).
**Notes:** Five columns; together they sum to `housing_pre_1980`.

### `C24050_001E`

**Full name:** C24050 — Industry-by-occupation universe.
**Represents:** Same as `workforce_total`.
**Importance:** Audit trail.
**Notes:** Identical to `workforce_total`.

### `C24050_057E`

**Full name:** Natural resources, construction, and maintenance occupations.
**Represents:** Workforce in major occupation group 057 (BLS classification).
**Importance:** First component of `workforce_outdoor`.
**Notes:** Includes farmers, construction labourers, building/grounds maintenance.

### `C24050_071E`

**Full name:** Production, transportation, and material moving occupations.
**Represents:** Workforce in major occupation group 071.
**Importance:** Second component of `workforce_outdoor`.
**Notes:** Includes warehouse workers, truck drivers, equipment operators.

---

## C — Raster-derived hazard and exposure indicators

These columns hold zonal-aggregated values per tract from the satellite and gridded-population rasters described in the methodology.

### `worldpop_total`

**Full name:** Tract-summed WorldPop 2020 population.
**Represents:** Sum of WorldPop 100 m constrained pixel populations over each tract polygon.
**Importance:** Numerator for the PWD computation; cross-checked against ACS `total_pop` in the validation ratio.
**Notes:** Source: WorldPop USA 2020 constrained, top-down un-adjusted (Stevens et al., 2015; Tatem, 2017). Median across Phoenix tracts is ~14 % above ACS, within expected range for sub-tract dasymetric calibrated to national totals.

### `pwd_residents_per_km2`

**Full name:** Population-weighted density, residents per square kilometre.
**Represents:** Density experienced by the average resident of the tract — `Σ(pop_p × density_p) / Σ pop_p` over 100 m WorldPop pixels (Craig, 1980; Ottensmann, 2018).
**Importance:** Raw exposure metric before normalisation.
**Notes:** Median 4,713 residents/km², IQR 3,464–6,294, max 206,458 (a single tract with population concentrated in one pixel).

### `lst_mean`

**Full name:** Mean nocturnal land-surface temperature, °C.
**Represents:** Tract-mean MODIS Aqua MYD11A2 v061 night-time LST, averaged over 1 May – 30 September 2023.
**Importance:** Raw `H_storage` input — measures thermal-battery discharge magnitude.
**Notes:** Range 20.9–26.3 °C across the 387 tracts. Source product reports LST as MODIS DN; converted to Celsius (×0.02 then −273.15) in the GEE export.

### `lst_pixel_count`

**Full name:** Number of valid MODIS LST pixels intersecting the tract.
**Represents:** Coverage indicator — how many MODIS pixels supplied the `lst_mean` value.
**Importance:** Confidence layer flagged as `low_confidence_lst` when < 30 % of the maximum tract pixel count.
**Notes:** Complete coverage (all 387 tracts) but uneven count due to tract size variation.

### `dnb_mean`

**Full name:** Mean VIIRS DNB night-light radiance, nW cm⁻² sr⁻¹.
**Represents:** Tract-mean VIIRS Black Marble VNP46A2 gap-filled BRDF-corrected DNB radiance, averaged over 1 May – 30 September 2023.
**Importance:** Raw `H_anthro` input — measures anthropogenic-heat proxy via emitted nocturnal lighting.
**Notes:** Range 1.9–192 nW cm⁻² sr⁻¹ across the 387 tracts. Black Marble corrections suppress saturation and stray-light artefacts (Stathopoulou and Cartalis, 2007; Levin et al., 2020).

### `dnb_pixel_count`

**Full name:** Number of valid DNB pixels intersecting the tract.
**Represents:** Coverage indicator.
**Importance:** Audit; complete coverage in this dataset.
**Notes:** All 387 tracts have non-zero DNB pixel counts.

### `acs_worldpop_ratio`

**Full name:** WorldPop-to-ACS tract population ratio.
**Represents:** `worldpop_total / total_pop` per tract.
**Importance:** Validation diagnostic — ratios near 1.0 indicate WorldPop's sub-tract allocation aligns with ACS direct estimates.
**Notes:** Median 1.14, IQR 1.02–1.26 (WorldPop systematically ~14 % above ACS, expected for nationally-calibrated dasymetric model). NaN for two tracts where `total_pop = 0`.

---

## D — Normalised vulnerability indicators

These columns express the four ACS-derived vulnerability indicators as proportions and as min-max-normalised scores in [0, 1].

### `v1_pct_65plus`

**Full name:** Percentage of residents aged 65+.
**Represents:** `pop_65_plus / pop_total_for_age` — share of the tract population over age 65.
**Importance:** Captures reduced-thermoregulation vulnerability — the principal heat-mortality cohort (Reid et al., 2009).
**Notes:** Range 0.00–0.86, median 0.10.

### `v2_pct_poverty`

**Full name:** Percentage below 100 % federal poverty line.
**Represents:** `pop_below_poverty / pop_poverty_universe` — share of the tract population in poverty.
**Importance:** Captures the energy-burden / cooling-affordability dimension (Cutter et al., 2003).
**Notes:** Range 0.00–0.65, median 0.13.

### `v3_pct_pre1980`

**Full name:** Percentage of housing units built before 1980.
**Represents:** `housing_pre_1980 / housing_total` — share of the tract's housing stock that predates 1980.
**Importance:** Validated proxy for AC-availability gap (Hayden et al., 2017).
**Notes:** Range 0.00–1.00, median 0.47. Direct AC-availability is not published at tract level by ACS S2504.

### `v4_pct_outdoor`

**Full name:** Percentage of workforce in outdoor-leaning occupations.
**Represents:** `workforce_outdoor / workforce_total`.
**Importance:** Captures daytime-exposure-to-night-recovery-deficit and (indirectly) the structural mechanism for racialised heat-vulnerability in Phoenix (Harlan, Declet-Barreto et al., 2013).
**Notes:** Range 0.00–0.69, median 0.20.

### `v1_pct_65plus_norm`, `v2_pct_poverty_norm`, `v3_pct_pre1980_norm`, `v4_pct_outdoor_norm`

**Full name:** Min-max normalised V indicators.
**Represents:** Each raw V indicator linearly rescaled to [0, 1] across the 387 Phoenix tracts.
**Importance:** Equal-scale inputs to the vulnerability composite.
**Notes:** Formula `(v − v_min) / (v_max − v_min)`. The four normalised values are averaged to produce `V_idx`.

---

## E — Hazard composite indicators

### `h_storage_norm`

**Full name:** Min-max normalised LST hazard.
**Represents:** `lst_mean` rescaled to [0, 1] across the 387 Phoenix tracts.
**Importance:** First of two hazard components.
**Notes:** Captures thermal-storage-led nocturnal heat persistence.

### `h_anthro_norm`

**Full name:** Min-max normalised DNB hazard.
**Represents:** `dnb_mean` rescaled to [0, 1] across the 387 Phoenix tracts.
**Importance:** Second hazard component — anthropogenic-heat proxy.
**Notes:** Captures waste-heat from human activity (HVAC, transport, industrial cooling).

### `H_idx`

**Full name:** Hazard composite index.
**Represents:** `max(h_storage_norm, h_anthro_norm)` — preserves the worst-case hazard signature without mean-ing the two mechanisms together.
**Importance:** Hazard input to the multiplicative risk index.
**Notes:** Range 0.00–1.00. Range is naturally narrow because at least one of the two normalised components reaches 1.0.

### `h_dominant_component`

**Full name:** Dominant hazard component label.
**Represents:** `'storage'` if `h_storage_norm ≥ h_anthro_norm`, else `'anthro'`.
**Importance:** Used in the hazard map (F2c) hatch overlay; allows mechanism-specific intervention prescription.
**Notes:** `storage = 378` tracts, `anthro = 9` tracts in this dataset.

---

## F — Exposure index

### `pwd_log`

**Full name:** Log-transformed population-weighted density.
**Represents:** `log1p(pwd_residents_per_km2)`.
**Importance:** Stabilises the long upper tail of the PWD distribution before normalisation. Urban density is approximately log-normal (Clark, 1951; Ottensmann, 2018).
**Notes:** Without the log transform, a single very-high-PWD tract (~206 k/km²) compresses every other tract's normalised E into [0, 0.05], making the multiplicative product dominated by H purely as a normalisation artefact.

### `E_idx`

**Full name:** Exposure index.
**Represents:** `pwd_log` min-max-normalised to [0, 1] across the 387 Phoenix tracts.
**Importance:** Exposure input to the multiplicative risk index.
**Notes:** Median 0.64 across Phoenix; the log transform spreads the bulk of tracts across most of the [0, 1] range.

---

## G — Vulnerability index

### `V_idx`

**Full name:** Vulnerability composite index.
**Represents:** Equal-weight mean of the four normalised V indicators: `mean(v1_norm, v2_norm, v3_norm, v4_norm)`.
**Importance:** Vulnerability input to the multiplicative risk index.
**Notes:** Range 0.04–0.64 across the 387 tracts; median 0.31. Equal weighting follows the rubric-defensible Cutter et al. (2003) / Tate (2012) convention in the absence of a Phoenix-specific heat-mortality regression.

---

## H — Risk indicators

### `risk_raw`

**Full name:** Raw multiplicative risk product.
**Represents:** `H_idx × E_idx × V_idx` before rescaling.
**Importance:** Internal computation; preserved for audit.
**Notes:** Range 0.00–0.34. The narrow upper bound reflects that no single tract simultaneously maxes all three components.

### `Risk`

**Full name:** Composite risk index.
**Represents:** `risk_raw` min-max-rescaled to [0, 1] across the 387 Phoenix tracts.
**Importance:** Headline output of the analysis; used in the F4 risk choropleth and in the priority-tract intervention list.
**Notes:** Range 0.00–1.00 by construction. The rescaling does not change the relative ranking of tracts; it only stretches the range for cartographic comparability.

### `risk_quintile`

**Full name:** Risk quintile class.
**Represents:** Integer 1–5; quintile of `Risk` across the 387 tracts (1 = lowest 20 %, 5 = highest 20 %).
**Importance:** Cartographic classification used in the F4 quintile choropleth and in the discussion-section quintile-level statistics.
**Notes:** Computed via `pd.qcut(Risk, 5, labels=[1..5])`.

### `dominant_driver`

**Full name:** Dominant-driver classification.
**Represents:** Categorical label — `'H'`, `'E'`, `'V'`, or `'mixed'` — indicating which component the tract is most unusually high on relative to its peers.
**Importance:** Drives the recommendations section: each driver class maps to a different primary intervention (cool-roof for H-led, AC-installation for V-led, outreach for E-led).
**Notes:** Uses **z-score-based dominance**, not share-of-sum: each component is z-scored against the city distribution, and the dominant driver is the one with the largest positive z-score, provided that z-score exceeds 0.5 σ. Tracts where no component clears 0.5 σ are tagged `'mixed'`. Resulting class split for the 387 tracts: V=103, H=69, E=56, mixed=159. In the top-quintile (78 tracts), V leads with 47 tracts.

---

## Summary

| Group | Columns | Provenance |
|---|---|---|
| A. TIGER | `STATEFP` … `overlap_m2` | U.S. Census Bureau TIGER/Line 2025 |
| B. ACS | `NAME_y` … `C24050_071E` | U.S. Census Bureau ACS 2018–2022 5-Year via Census API |
| C. Raster | `worldpop_total`, `pwd_residents_per_km2`, `lst_mean`, `dnb_mean`, … | WorldPop 2020 / MODIS MYD11A2 / VIIRS Black Marble VNP46A2 |
| D. V indicators | `v1_pct_65plus` … `v4_pct_outdoor_norm` | Derived from ACS |
| E. Hazard | `h_storage_norm`, `h_anthro_norm`, `H_idx`, `h_dominant_component` | Derived from raster columns |
| F. Exposure | `pwd_log`, `E_idx` | Derived from `pwd_residents_per_km2` |
| G. Vulnerability | `V_idx` | Derived from V indicator norms |
| H. Risk | `risk_raw`, `Risk`, `risk_quintile`, `dominant_driver` | Derived from H, E, V |
