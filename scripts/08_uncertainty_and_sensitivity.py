"""Uncertainty layers and sensitivity tests for the risk index.

Outputs:
  output/tracts_uncertainty.csv  -- per-tract uncertainty / coverage flags
  Stdout                         -- sensitivity-test results to fold into discussion

Sensitivity tests reported:
  S1 -- PCA-derived weights for V vs equal-weight V (top-quintile Jaccard)
  S2 -- multiplicative vs additive aggregation (Spearman rho)
  S3 -- gap-filled vs with-holes hazard product (% tracts changing risk class)  [optional]
  S4 -- PWD vs plain ACS B01003 / ALAND exposure (Jaccard, Spearman rho)         [optional]
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

ROOT = Path(__file__).resolve().parent.parent
RISK = ROOT / "output" / "tracts_risk.csv"
INPUTS = ROOT / "output" / "tracts_risk_inputs.csv"
LST_FILLED = ROOT / "output" / "tracts_lst_allfilled" / "tracts_lst.csv"
TRACTS_GJ = ROOT / "output" / "tracts_phoenix_overlap" / "tracts_overlapping_phoenix.geojson"
OUT = ROOT / "output" / "tracts_uncertainty.csv"


def minmax(s: pd.Series) -> pd.Series:
    a, b = s.min(), s.max()
    return (s - a) / (b - a) if b > a else pd.Series(0.0, index=s.index)


def normalise_geoid(s: pd.Series) -> pd.Series:
    return s.astype(str).str.zfill(11)


# --- Load core tables ---
df = pd.read_csv(RISK, dtype={"GEOID": str})
df["GEOID"] = normalise_geoid(df["GEOID"])

inputs = pd.read_csv(INPUTS, dtype={"GEOID": str})
inputs["GEOID"] = normalise_geoid(inputs["GEOID"])

# --- U1. LST coverage fraction (per-tract: observed-pixel count / max-possible-pixel count) ---
# The "max possible" baseline per tract is the pixel count under the gap-filled
# raster (which has 100% coverage). Coverage = observed / max-possible.
lst_observed = inputs[["GEOID", "lst_pixel_count"]].rename(
    columns={"lst_pixel_count": "lst_pix_observed"}
)
lst_max = pd.read_csv(LST_FILLED, dtype={"GEOID": str})[["GEOID", "lst_pixel_count"]].rename(
    columns={"lst_pixel_count": "lst_pix_max"}
)
lst_max["GEOID"] = normalise_geoid(lst_max["GEOID"])
lst_observed["GEOID"] = normalise_geoid(lst_observed["GEOID"])
df = df.merge(lst_observed, on="GEOID", how="left").merge(lst_max, on="GEOID", how="left")
df["lst_coverage_pct"] = df["lst_pix_observed"] / df["lst_pix_max"]
df["low_confidence_lst"] = df["lst_coverage_pct"] < 0.30
n_low = int(df["low_confidence_lst"].sum())
print(
    f"[U1] LST coverage <30%: {n_low}/{len(df)} tracts flagged low-confidence "
    f"(median coverage = {df['lst_coverage_pct'].median():.2f}, "
    f"min = {df['lst_coverage_pct'].min():.2f})"
)

# --- U3. Sensitivity to gap-filled hazard ---
lst_filled = pd.read_csv(LST_FILLED, dtype={"GEOID": str})[["GEOID", "lst_mean"]].rename(
    columns={"lst_mean": "lst_mean_filled"}
)
lst_filled["GEOID"] = normalise_geoid(lst_filled["GEOID"])
df = df.merge(lst_filled, on="GEOID", how="left")

# H_idx is LST-only (DNB excluded as a non-residential anthropogenic proxy --
# see script 07 for the principled-exclusion rationale). The U3 sensitivity
# therefore compares the LST-only H_idx against an LST-only H_idx_filled.
df["H_idx_filled"] = minmax(df["lst_mean_filled"])
df["risk_filled"] = minmax(df["H_idx_filled"] * df["E_idx"] * df["V_idx"])
df["risk_quintile_filled"] = pd.qcut(df["risk_filled"], 5, labels=[1, 2, 3, 4, 5]).astype(int)
df["quintile_changed_filled"] = df["risk_quintile"] != df["risk_quintile_filled"]
n_changed_u3 = int(df["quintile_changed_filled"].sum())
print(f"[U3] Gap-filled hazard sensitivity: {n_changed_u3}/{len(df)} tracts change risk quintile.")

# --- S1. Equal weights vs PCA-derived weights for V ---
v_indicators = ["v1_pct_65plus", "v2_pct_poverty", "v3_pct_pre1980", "v4_pct_outdoor"]
v_norm = pd.DataFrame({c: minmax(inputs[c]) for c in v_indicators})
pca = PCA(n_components=1)
v_pc1 = pca.fit_transform(v_norm.values).flatten()
explained = float(pca.explained_variance_ratio_[0])
v_pc1_norm = (v_pc1 - v_pc1.min()) / (v_pc1.max() - v_pc1.min())
df["risk_pca_weights"] = minmax(df["H_idx"] * df["E_idx"] * pd.Series(v_pc1_norm, index=df.index))
df["risk_quintile_pca"] = pd.qcut(df["risk_pca_weights"], 5, labels=[1, 2, 3, 4, 5]).astype(int)
top_q_equal = set(df.loc[df["risk_quintile"] == 5, "GEOID"])
top_q_pca = set(df.loc[df["risk_quintile_pca"] == 5, "GEOID"])
jaccard_s1 = len(top_q_equal & top_q_pca) / len(top_q_equal | top_q_pca)
print(
    f"[S1] PCA-weighted V vs equal-weight V: top-quintile Jaccard = {jaccard_s1:.3f} "
    f"(PC1 explains {explained:.1%} of V indicator variance)"
)

# --- S2. Multiplicative vs additive aggregation ---
df["risk_additive"] = minmax(df["H_idx"] + df["E_idx"] + df["V_idx"])
rho_s2 = df["Risk"].corr(df["risk_additive"], method="spearman")
print(f"[S2] Multiplicative vs additive aggregation: Spearman rho = {rho_s2:.3f}")

# --- S4. PWD vs plain ACS B01003 / ALAND ---
tracts_meta = gpd.read_file(TRACTS_GJ).drop(columns="geometry")
tracts_meta["GEOID"] = normalise_geoid(tracts_meta["GEOID"])
if "ALAND" in tracts_meta.columns:
    tg = tracts_meta[["GEOID", "ALAND"]].copy()
    tg["land_km2"] = tg["ALAND"] / 1e6
    inputs_check = inputs.merge(tg[["GEOID", "land_km2"]], on="GEOID", how="left")
    plain_density = inputs_check["total_pop"] / inputs_check["land_km2"]
    plain_density = plain_density.replace([np.inf, -np.inf], np.nan).fillna(plain_density.median())
    e_plain = minmax(np.log1p(plain_density))  # match the log-transform applied to PWD
    risk_plain_e = minmax(df["H_idx"] * pd.Series(e_plain.values, index=df.index) * df["V_idx"])
    risk_quintile_plain = pd.qcut(risk_plain_e, 5, labels=[1, 2, 3, 4, 5]).astype(int)
    top_plain = set(df.loc[risk_quintile_plain.values == 5, "GEOID"])
    jacc_s4 = len(top_q_equal & top_plain) / len(top_q_equal | top_plain)
    rho_s4 = df["Risk"].corr(risk_plain_e, method="spearman")
    print(
        f"[S4] PWD vs ACS/ALAND: top-quintile Jaccard = {jacc_s4:.3f}, "
        f"Spearman rho = {rho_s4:.3f}"
    )
else:
    print("[S4] ALAND not in tracts attributes; skipping PWD-vs-plain sensitivity")

# --- Save uncertainty table ---
keep_cols = [
    "GEOID",
    "lst_coverage_pct",
    "low_confidence_lst",
    "risk_quintile",
    "risk_quintile_filled",
    "quintile_changed_filled",
    "risk_quintile_pca",
]
df[keep_cols].to_csv(OUT, index=False)
print(f"\nWrote {OUT}")
