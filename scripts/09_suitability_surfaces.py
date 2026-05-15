"""Cool-roof + tree-canopy expansion suitability surfaces and priority tract list.

Per-tract scores defined as weighted overlays:
  cool_roof_score   = 0.4 * H_storage_norm + 0.3 * minmax(impervious_pct) + 0.3 * Risk
  tree_canopy_score = 0.5 * Risk + 0.5 * canopy_deficit  (canopy_deficit = 1 - minmax(tcc_pct))

Output: output/priority_intervention_tracts.csv -- top quintile of Risk
        intersected with top decile of either suitability surface.

Also: tracts_risk.{csv,geojson,shp} updated in place with new columns.
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask as rio_mask
from shapely.geometry import mapping

ROOT = Path(__file__).resolve().parent.parent
RISK_GJ = ROOT / "output" / "tracts_risk.geojson"
RISK_CSV = ROOT / "output" / "tracts_risk.csv"
RISK_SHP = ROOT / "output" / "tracts_risk.shp"
TCC = ROOT / "data" / "raw" / "nlcd_tree_canopy_2021_phoenix.tif"
IMP = ROOT / "data" / "raw" / "nlcd_impervious_2021_phoenix.tif"
OUT_PRIORITY = ROOT / "output" / "priority_intervention_tracts.csv"


def per_tract_mean(tracts: gpd.GeoDataFrame, raster_path: Path) -> list[float]:
    """Reproject tracts to raster CRS and compute zonal mean per tract using rasterio.mask.

    Bypasses rasterstats.zonal_stats, which segfaults on macOS when fiona's
    GDAL 3.5 and rasterio's GDAL 3.8 are both loaded in the same process.
    """
    with rasterio.open(raster_path) as src:
        t = tracts.to_crs(src.crs)
        nodata = src.nodata
        means: list[float] = []
        for geom in t.geometry:
            try:
                cropped, _ = rio_mask(
                    src, [mapping(geom)], crop=True, filled=True, nodata=nodata if nodata is not None else 0
                )
            except ValueError:
                means.append(0.0)
                continue
            arr = cropped[0].astype("float64")
            valid = np.isfinite(arr)
            if nodata is not None:
                valid &= arr != nodata
            if not valid.any():
                means.append(0.0)
            else:
                means.append(float(arr[valid].mean()))
        return means


def minmax(s: pd.Series) -> pd.Series:
    a, b = s.min(), s.max()
    return (s - a) / (b - a) if b > a else pd.Series(0.0, index=s.index)


tracts = gpd.read_file(RISK_GJ)
print(f"Loaded {len(tracts)} risk-classified tracts")

print("Computing zonal-mean tree canopy %...")
tracts["tcc_pct"] = per_tract_mean(tracts, TCC)
print(f"  TCC range: {min(tracts['tcc_pct']):.2f}–{max(tracts['tcc_pct']):.2f}%; median {float(np.median(tracts['tcc_pct'])):.2f}%")

print("Computing zonal-mean impervious %...")
tracts["imp_pct"] = per_tract_mean(tracts, IMP)
print(f"  Impervious range: {min(tracts['imp_pct']):.2f}–{max(tracts['imp_pct']):.2f}%; median {float(np.median(tracts['imp_pct'])):.2f}%")

# --- Cool-roof suitability ---
tracts["cool_roof_score"] = (
    tracts["h_storage_norm"] * 0.4
    + minmax(tracts["imp_pct"]).values * 0.3
    + tracts["Risk"] * 0.3
)

# --- Tree-canopy suitability ---
tracts["canopy_deficit"] = 1.0 - minmax(tracts["tcc_pct"]).values
tracts["tree_canopy_score"] = (
    tracts["Risk"] * 0.5
    + tracts["canopy_deficit"] * 0.5
)

# --- Priority intervention list ---
top_q5_mask = tracts["risk_quintile"] == 5
top_decile_cool = tracts["cool_roof_score"] >= tracts["cool_roof_score"].quantile(0.9)
top_decile_canopy = tracts["tree_canopy_score"] >= tracts["tree_canopy_score"].quantile(0.9)
priority_mask = top_q5_mask & (top_decile_cool | top_decile_canopy)

priority = tracts.loc[priority_mask].copy()
priority["priority_reason"] = np.where(
    top_decile_cool & top_decile_canopy,
    "both",
    np.where(top_decile_cool, "cool_roof", "tree_canopy"),
)[priority_mask.values]
priority = priority.sort_values("Risk", ascending=False)
print(f"\nPriority tracts: {len(priority)} (top-quintile Risk + top-decile of either surface)")
print(priority["priority_reason"].value_counts())

priority_cols = [
    "GEOID",
    "Risk",
    "risk_quintile",
    "dominant_driver",
    "cool_roof_score",
    "tree_canopy_score",
    "priority_reason",
    "tcc_pct",
    "imp_pct",
]
priority[priority_cols].to_csv(OUT_PRIORITY, index=False)
print(f"Wrote {OUT_PRIORITY}")

# Save the full enriched tracts back to overwrite the existing risk layer
tracts.to_file(RISK_GJ, driver="GeoJSON")
tracts.to_file(RISK_SHP)
tracts.drop(columns="geometry").to_csv(RISK_CSV, index=False)
print(f"Updated {RISK_GJ}, {RISK_SHP}, {RISK_CSV} with cool_roof_score, tree_canopy_score, tcc_pct, imp_pct, canopy_deficit")
