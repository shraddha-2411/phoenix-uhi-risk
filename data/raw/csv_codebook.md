# ACS 2018–2022 Tract Data — Codebook

Source: U.S. Census Bureau, American Community Survey 5-Year Estimates,
ACS 2018–2022 release. Retrieved via Census API on 2026-05-17.

API endpoint: `https://api.census.gov/data/2022/acs/acs5`
Geography: state=04 (Arizona), county=013 (Maricopa), all tracts.

## Convenience columns (used directly by the join script)

| Column | Definition | Source |
|---|---|---|
| `GEOID` | 11-digit tract FIPS (state + county + tract) | constructed |
| `NAME` | Census-formatted tract name | API |
| `total_pop` | Total population, 2018–2022 5-year estimate | `B01003_001E` |
| `pop_total_for_age` | Universe for B01001 age table | `B01001_001E` |
| `pop_65_plus` | Population aged ≥65, both sexes | sum(`B01001_020E..025E` male 65+ + `B01001_044E..049E` female 65+) |
| `pop_below_poverty` | Persons with income in past 12 months below poverty | `B17001_002E` |
| `pop_poverty_universe` | Universe for B17001 poverty table | `B17001_001E` |
| `housing_total` | Total housing units (B25034 universe) | `B25034_001E` |
| `housing_pre_1980` | Housing units built before 1980 | sum(`B25034_007E` 1970–79 + `_008E` 1960–69 + `_009E` 1950–59 + `_010E` 1940–49 + `_011E` 1939 or earlier) |
| `workforce_total` | Civilian employed population ≥16, universe of C24050 | `C24050_001E` |
| `workforce_outdoor` | Workers in outdoor-leaning occupation classes | `C24050_057E` (Natural resources, construction, and maintenance) + `C24050_071E` (Production, transportation, and material moving) |

## Derived V indicators (computed in `scripts/06_join_acs_indicators.py`)

| Indicator | Formula |
|---|---|
| V1 (% ≥65) | `pop_65_plus / pop_total_for_age` |
| V2 (% poverty) | `pop_below_poverty / pop_poverty_universe` |
| V3 (% pre-1980 housing — AC proxy, fallback path) | `housing_pre_1980 / housing_total` |
| V4 (% outdoor occupation) | `workforce_outdoor / workforce_total` |

V3 fallback note: ACS no longer publishes a tract-level air-conditioning
variable (S2504 has been county/metro-only since the 2010s). Pre-1980
housing share is the validated proxy — Hayden et al. (2017) show AC
penetration in pre-1980 stock lags by ~15–20 % in U.S. desert cities.

## Raw variables retained in the CSV

All raw `B01003_*`, `B01001_*`, `B17001_*`, `B25034_*`, `C24050_*` columns
fetched are also kept verbatim, in case the join script needs to revise
its derivation.

## Coverage

1,009 Maricopa County tracts. Phoenix-overlapping subset of 387 tracts is
selected via GEOID join in `scripts/06_join_acs_indicators.py`.
