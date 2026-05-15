"""Export per-figure GeoPackage layers for hand-styling in ArcGIS Pro.

One file per map, only the columns that figure needs (inputs + classification +
human-readable label), nothing redundant. Quintile bin columns are pre-computed
as integers 1..5 so each map can be symbolised via "Unique Values" in one click.

Layers exported (under output/arcgis_pro_layers/):
  F2a_lst.gpkg                 -- F2(a) MODIS night LST  -- H_idx input
  F2b_dnb.gpkg                 -- F2(b) VIIRS DNB context -- NOT in H_idx
  F3a_pwd.gpkg                 -- F3(a) Exposure / population-weighted density
  F3b_vulnerability.gpkg       -- F3(b) Vulnerability composite + V1..V4 inputs
  F4_risk.gpkg                 -- F4   Composite risk = H x E x V
  F5_dominant_driver.gpkg      -- F5   Dominant driver categorical
  F6a_cool_roof.gpkg           -- F6(a) Cool-roof suitability
  F6b_tree_canopy.gpkg         -- F6(b) Tree-canopy suitability
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "output" / "tracts_risk.geojson"
PRIORITY_CSV = ROOT / "output" / "priority_intervention_tracts.csv"
OUT_DIR = ROOT / "output" / "arcgis_pro_layers"
OUT_DIR.mkdir(parents=True, exist_ok=True)

KEEP_BASE = ["GEOID", "NAMELSAD", "geometry"]


def quintile_int(s: pd.Series) -> pd.Series:
    """Return 1..5 quintile integer (1 = lowest, 5 = highest)."""
    return pd.qcut(s, 5, labels=[1, 2, 3, 4, 5]).astype(int)


def quintile_label(s: pd.Series, fmt: str = "{:.2f}", unit: str = "") -> pd.Series:
    """Return human-readable bin label like '23.40 – 24.51 °C' for each row."""
    bins = pd.qcut(s, 5, retbins=True)[1]
    labels = []
    cats = pd.qcut(s, 5, labels=False).astype(int)
    for c in cats:
        lo, hi = bins[c], bins[c + 1]
        labels.append(f"{fmt.format(lo)} – {fmt.format(hi)}{unit}")
    return pd.Series(labels, index=s.index)


def write_layer(gdf: gpd.GeoDataFrame, columns: list[str], stem: str) -> None:
    """Write a GeoPackage AND a Shapefile copy. Only `columns` (+ geometry) are kept."""
    cols = [c for c in columns if c in gdf.columns and c != "geometry"]
    sub = gpd.GeoDataFrame(gdf[cols].copy(), geometry=gdf.geometry, crs=gdf.crs)
    gpkg = OUT_DIR / f"{stem}.gpkg"
    shp = OUT_DIR / f"{stem}.shp"
    sub.to_file(gpkg, layer=stem, driver="GPKG")
    sub.to_file(shp)  # Shapefile too, for users who prefer it
    print(f"Wrote {gpkg.name} + {shp.name}  ({len(cols)} attribute cols)")


# ---------- Load source ----------
g = gpd.read_file(SRC)
g["GEOID"] = g["GEOID"].astype(str).str.zfill(11)
print(f"Loaded {len(g)} tracts; CRS: {g.crs}")

# Reproject to UTM 12N (the projection used in matplotlib figures) so ArcGIS Pro
# imports them with sensible map units (metres) and the scale bar reads in km.
g = g.to_crs("EPSG:32612")

# Merge priority_reason from the standalone priority CSV (only the 46 priority
# tracts have this; the rest get NaN, which is fine for symbology -- those tracts
# get a "no priority" symbol).
priority = pd.read_csv(PRIORITY_CSV, dtype={"GEOID": str})
priority["GEOID"] = priority["GEOID"].str.zfill(11)
g = g.merge(priority[["GEOID", "priority_reason"]], on="GEOID", how="left")
print(f"Merged priority_reason; {g['priority_reason'].notna().sum()} priority tracts flagged.")

# Some columns may have been laundered when the shapefile mirror was written;
# but the GeoJSON source has full names, so we use those.

# ---------- F1: Study area — Phoenix municipal boundary ----------
# F1 in the matplotlib figure shows the City of Phoenix polygon (heavy
# black outline) for the locator map. The boundary is sourced from the
# TIGER/Line 2024 Arizona "places" shapefile, filtered to NAME == "Phoenix".
PLACES = ROOT / "data" / "raw" / "phoenix_boundary" / "tl_2024_04_place.shp"
places = gpd.read_file(PLACES)
phoenix = places[places["NAME"] == "Phoenix"].copy().to_crs("EPSG:32612")
write_layer(
    phoenix,
    ["NAME", "NAMELSAD", "GEOID", "ALAND", "AWATER"],
    "F1_phoenix_boundary",
)

# ---------- F2a: MODIS night LST (H_idx input) ----------
g2a = g.copy()
g2a["lst_q"] = quintile_int(g2a["lst_mean"])
g2a["lst_label"] = quintile_label(g2a["lst_mean"], fmt="{:.2f}", unit=" °C")
write_layer(
    g2a,
    KEEP_BASE + ["lst_mean", "lst_q", "lst_label"],
    "F2a_lst",
)

# ---------- F2b: VIIRS DNB context (NOT in H_idx) ----------
g2b = g.copy()
g2b["dnb_q"] = quintile_int(g2b["dnb_mean"])
g2b["dnb_label"] = quintile_label(
    g2b["dnb_mean"], fmt="{:.1f}", unit=" nW/cm²/sr"
)
write_layer(
    g2b,
    KEEP_BASE + ["dnb_mean", "dnb_q", "dnb_label"],
    "F2b_dnb",
)

# ---------- F3a: Exposure / population-weighted density ----------
g3a = g.copy()
g3a["pwd_q"] = quintile_int(g3a["pwd_residents_per_km2"])
g3a["pwd_label"] = quintile_label(
    g3a["pwd_residents_per_km2"], fmt="{:,.0f}", unit=" /km²"
)
write_layer(
    g3a,
    KEEP_BASE + [
        "worldpop_total",
        "pwd_residents_per_km2",
        "pwd_q",
        "pwd_label",
    ],
    "F3a_pwd",
)

# ---------- F3b: Vulnerability composite + the 4 inputs ----------
g3b = g.copy()
g3b["vidx_q"] = quintile_int(g3b["V_idx"])
g3b["vidx_label"] = quintile_label(g3b["V_idx"], fmt="{:.2f}", unit="")
write_layer(
    g3b,
    KEEP_BASE + [
        "v1_pct_65plus",
        "v2_pct_poverty",
        "v3_pct_pre1980",
        "v4_pct_outdoor",
        "V_idx",
        "vidx_q",
        "vidx_label",
    ],
    "F3b_vulnerability",
)

# ---------- F4: Composite risk ----------
g4 = g.copy()
# risk_quintile is already pre-computed in the source; keep it under the canonical name.
g4["risk_label"] = quintile_label(g4["Risk"], fmt="{:.2f}", unit="")
write_layer(
    g4,
    KEEP_BASE + ["H_idx", "E_idx", "V_idx", "Risk", "risk_quintile", "risk_label"],
    "F4_risk",
)

# ---------- F5: Dominant-driver categorical ----------
g5 = g.copy()
write_layer(
    g5,
    KEEP_BASE + ["H_idx", "E_idx", "V_idx", "dominant_driver"],
    "F5_dominant_driver",
)

# ---------- F6a: Cool-roof suitability ----------
g6a = g.copy()
g6a["cool_roof_q"] = quintile_int(g6a["cool_roof_score"])
g6a["cool_roof_label"] = quintile_label(g6a["cool_roof_score"], fmt="{:.2f}", unit="")
write_layer(
    g6a,
    KEEP_BASE + [
        "lst_mean",
        "imp_pct",
        "Risk",
        "cool_roof_score",
        "cool_roof_q",
        "cool_roof_label",
        "priority_reason",
    ],
    "F6a_cool_roof",
)

# ---------- F6b: Tree-canopy suitability ----------
g6b = g.copy()
g6b["canopy_q"] = quintile_int(g6b["tree_canopy_score"])
g6b["canopy_label"] = quintile_label(g6b["tree_canopy_score"], fmt="{:.2f}", unit="")
write_layer(
    g6b,
    KEEP_BASE + [
        "tcc_pct",
        "canopy_deficit",
        "Risk",
        "tree_canopy_score",
        "canopy_q",
        "canopy_label",
        "priority_reason",
    ],
    "F6b_tree_canopy",
)

print(f"\nAll layers written to {OUT_DIR}")
print("CRS: EPSG:32612 (UTM zone 12N, metres) -- ArcGIS Pro will pick up correctly.")
