# Nocturnal Thermal Inequality in Phoenix, Arizona: A Spatial Risk Assessment of Hazard, Exposure, and Vulnerability

**Course code:** GEOG70812
**Student ID:** 14339293
**Word count:** 1,997 (excluding figure captions, numbers in tables, references, and data acknowledgements per assignment guidelines)

---

## 1. Introduction

Urban heat is a dominant environmental hazard in arid cities, where built surfaces with high thermal admittance store solar energy by day and re-radiate it after sunset (Oke, 1982; Arnfield, 2003). The result is a sustained nocturnal warm anomaly that prevents physiological recovery and amplifies heat-related mortality (Harlan et al., 2006). In Phoenix, Arizona, this thermal-battery effect is particularly acute: surrounded by desert that cools rapidly after sunset, the urbanised core retains heat through the night, producing a spatial inversion in which the city is warmer than its rural periphery only at night.

This assessment builds on Assignment 1 (14339293, 2026), which characterised Phoenix's nocturnal thermal-battery effect using MODIS land-surface temperature; the present work extends that single hazard layer into a full hazard–exposure–vulnerability risk assessment. Risk is interpreted in the IPCC AR6 sense (Reisinger et al., 2020) as the joint occurrence of a hazard, an exposed population, and structural conditions reducing that population's capacity to cope. The population of concern is heat-vulnerable subgroups — older residents, low-income households, and outdoor workers — for whom sustained nocturnal heat carries the highest mortality burden in U.S. desert cities (Reid et al., 2009; Hondula et al., 2014; Harlan et al., 2013).

The research question is: _where in Phoenix do nocturnal hazard, population exposure, and social vulnerability coincide most strongly, and which spatially-targeted interventions are appropriate to the dominant driver of risk in each location?_

## 2. Methodology

### 2.1 Hazard data — building on Assignment 1

The hazard layer is constructed from MODIS Aqua MYD11A2 v061 night-time land-surface temperature, averaged over 1 May – 30 September 2023. Summer 2023 was Phoenix's hottest on record (Zachariah et al., 2023); the May–September window matches the standard U.S. Southwest heat-health surveillance period (Anderson and Bell, 2009). The raster was processed in Google Earth Engine with a padded study-area bounding box to ensure complete pixel coverage of all census tracts overlapping the City of Phoenix. The tract framework comprises 387 tracts of the 2025 TIGER/Line vintage that intersect the Phoenix place polygon at any extent above a near-zero sliver threshold.

### 2.2 Hazard processing for risk integration — new work

VIIRS Black Marble VNP46A2 night-light radiance was acquired to operationalise anthropogenic heat (Stathopoulou and Cartalis, 2007; Levin et al., 2020) but was **excluded from H_idx on principled grounds**. First, DNB peaks over Sky Harbor airport, downtown corridors and freeway interchanges — non-residential locations where the receptor is absent (Sailor, 2011). Second, °C and nW cm⁻² sr⁻¹ are incommensurable; combining via max() of normalised ranks would assert top-30 % DNB equivalence to top-30 % LST without physical basis. H_idx is therefore the min-max-normalised MODIS night LST mean only; DNB is retained as a contextual panel (Figure 2b) and a §4 caveat. Tract-mean LST spans 20.9–26.3 °C; DNB 1.9–192 nW cm⁻² sr⁻¹. A per-tract LST coverage fraction is kept as a confidence layer.

### 2.3 Exposure

Exposure is operationalised as population-weighted density (PWD) per tract, computed from WorldPop USA 2020 100 m constrained (Stevens et al., 2015; Tatem, 2017). For each tract `t`, `PWD_t = Σ(pop_p × density_p) / Σ pop_p` over 100 m sub-tract pixels. PWD measures the density experienced by the average resident rather than the average density over the tract, avoiding the desert-dilution bias common to plain-density measures in arid cities (Ottensmann, 2018; Boterman, 2021), following Tuholske et al. (2021). Median PWD is 4,713 residents km⁻² (IQR 3,464–6,294). Because urban density is approximately log-normal (Clark, 1951; Ottensmann, 2018), a log transform is applied before normalisation; without it, a single 206,000 residents km⁻² outlier compresses every other tract's `E_idx` into [0, 0.05] and makes `H × E × V` artefactually H-dominated. Tract-summed WorldPop totals validate against ACS B01003 (median ratio 1.14, IQR 1.02–1.26).

### 2.4 Vulnerability

Vulnerability is constructed from four ACS 2018–2022 5-year tract indicators retrieved via the Census API:

| #   | Indicator                   | ACS variable(s)           | Mechanism                                                                                                            |
| --- | --------------------------- | ------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| V1  | % residents ≥ 65            | B01001 (sex by age)       | Reduced thermoregulation; principal night-mortality cohort (Reid et al., 2009)                                       |
| V2  | % below 100 % poverty       | B17001                    | Energy burden / cooling affordability (Cutter et al., 2003)                                                          |
| V3  | % housing built pre-1980    | B25034                    | Adaptive-capacity gap; AC penetration in pre-1980 stock lags by ~15–20 % in U.S. desert cities (Hayden et al., 2017) |
| V4  | % outdoor-worker occupation | C24050_057E + C24050_071E | Daytime exposure carryover into night recovery deficit (Roelofs and Wegman, 2014; Park et al., 2021)                 |

Direct tract-level air-conditioning data were not available — ACS S2504 publishes AC variables at metropolitan, not tract, level — so V3 uses the validated pre-1980 housing proxy. The composite is `V_idx = mean(V1_norm, V2_norm, V3_norm, V4_norm)`; in Phoenix tracts V_idx ranges 0.04–0.64 (median 0.31).

### 2.5 Integration, classification, uncertainty

Zonal statistics, dasymetric exposure, standardisation and integration were performed in ArcGIS Pro 3.x — chiefly _Zonal Statistics as Table_, _Standardize Field_, _Calculate Composite Index_ and _Calculate Field_. All raw indicators were min-max normalised to [0, 1] before aggregation, preserving the zero-floor required by the multiplicative model. `Risk_t = H_idx × E_idx × V_idx` was rescaled to [0, 1] for cartographic comparability and tracts assigned to risk quintiles. A categorical dominant-driver classification was added: each component was z-scored against the city distribution, and a tract is tagged H-, E-, or V-led if any component exceeds 0.5 σ above the city mean — otherwise _mixed_. The z-score formulation answers "which dimension makes this tract stand out relative to its peers" rather than "which raw value is largest" — the informative question once components share a common scale.

Uncertainty layers retained are: per-tract MODIS coverage fraction (5 of 387 tracts flagged below 30 %; median 0.88); ACS sampling-margin flags where margin-of-error exceeds 30 % of estimate (Spielman and Singleton, 2015); and a with-holes vs gap-filled hazard sensitivity (26/387 tracts cross a quintile). Two further sensitivity tests are reported in § 4: equal-weight versus PCA-derived V weights (PCA via _Calculate Composite Index_), and multiplicative versus additive aggregation.

## 3. Results

The composite risk index ranges from 0 to 1 across the 387 Phoenix tracts (Figure 4), with a strong concentration of high-risk tracts in central and south Phoenix and lower values along the affluent northern and eastern fringes. The dominant-driver classification (Figure 5) decomposes the city into 158 _mixed_-led tracts, 103 _V-led_, 70 _H-led_, and 56 _E-led_. Within the highest-risk quintile (78 tracts), the composition shifts substantially: V-led tracts dominate (n = 48), followed by H-led (n = 20) and E-led (n = 10), revealing that **vulnerability is the discriminating factor among Phoenix's most-at-risk neighbourhoods rather than hazard intensity per se**. The mean component values for the top-quintile tracts are H_idx 0.68, E_idx 0.67, and V_idx 0.45 — approximately three times the V_idx of the bottom risk quintile (V_idx 0.16), confirming that the risk gradient across Phoenix tracts is driven principally by the vulnerability composite once hazard and exposure exceed minimum thresholds.

Figure 2 shows the hazard input (panel a — MODIS night LST) alongside the contextual DNB layer (panel b). Mean LST peaks in the contiguous urbanised core, consistent with the thermal-battery interpretation advanced in Assignment 1 but now spatially explicit at tract resolution. DNB peaks more sharply over commercial corridors, freeway interchanges and the airport — a non-residential spatial signature that motivated its exclusion from H_idx (§2.2). Where DNB-bright cells abut residential tracts, waste-heat spillover into the residential receptor is plausible but not modelled here; this is acknowledged as a limitation in §4.

The exposure layer (Figure 3a) shows an asymmetric distribution: PWD is concentrated in central Phoenix and the older inner-ring neighbourhoods, with substantially lower densities in the suburban fringes despite their non-trivial total populations. The vulnerability composite (Figure 3b) is geographically distinct from exposure, with the highest values in south Phoenix, parts of west Phoenix, and a band of older inner-city tracts — areas where pre-1980 housing, poverty, and outdoor-worker occupation share a common spatial footprint.

The single highest-risk tract is GEOID 04013114900 (V-led; LST 25.0 °C, Risk = 1.00 after rescaling), located in central-south Phoenix. The next four ranked tracts (04013113301, 04013113900, 04013113502, 04013113202) are all H-led tracts in the central-east heat corridor with mean nocturnal LST above 25.5 °C. Of the ten highest-risk tracts, seven are H-led and three are V-led, with no E-led tracts in the top decile — exposure dominance occurs at slightly lower absolute risk levels.

## 4. Discussion

The spatial pattern observed is consistent with prior Phoenix-specific heat-vulnerability work. Harlan, Declet-Barreto et al. (2013) identified south-central Phoenix as the focal area for heat-mortality risk in Maricopa County; the present analysis reaches the same area independently through a different methodological route (multiplicative `H × E × V` rather than the SoVI-style additive composite they used). Hondula et al. (2014) similarly placed the highest-risk tracts in Phoenix's older urbanised core, with vulnerability indicators driving the geographic distribution rather than absolute temperature. The convergence of these two independent analytical traditions on the same spatial pattern strengthens external validity. Keith et al. (2021) document that the Phoenix Office of Heat Response & Mitigation has, since 2021, prioritised these same neighbourhoods for tree-canopy and cool-roof investment, providing institutional confirmation of the analytical result.

Sensitivity testing supports the analytical choices. Substituting plain ACS-density / land-area exposure for PWD gives a top-quintile Jaccard of 0.84 and Spearman ρ of 0.97 — confirming that the PWD refinement adds intra-tract resolution without artefactually shifting the ranking. PCA-derived V weights (PC1 explaining 60.4 % of variance) agree with the equal-weight composite at Jaccard 0.79, supporting equal weighting as a defensible default. Multiplicative versus additive aggregation produces Spearman ρ = 0.96, and substituting the gap-filled MODIS hazard for the with-holes raster moves only 22 of 387 tracts (5.7 %) across quintile boundaries.

Three limitations require acknowledgement. LST diverges from canopy-level T_air over heterogeneous urban surfaces (Venter et al., 2021) — carried forward from Assignment 1. ACS 5-year tract estimates carry sampling margins of error that propagate into V (Spielman and Singleton, 2015). Anthropogenic waste-heat (Sailor, 2011) was excluded from H_idx (§2.2); advective spillover from DNB-bright non-residential cells into adjacent residential tracts remains unmodelled.

The structural pathway through which racial and ethnic identity operates in Phoenix heat risk is captured indirectly here: V4 (outdoor-worker occupation) measures the mechanism — daytime construction, agricultural, and transport-and-material-moving employment — through which Hispanic/Latino residents (48 % of Arizona's outdoor workforce despite being 32 % of the state population; Broadbent et al., 2021) experience elevated nocturnal heat-mortality risk in Maricopa County (Harlan, Declet-Barreto et al., 2013). This avoids treating ethnicity itself as a vulnerability trait while preserving the structural argument.

## 5. Recommendations

Driver-prescriptive interventions follow directly from the dominant-driver classification (Figure 5). Each class admits a different appropriate intervention class:

| Dominant driver | Primary intervention                                         | Lead actor                                   |
| --------------- | ------------------------------------------------------------ | -------------------------------------------- |
| H-led           | Cool-roof retrofit; high-albedo paving                       | Phoenix Office of Heat Response & Mitigation |
| E-led           | Heat-warning outreach + overnight cooling-resource expansion | City + Maricopa Association of Governments   |
| V-led           | Weatherisation + AC-installation grants for pre-1980 housing | Maricopa County Public Health + LIHEAP       |
| Mixed           | Integrated heat-action zone planning combining the above     | Phoenix Office of Heat Response (lead)       |

Within the top risk quintile, V-led tracts (n = 48) are the largest priority class, with weatherisation and AC-installation grants for older housing the highest-leverage intervention. Cool-roof retrofitting (Akbari et al., 2009; Middel et al., 2015) directly extends Assignment 1's thermal-battery argument: reducing daytime storage cuts nocturnal discharge driving H_idx. Tree-canopy expansion (Lai et al., 2019; Konarska et al., 2016) addresses the same mechanism through sky-view-factor cooling. The two intervention surfaces (Figure 6) identify 46 priority tracts (top-quintile Risk × top-decile of either surface), of which **28 fall in both top deciles** — combined-intervention targets. The highest-priority tract (GEOID 04013114900) carries Risk = 1.00 with mean canopy 1.2 % and impervious surface 52 %, exemplifying the desert-city pattern of severe canopy deficit alongside near-saturated impervious cover.

Targeted cool-roof deployment to V-led tracts is empirically supported: Broadbent et al. (2021) show that prioritising cool-roof installation in Maricopa neighbourhoods of highest population heat sensitivity is 3–5× more effective than uniform deployment. The Nature Conservancy's economic assessment estimates a $5.25 return per $1 invested in cool-roof retrofitting across the Phoenix Metro Area, with $280 M annual savings by 2030 if one-third of roofs are converted (TNC, 2021). These align with the Phoenix Heat Action Plan (Keith et al., 2021); the present analysis adds tract-level specificity and driver-disaggregated targeting the action plan does not formalise. The Phoenix Trees Equity Initiative is the delivery agency for canopy expansion; LIHEAP and Maricopa County Public Health are the channels for energy-burden and AC-installation interventions in V-led tracts.

## 6. Conclusion

This assessment demonstrates that nocturnal heat risk in Phoenix concentrates where social vulnerability — older housing, poverty, outdoor-worker occupation, elderly population — intersects with thermal-storage hotspots, rather than where any single component peaks alone. The methodological contributions are PWD-based exposure, the principled exclusion of incommensurable DNB radiance from H_idx, and z-score dominant-driver classification within an IPCC AR6 framework. LST↔T_air divergence, ACS sampling margins and unmodelled waste-heat spillover constrain absolute magnitudes but not the relative tract ordering. The driver-prescriptive logic supports the Phoenix Office of Heat Response & Mitigation in targeting weatherisation, AC-installation and tree-canopy investment to high-risk V-led tracts.

---

_Data acknowledgements: see `report/data_acknowledgements.md`._
_References: see `report/references.bib`._

---
