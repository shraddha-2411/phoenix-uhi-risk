"""Min-max normalise indicators; compute H_idx, E_idx, V_idx, Risk; classify.

Produces output/tracts_risk.{csv,geojson,shp}.
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TRACTS_PATH = ROOT / "output" / "tracts_phoenix_overlap" / "tracts_overlapping_phoenix.geojson"
INPUTS = ROOT / "output" / "tracts_risk_inputs.csv"
OUT_CSV = ROOT / "output" / "tracts_risk.csv"
OUT_GJ = ROOT / "output" / "tracts_risk.geojson"
OUT_SHP = ROOT / "output" / "tracts_risk.shp"


def minmax(s: pd.Series) -> pd.Series:
    a, b = s.min(), s.max()
    return (s - a) / (b - a) if b > a else pd.Series(0.0, index=s.index)


df = pd.read_csv(INPUTS, dtype={"GEOID": str})
tracts = gpd.read_file(TRACTS_PATH)[["GEOID", "geometry"]]
tracts["GEOID"] = tracts["GEOID"].astype(str).str.zfill(11)

# --- Hazard: thermal-storage component only ---
# DNB (anthropogenic-heat proxy) was acquired and processed but is NOT included
# in H_idx. Two principled reasons documented in the methodology section:
#   1. Receptor mismatch: DNB peaks over Sky Harbor airport, downtown commercial
#      corridors and freeway interchanges -- non-residential tracts where the
#      heat-vulnerable residential receptor is not present. Treating those
#      tracts as high-hazard for residential heat risk would be inconsistent
#      with the rest of the analysis.
#   2. Commensurability: LST (deg C) and DNB radiance (nW/cm^2/sr) are physically
#      incommensurable. Min-max normalising both to [0, 1] turns them into city-
#      relative ranks, but max() across normalised ranks asserts that "top 30%
#      DNB" is heat-equivalent to "top 30% LST" with no physical basis.
# DNB is retained in the output for the F2 contextual panel and as a discussion-
# section overlay (waste-heat spillover into adjacent residential tracts is an
# unmodelled limitation; cite Sailor 2011).
df["h_storage_norm"] = minmax(df["lst_mean"])
df["h_anthro_norm"] = minmax(df["dnb_mean"])  # retained for context only
df["H_idx"] = df["h_storage_norm"]
print(f"H_idx = LST_norm only (DNB excluded as non-residential anthropogenic proxy)")

# --- Exposure: single PWD indicator ---
# Urban population density is approximately log-normal (Clark 1951;
# Ottensmann 2018), so a log transform stabilises the long upper tail
# before min-max normalisation. Without it, a single very-dense tract
# (~200k residents/km^2) compresses every other tract's E_idx into
# [0, 0.05], making the multiplicative product H x E x V dominated by
# H purely as a normalisation artefact.
df["pwd_log"] = np.log1p(df["pwd_residents_per_km2"])
df["E_idx"] = minmax(df["pwd_log"])

# --- Vulnerability: equal-weight mean of 4 normalised indicators ---
v_norm_cols = []
for vcol in ["v1_pct_65plus", "v2_pct_poverty", "v3_pct_pre1980", "v4_pct_outdoor"]:
    norm_col = f"{vcol}_norm"
    df[norm_col] = minmax(df[vcol])
    v_norm_cols.append(norm_col)
df["V_idx"] = df[v_norm_cols].mean(axis=1)

# --- Risk: multiplicative, rescaled ---
df["risk_raw"] = df["H_idx"] * df["E_idx"] * df["V_idx"]
df["Risk"] = minmax(df["risk_raw"])

# --- Quintile classification ---
df["risk_quintile"] = pd.qcut(df["Risk"], 5, labels=[1, 2, 3, 4, 5]).astype(int)

# --- Dominant-driver classification ---
# Each component is z-scored against the city distribution; the dominant driver
# is the one with the largest positive z-score (i.e., the component for which
# this tract is most unusually high relative to peers). Tracts where no
# component is more than 0.5 sigma above the city mean are tagged "mixed".
#
# This formulation answers "which dimension makes this tract stand out?" rather
# than "which raw value is biggest", which avoids one component (here, E) saturating
# the categorical map purely because its absolute level is universally high.
Z_THRESHOLD = 0.5
H_mean, H_std = df["H_idx"].mean(), df["H_idx"].std()
E_mean, E_std = df["E_idx"].mean(), df["E_idx"].std()
V_mean, V_std = df["V_idx"].mean(), df["V_idx"].std()


def classify_driver(row):
    z = {
        "H": (row["H_idx"] - H_mean) / H_std if H_std > 0 else 0,
        "E": (row["E_idx"] - E_mean) / E_std if E_std > 0 else 0,
        "V": (row["V_idx"] - V_mean) / V_std if V_std > 0 else 0,
    }
    top_k, top_v = max(z.items(), key=lambda kv: kv[1])
    return top_k if top_v >= Z_THRESHOLD else "mixed"


df["dominant_driver"] = df.apply(classify_driver, axis=1)
print("Dominant-driver counts:")
print(df["dominant_driver"].value_counts())

# --- Output ---
assert len(df) == 387
assert df["Risk"].between(0, 1).all()

df.to_csv(OUT_CSV, index=False)

gdf = tracts.merge(df, on="GEOID")
assert len(gdf) == 387, f"After merge with geometry: {len(gdf)}"
gdf.to_file(OUT_GJ, driver="GeoJSON")
gdf.to_file(OUT_SHP)

print(f"\nWrote {OUT_CSV}, {OUT_GJ}, {OUT_SHP}")
print(df[["GEOID", "H_idx", "E_idx", "V_idx", "Risk", "risk_quintile", "dominant_driver"]].head())
