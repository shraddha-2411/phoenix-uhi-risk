"""Fetch ACS 2018–2022 5-year estimates for Maricopa County, AZ census tracts.

Requires environment variable CENSUS_API_KEY.

Pulls only the variables we actually need for V1–V4 + E validation:
  E numerator validation: B01003_001E (total population)
  V1 (% >=65): B01001_020E..025E (males) + B01001_044E..049E (females), and denominator B01001_001E
  V2 (% poverty): B17001_002E (below poverty) + denominator B17001_001E
  V3 fallback (% pre-1980): B25034 year-built buckets, sum of pre-1980 buckets / total
  V4 (% outdoor occupation): C24050 industry-by-occupation table.
       Outdoor occupations are the two major occupation-group totals:
         C24050_057E -- Natural resources, construction, and maintenance occupations
         C24050_071E -- Production, transportation, and material moving occupations
       Denominator: C24050_001E.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "acs_2018_2022_tract.csv"
OUT.parent.mkdir(parents=True, exist_ok=True)

API_KEY = os.environ.get("CENSUS_API_KEY")
if not API_KEY:
    sys.exit("ERROR: set CENSUS_API_KEY environment variable")

YEAR = 2022  # ACS 5-year 2018–2022 release
BASE = f"https://api.census.gov/data/{YEAR}/acs/acs5"
STATE_FIPS = "04"  # Arizona
COUNTY_FIPS = "013"  # Maricopa

# --- Variable groups ---
B01003 = ["B01003_001E"]  # total pop

B01001_TOTAL = ["B01001_001E"]
B01001_MALE_65PLUS = [
    "B01001_020E", "B01001_021E", "B01001_022E",
    "B01001_023E", "B01001_024E", "B01001_025E",
]
B01001_FEMALE_65PLUS = [
    "B01001_044E", "B01001_045E", "B01001_046E",
    "B01001_047E", "B01001_048E", "B01001_049E",
]

B17001 = ["B17001_001E", "B17001_002E"]  # universe + below poverty

# B25034 year-structure-built. Pre-1980 = 1979-or-earlier buckets.
# In ACS 2018-2022 vintage, B25034 has 11 estimates:
#   _001 total, _002 built 2014+, _003 2010-2013, _004 2000-2009,
#   _005 1990-1999, _006 1980-1989, _007 1970-1979, _008 1960-1969,
#   _009 1950-1959, _010 1940-1949, _011 1939 or earlier.
B25034_TOTAL = ["B25034_001E"]
B25034_PRE1980 = [
    "B25034_007E",  # 1970-79
    "B25034_008E",  # 1960-69
    "B25034_009E",  # 1950-59
    "B25034_010E",  # 1940-49
    "B25034_011E",  # 1939 or earlier
]

# C24050 industry by occupation by sex. Use the universe (_001E) as denominator
# and outdoor-leaning industries: Agriculture/forestry/fishing (_002E),
# Construction (_004E), Transportation/warehousing/utilities (_018E if available).
# We pull the major industry estimates and let the join script combine.
C24050_TOTAL = ["C24050_001E"]
C24050_OUTDOOR = [
    "C24050_057E",  # Natural resources, construction, and maintenance occupations
    "C24050_071E",  # Production, transportation, and material moving occupations
]

ALL_VARS = (
    B01003 + B01001_TOTAL + B01001_MALE_65PLUS + B01001_FEMALE_65PLUS
    + B17001 + B25034_TOTAL + B25034_PRE1980
    + C24050_TOTAL + C24050_OUTDOOR
)

# --- Fetch in chunks (Census API limit ~50 vars per call) ---
CHUNK = 45


def fetch_chunk(vars_chunk: list[str]) -> pd.DataFrame:
    params = {
        "get": ",".join(["NAME"] + vars_chunk),
        "for": "tract:*",
        "in": f"state:{STATE_FIPS} county:{COUNTY_FIPS}",
        "key": API_KEY,
    }
    url = f"{BASE}?{urlencode(params)}"
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    rows = r.json()
    df = pd.DataFrame(rows[1:], columns=rows[0])
    return df


frames: list[pd.DataFrame] = []
for i in range(0, len(ALL_VARS), CHUNK):
    chunk = ALL_VARS[i : i + CHUNK]
    print(f"Fetching {len(chunk)} variables ({i + 1}–{i + len(chunk)} of {len(ALL_VARS)})...")
    frames.append(fetch_chunk(chunk))

# --- Merge chunks on tract identifier ---
key_cols = ["state", "county", "tract"]
merged = frames[0]
for f in frames[1:]:
    merged = merged.merge(f, on=key_cols + ["NAME"], how="outer", suffixes=(None, "_dup"))
    # drop dup NAME columns if any sneaked in
    merged = merged.loc[:, ~merged.columns.str.endswith("_dup")]

# --- Coerce numerics + build GEOID ---
merged["GEOID"] = merged["state"] + merged["county"] + merged["tract"]
for col in ALL_VARS:
    if col in merged.columns:
        merged[col] = pd.to_numeric(merged[col], errors="coerce")

# --- Derive convenience columns matching the join-script expectations ---
merged["total_pop"] = merged["B01003_001E"]
merged["pop_total_for_age"] = merged["B01001_001E"]
merged["pop_65_plus"] = merged[B01001_MALE_65PLUS + B01001_FEMALE_65PLUS].sum(axis=1)

merged["pop_below_poverty"] = merged["B17001_002E"]
merged["pop_poverty_universe"] = merged["B17001_001E"]

merged["housing_total"] = merged["B25034_001E"]
merged["housing_pre_1980"] = merged[B25034_PRE1980].sum(axis=1)

merged["workforce_total"] = merged["C24050_001E"]
merged["workforce_outdoor"] = merged[C24050_OUTDOOR].sum(axis=1)

# --- Output ---
keep_cols = [
    "GEOID", "NAME", "state", "county", "tract",
    "total_pop", "pop_total_for_age", "pop_65_plus",
    "pop_below_poverty", "pop_poverty_universe",
    "housing_total", "housing_pre_1980",
    "workforce_total", "workforce_outdoor",
] + ALL_VARS

merged[keep_cols].to_csv(OUT, index=False)
print(f"\nWrote {OUT}")
print(f"Tracts (Maricopa): {len(merged)}")
print(f"Columns: {len(merged.columns)}")
print("\nSample of computed indicators:")
sample = merged[["GEOID", "total_pop", "pop_65_plus", "pop_below_poverty",
                 "housing_total", "housing_pre_1980", "workforce_total", "workforce_outdoor"]].head(5)
print(sample.to_string(index=False))
