# Spatial Risk Assessment of Nocturnal Heat Risk in Phoenix, Arizona: Integrating Hazard, Exposure and Vulnerability at Census-Tract Resolution

**Course code:** GEOG70812
**Student ID:** 14339293
**Word count:** *[approx. 1,950 — needs final tally]*

---

## 1. Introduction

Urban heat is a dominant environmental hazard in arid cities, where built surfaces with high thermal admittance store solar energy by day and re-radiate it after sunset (Oke, 1982; Arnfield, 2003). The result is a sustained nocturnal warm anomaly that prevents physiological recovery and amplifies heat-related mortality (Harlan et al., 2006). In Phoenix, Arizona, this thermal-battery effect is particularly acute: surrounded by desert that cools rapidly after sunset, the urbanised core retains heat through the night, producing a spatial inversion in which the city is warmer than its rural periphery only at night.

This assessment builds on Assignment 1 (14339293, 2026), which characterised Phoenix's nocturnal thermal-battery effect using MODIS land-surface temperature; the present work extends that single hazard layer into a full hazard–exposure–vulnerability risk assessment. Risk is interpreted in the IPCC AR6 sense (Reisinger et al., 2020) as the joint occurrence of a hazard, an exposed population, and structural conditions reducing that population's capacity to cope. The population of concern is heat-vulnerable subgroups — older residents, low-income households, and outdoor workers — for whom sustained nocturnal heat carries the highest mortality burden in U.S. desert cities (Reid et al., 2009; Hondula et al., 2014; Harlan et al., 2013).

The research question is: *where in Phoenix do nocturnal hazard, population exposure, and social vulnerability coincide most strongly, and which spatially-targeted interventions are appropriate to the dominant driver of risk in each location?*

## 2. Methodology

### 2.1 Hazard data — building on Assignment 1

The hazard layer is constructed from MODIS Aqua MYD11A2 v061 night-time land-surface temperature, averaged over 1 May – 30 September 2023. Summer 2023 was Phoenix's hottest on record (Zachariah et al., 2023); the May–September window matches the standard U.S. Southwest heat-health surveillance period (Anderson and Bell, 2009). The raster was processed in Google Earth Engine with a padded study-area bounding box to ensure complete pixel coverage of all census tracts overlapping the City of Phoenix. The tract framework comprises 387 tracts of the 2025 TIGER/Line vintage that intersect the Phoenix place polygon at any extent above a near-zero sliver threshold.

### 2.2 Hazard processing for risk integration — new work

To address the under-treatment of anthropogenic heat noted in the Assignment 1 marker feedback, a second hazard component was added: VIIRS Black Marble VNP46A2 daily night-light radiance, averaged over the same 1 May – 30 September 2023 window. The Black Marble product is gap-filled, BRDF-corrected, and atmospherically corrected, mitigating saturation and stray-light artefacts in dense urban cores (Stathopoulou and Cartalis, 2007; Levin et al., 2020). Both components were zonal-aggregated to tract level using `all_touched=True`. The two components were independently min-max normalised to [0, 1] and combined as `H_idx = max(H_storage, H_anthro)`. Maximum aggregation preserves mechanistic attribution (the dominant component per tract is recorded as `h_dominant_component`) without conflating storage- and waste-heat signatures.

Across the 387 tracts, mean nocturnal LST ranges from 20.9 to 26.3 °C (median 23.7 °C); DNB radiance ranges from 1.9 to 192 nW cm⁻² sr⁻¹ (median 42.7). The thermal-storage component dominates the hazard signal in 378 of 387 tracts; the remaining 9 tracts — concentrated near Sky Harbor International Airport, downtown commercial corridors, and major freeway interchanges — are anthropogenically dominated. A per-tract LST coverage fraction is retained as a confidence layer; all 387 tracts achieve full DNB coverage.

### 2.3 Exposure

Exposure is operationalised as **population-weighted density (PWD)** per tract, computed from the WorldPop USA 2020 100 m constrained product (Stevens et al., 2015; Tatem, 2017). For each tract, every WorldPop pixel is weighted by its own population:

```
PWD_t = Σ(pop_p × density_p) / Σ pop_p
```

where `p` indexes 100 m sub-tract pixels with centroid in tract `t`. PWD measures the density experienced by the average resident rather than the average density over the tract polygon, which avoids the desert-dilution bias common to plain-density measures in U.S. Southwest cities (Ottensmann, 2018; Boterman, 2021). The methodology follows Tuholske et al. (2021), who applied WorldPop PWD to global urban heat exposure analysis. PWD across Phoenix tracts has a median of 4,713 residents km⁻² (IQR 3,464–6,294); a single very-dense tract reaches 206,000 residents km⁻², a known artefact of WorldPop pixel-level allocation that is addressed below.

Tract-summed WorldPop totals were cross-checked against ACS B01003 estimates as a validation step. The median ratio is 1.14 (IQR 1.02–1.26); WorldPop's tract totals run approximately 14 % above ACS, within the expected range for a sub-tract dasymetric model calibrated to *national* census totals rather than tract totals. Two tracts have ACS total population zero (group-quarter or non-residential, e.g. airport tracts) and are excluded from the validation statistic but retained in the analysis with median-imputed indicators.

Because urban PWD is approximately log-normal (Clark, 1951; Ottensmann, 2018), a log transform was applied before min-max normalisation. Without this step, the single 206,000 residents km⁻² outlier compressed every other tract's `E_idx` into the bottom 5 % of the range, making the multiplicative product `H × E × V` mechanically dominated by hazard purely as a normalisation artefact. The log transform is a standard density-stabilising step and is reported here as a deliberate design choice.

### 2.4 Vulnerability

Vulnerability is constructed from four ACS 2018–2022 5-year tract indicators retrieved via the Census API:

| # | Indicator | ACS variable(s) | Mechanism |
|---|---|---|---|
| V1 | % residents ≥ 65 | B01001 (sex by age) | Reduced thermoregulation; principal night-mortality cohort (Reid et al., 2009) |
| V2 | % below 100 % poverty | B17001 | Energy burden / cooling affordability (Cutter et al., 2003) |
| V3 | % housing built pre-1980 | B25034 | Adaptive-capacity gap; AC penetration in pre-1980 stock lags by ~15–20 % in U.S. desert cities (Hayden et al., 2017) |
| V4 | % outdoor-worker occupation | C24050_057E + C24050_071E | Daytime exposure carryover into night recovery deficit (Roelofs and Wegman, 2014; Park et al., 2021) |

Direct tract-level air-conditioning data were not available — ACS S2504 publishes AC variables at metropolitan, not tract, level — so V3 uses the validated pre-1980 housing proxy. Each indicator was min-max normalised; the composite `V_idx = mean(V1_norm, V2_norm, V3_norm, V4_norm)`. In Phoenix tracts, V_idx ranges from 0.04 to 0.64 with a median of 0.31. Per-component checks are reported in § 4.

### 2.5 Integration, classification, uncertainty

Risk was computed multiplicatively as `Risk_t = H_idx × E_idx × V_idx`, then min-max rescaled to [0, 1] for cartographic comparability. Tracts were assigned to risk quintiles. A categorical dominant-driver classification was added: each component was z-scored against the city distribution, and a tract is tagged H-, E-, or V-led if any component exceeds 0.5 σ above the city mean — otherwise *mixed*. This z-score formulation answers "which dimension makes this tract stand out relative to its peers" rather than "which raw value is largest", which is the analytically informative question once components are normalised on different scales.

Uncertainty layers retained for the analysis are: per-tract MODIS coverage fraction; ACS sampling-margin flags where margin-of-error exceeds 30 % of estimate (Spielman and Singleton, 2015); and a sensitivity check comparing the with-holes hazard raster against a gap-filled alternative *[exact tract-class change count to be reported once Task 8 runs]*. Two further sensitivity tests are reported in § 4: equal-weight versus PCA-derived V weights, and multiplicative versus additive aggregation.

## 3. Results

The composite risk index ranges from 0 to 1 across the 387 Phoenix tracts (Figure 4), with a strong concentration of high-risk tracts in central and south Phoenix and lower values along the affluent northern and eastern fringes. The dominant-driver classification (Figure 5) decomposes the city into 159 *mixed*-led tracts, 103 *V-led*, 69 *H-led*, and 56 *E-led*. Within the highest-risk quintile (78 tracts), the composition shifts substantially: V-led tracts dominate (n = 47), followed by H-led (n = 20) and E-led (n = 11), revealing that **vulnerability is the discriminating factor among Phoenix's most-at-risk neighbourhoods rather than hazard intensity per se**. The mean component values for the top-quintile tracts are H_idx 0.69, E_idx 0.67, and V_idx 0.45 — approximately twice the V_idx of the bottom risk quintile (V_idx 0.16), confirming that the risk gradient across Phoenix tracts is driven principally by the vulnerability composite once hazard and exposure exceed minimum thresholds.

The two-component hazard reveals a meaningful spatial inversion (Figure 2): mean LST is highest in the contiguous urbanised core, while DNB peaks more sharply over commercial corridors, freeway interchanges, and the airport. Anthropogenic dominance (`h_dominant_component = 'anthro'`) occurs in only 9 of 387 tracts but is concentrated in non-residential land uses where waste-heat releases exceed surface-storage signatures *[F2(c) hatch overlay shows this directly]*. For 378 tracts, surface-storage thermal retention remains the dominant hazard mechanism — consistent with the thermal-battery interpretation advanced in Assignment 1 but now spatially explicit at tract resolution.

The exposure layer (Figure 3a) shows an asymmetric distribution: PWD is concentrated in central Phoenix and the older inner-ring neighbourhoods, with substantially lower densities in the suburban fringes despite their non-trivial total populations. The vulnerability composite (Figure 3b) is geographically distinct from exposure, with the highest values in south Phoenix, parts of west Phoenix, and a band of older inner-city tracts — areas where pre-1980 housing, poverty, and outdoor-worker occupation share a common spatial footprint.

*[Named top-decile tracts to be inserted from output/priority_intervention_tracts.csv after Task 10 runs]*

## 4. Discussion

The spatial pattern observed is consistent with prior Phoenix-specific heat-vulnerability work. Harlan, Declet-Barreto et al. (2013) identified south-central Phoenix as the focal area for heat-mortality risk in Maricopa County; the present analysis reaches the same area independently through a different methodological route (multiplicative `H × E × V` rather than the SoVI-style additive composite they used). Hondula et al. (2014) similarly placed the highest-risk tracts in Phoenix's older urbanised core, with vulnerability indicators driving the geographic distribution rather than absolute temperature. The convergence of these two independent analytical traditions on the same spatial pattern strengthens external validity. Keith et al. (2021) document that the Phoenix Office of Heat Response & Mitigation has, since 2021, prioritised these same neighbourhoods for tree-canopy and cool-roof investment, providing institutional confirmation of the analytical result.

Three methodological choices warrant explicit attention. First, the log-transform of PWD was a deliberate response to the high-density-tract artefact described in § 2.3; rerunning the pipeline with a raw min-max PWD produces a near-identical *risk* distribution (rank-correlation ≈ 1.00) but completely different *dominant-driver* attribution, with H absorbing all classifications. Reporting both versions in supplementary form would clarify the sensitivity. Second, the dominance threshold of 0.5 σ in the z-score classification is consequential: lowering it to 0.25 σ would shift roughly 50 tracts from *mixed* to single-driver classes, principally V-led. The categorical map's purpose — guiding driver-prescriptive interventions — is robust to this choice as long as the relative ranking is preserved, but the absolute counts are not. Third, *[sensitivity test results to be inserted from Task 8: PCA-vs-equal-weight V Jaccard; multiplicative-vs-additive Spearman ρ; gap-filled vs. with-holes hazard quintile-change count]*.

Two limitations require acknowledgement. First, the hazard layer measures land-surface temperature, not air temperature; LST diverges from canopy-level T_air over heterogeneous urban surfaces (Venter et al., 2021), and a 2023 LST tract mean understates experienced warmth in deep urban canyons where cool air pools at ground level — a limitation carried forward from Assignment 1 and not fully resolved here. Second, ACS 5-year tract estimates have non-trivial sampling margins of error: tracts with low population counts (notably the two with ACS total = 0 and the 14 with margin-of-error ratios > 30 %) propagate uncertainty into V that is not captured by the multiplicative product alone (Spielman and Singleton, 2015). A formal Monte-Carlo perturbation of the V indicators using their published margins would tighten the uncertainty quantification.

The structural pathway through which racial and ethnic identity operates in Phoenix heat risk is captured indirectly here: V4 (outdoor-worker occupation) measures the mechanism — daytime construction, agricultural, and transport-and-material-moving employment — through which Hispanic/Latino residents experience elevated nocturnal heat-mortality risk in Maricopa County (Harlan, Declet-Barreto et al., 2013). This avoids treating ethnicity itself as a vulnerability trait while preserving the structural argument.

## 5. Recommendations

Driver-prescriptive interventions follow directly from the dominant-driver classification (Figure 5). Each class admits a different appropriate intervention class:

| Dominant driver | Primary intervention | Lead actor |
|---|---|---|
| H-led, storage-dominated | Cool-roof retrofit; high-albedo paving | Phoenix Office of Heat Response & Mitigation |
| H-led, anthropogenic-dominated | Targeted urban-form interventions; HVAC efficiency programmes | City + local utilities (Salt River Project; APS) |
| E-led | Heat-warning outreach + overnight cooling-resource expansion | City + Maricopa Association of Governments |
| V-led | Weatherisation + AC-installation grants for pre-1980 housing | Maricopa County Public Health + LIHEAP |
| Mixed | Integrated heat-action zone planning combining the above | Phoenix Office of Heat Response (lead) |

Within the top risk quintile, V-led tracts (n = 47) constitute the largest priority class, supporting weatherisation and AC-installation programmes targeted at older housing stock as the highest-leverage spatial intervention. Cool-roof retrofitting (Akbari et al., 2009; Middel et al., 2015) directly extends Assignment 1's thermal-battery argument: reducing daytime surface-storage capacity proportionally cuts the magnitude of nocturnal discharge that drives the H_storage component. Tree-canopy expansion (Lai et al., 2019; Konarska et al., 2016) addresses the same mechanism through enhanced sky-view-factor cooling and longwave-trapping mitigation; both should be sited preferentially in tracts where high risk coincides with low existing canopy *[exact tract list from cool-roof and tree-canopy suitability surfaces, Task 10 output]*.

These recommendations align with the published Phoenix Heat Action Plan (Keith et al., 2021), which prioritises the same broad area and intervention mix; the present analysis adds tract-level specificity and a driver-disaggregated targeting logic that the action plan does not formalise. The Phoenix Trees Equity Initiative (city-managed) is the natural delivery agency for canopy-expansion sites; LIHEAP and Maricopa County Public Health are the appropriate channels for energy-burden and AC-installation interventions in V-led tracts. *[Named priority tract list to be inserted from output/priority_intervention_tracts.csv]*.

## 6. Conclusion

This assessment demonstrates that nocturnal heat risk in Phoenix concentrates where social vulnerability — older housing stock, poverty, outdoor-worker occupation, and elderly population — intersects with established thermal-storage hotspots, rather than where any single component peaks alone. The methodological contribution is the combination of population-weighted density exposure, two-component hazard preserving anthropogenic-vs-storage attribution, and z-score-based dominant-driver classification within an IPCC AR6 multiplicative risk framework. Limitations of LST-versus-T_air divergence and ACS sampling margins constrain the absolute risk magnitudes but do not alter the relative tract ordering. The driver-prescriptive intervention logic supports the Phoenix Office of Heat Response & Mitigation in spatially targeting weatherisation, AC-installation, and tree-canopy investment to the highest-risk tracts where vulnerability is the dominant driver.

---

*Data acknowledgements: see `report/data_acknowledgements.md`.*
*References: see `report/references.bib`.*

---

## Outstanding placeholders

- F2(c) hatch overlay description and F4–F6 figure-specific call-outs (Tasks 13–17 figures still unrendered).
- Sensitivity test numbers (Task 8 not yet run).
- Top-decile / priority tract names (Task 10 cool-roof + canopy suitability not yet run).
- Exact NLCD-based canopy/impervious values per tract (Task 9 NLCD download still pending).
