"""Join ACS V1–V4 + LST + DNB + PWD onto Phoenix tracts.

Produces output/tracts_risk_inputs.csv with raw indicator values per tract.
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TRACTS_PATH = ROOT / "output" / "tracts_phoenix_overlap" / "tracts_overlapping_phoenix.geojson"
ACS_PATH = ROOT / "data" / "raw" / "acs_2018_2022_tract.csv"
PWD_PATH = ROOT / "data" / "derived" / "tracts_pwd.csv"
LST_PATH = ROOT / "output" / "tracts_lst_withholes" / "tracts_lst.csv"
DNB_PATH = ROOT / "data" / "derived" / "tracts_dnb_zonal.csv"
OUT = ROOT / "output" / "tracts_risk_inputs.csv"


def normalise_geoid(s: pd.Series) -> pd.Series:
    """Census API returns GEOIDs without a leading 0; TIGER GEOIDs are 11 chars. Pad."""
    return s.astype(str).str.zfill(11)


tracts = gpd.read_file(TRACTS_PATH).drop(columns="geometry")
tracts["GEOID"] = normalise_geoid(tracts["GEOID"])
print(f"Tracts: {len(tracts)}")

acs = pd.read_csv(ACS_PATH)
acs["GEOID"] = normalise_geoid(acs["GEOID"])

pwd = pd.read_csv(PWD_PATH)[["GEOID", "worldpop_total", "pwd_residents_per_km2"]]
pwd["GEOID"] = normalise_geoid(pwd["GEOID"])

lst = pd.read_csv(LST_PATH)[["GEOID", "lst_mean", "lst_pixel_count"]]
lst["GEOID"] = normalise_geoid(lst["GEOID"])

dnb = pd.read_csv(DNB_PATH)[["GEOID", "dnb_mean", "dnb_pixel_count"]]
dnb["GEOID"] = normalise_geoid(dnb["GEOID"])

df = (
    tracts.merge(acs, on="GEOID", how="left")
    .merge(pwd, on="GEOID", how="left")
    .merge(lst, on="GEOID", how="left")
    .merge(dnb, on="GEOID", how="left")
)

# --- ACS-WorldPop validation ---
# Avoid division by zero: tracts with ACS total_pop = 0 (group quarters /
# non-residential, e.g. airport tracts) get NaN ratio, not inf.
import numpy as np
df["acs_worldpop_ratio"] = np.where(
    df["total_pop"] > 0,
    df["worldpop_total"] / df["total_pop"],
    np.nan,
)
n_finite = int(np.isfinite(df["acs_worldpop_ratio"]).sum())
print(f"ACS vs WorldPop tract-pop ratio (target ≈ 1.0; {n_finite}/{len(df)} tracts with non-zero ACS):")
print(df["acs_worldpop_ratio"].describe())

# --- Vulnerability raw indicators ---
df["v1_pct_65plus"] = df["pop_65_plus"] / df["pop_total_for_age"]
df["v2_pct_poverty"] = df["pop_below_poverty"] / df["pop_poverty_universe"]
df["v3_pct_pre1980"] = df["housing_pre_1980"] / df["housing_total"]
df["v4_pct_outdoor"] = df["workforce_outdoor"] / df["workforce_total"]

for col in ["v1_pct_65plus", "v2_pct_poverty", "v3_pct_pre1980", "v4_pct_outdoor"]:
    n_null = int(df[col].isna().sum())
    if n_null > 0:
        med = float(df[col].median())
        df[col] = df[col].fillna(med)
        print(f"  filled {n_null} nulls in {col} with median {med:.4f}")

assert len(df) == 387, f"Expected 387 tracts after joins; got {len(df)}"
for col in ["lst_mean", "dnb_mean", "pwd_residents_per_km2"]:
    null_count = int(df[col].isna().sum())
    assert null_count == 0, f"Column {col} has {null_count} nulls"

df.to_csv(OUT, index=False)
print(f"\nWrote {OUT}")
print(
    df[
        [
            "GEOID",
            "lst_mean",
            "dnb_mean",
            "pwd_residents_per_km2",
            "v1_pct_65plus",
            "v2_pct_poverty",
            "v3_pct_pre1980",
            "v4_pct_outdoor",
            "acs_worldpop_ratio",
        ]
    ].head()
)
