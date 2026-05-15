"""Export per-figure GeoPackage layers for hand-styling in ArcGIS Pro.

One file per map, only the columns that figure needs (inputs + classification +
human-readable label), nothing redundant. Quintile bin columns are pre-computed
as integers 1..5 so each map can be symbolised via "Unique Values" in one click.

For each layer EXCEPT the F1 Phoenix boundary, two versions are written:
  output/arcgis_pro_layers/unclipped/   -- full tract polygons (TIGER 2025)
  output/arcgis_pro_layers/clipped/     -- tract polygons intersected with the
                                           City of Phoenix boundary
Both versions preserve all 387 tracts in 1:1 correspondence with the risk
analysis, with all attribute columns identical. F1 (the Phoenix boundary
itself) is written only to unclipped/ -- clipping a polygon to itself is a
no-op.

Layers exported per side:
  F2a_lst                  -- F2(a) MODIS night LST  -- H_idx input
  F2b_dnb                  -- F2(b) VIIRS DNB context -- NOT in H_idx
  F3a_pwd                  -- F3(a) Exposure / population-weighted density
  F3b_vulnerability        -- F3(b) Vulnerability composite + V1..V4 inputs
  F4_risk                  -- F4   Composite risk = H x E x V
  F5_dominant_driver       -- F5   Dominant driver categorical
  F6a_cool_roof            -- F6(a) Cool-roof suitability
  F6b_tree_canopy          -- F6(b) Tree-canopy suitability

  + F1_phoenix_boundary in unclipped/ only.
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import GeometryCollection, MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "output" / "tracts_risk.geojson"
PRIORITY_CSV = ROOT / "output" / "priority_intervention_tracts.csv"
PLACES = ROOT / "data" / "raw" / "phoenix_boundary" / "tl_2024_04_place.shp"

OUT_ROOT = ROOT / "output" / "arcgis_pro_layers"
OUT_UNCLIPPED = OUT_ROOT / "unclipped"
OUT_CLIPPED = OUT_ROOT / "clipped"
OUT_UNCLIPPED.mkdir(parents=True, exist_ok=True)
OUT_CLIPPED.mkdir(parents=True, exist_ok=True)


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


def keep_polygonal(geom: BaseGeometry) -> BaseGeometry:
    """Strip non-polygon parts from a (possibly mixed) intersection result.

    Polygon ∩ Polygon can yield a GeometryCollection containing the polygon
    plus stray LineStrings / Points where the cut grazes a vertex; Shapefile
    and GeoPackage cannot store mixed-type collections, so keep only the
    polygonal pieces.
    """
    if geom.is_empty:
        return geom
    if isinstance(geom, (Polygon, MultiPolygon)):
        return geom
    if isinstance(geom, GeometryCollection):
        polys = [g for g in geom.geoms if isinstance(g, (Polygon, MultiPolygon))]
        if not polys:
            return Polygon()
        if len(polys) == 1:
            return polys[0]
        parts: list[Polygon] = []
        for p in polys:
            if isinstance(p, MultiPolygon):
                parts.extend(p.geoms)
            else:
                parts.append(p)
        return MultiPolygon(parts)
    return Polygon()


def clip_to_phoenix(gdf: gpd.GeoDataFrame, phoenix_geom: BaseGeometry) -> gpd.GeoDataFrame:
    """Per-tract intersection with the Phoenix polygon, count-preserving.

    Validates each tract geometry, intersects with the Phoenix polygon,
    cleans up mixed GeometryCollection results, and asserts no rows have
    been dropped.
    """
    out = gdf.copy()
    out["geometry"] = out.geometry.apply(make_valid)
    out["geometry"] = out.geometry.intersection(phoenix_geom)
    out["geometry"] = out.geometry.apply(keep_polygonal)
    assert len(out) == len(gdf), f"clip dropped rows: {len(gdf)} -> {len(out)}"
    return out


def write_layer(
    gdf: gpd.GeoDataFrame,
    columns: list[str],
    stem: str,
    out_dir: Path,
) -> None:
    """Write a GeoPackage AND a Shapefile copy to out_dir. Only `columns` are kept."""
    cols = [c for c in columns if c in gdf.columns and c != "geometry"]
    sub = gpd.GeoDataFrame(gdf[cols].copy(), geometry=gdf.geometry, crs=gdf.crs)
    gpkg = out_dir / f"{stem}.gpkg"
    shp = out_dir / f"{stem}.shp"
    sub.to_file(gpkg, layer=stem, driver="GPKG")
    sub.to_file(shp)
    print(f"  Wrote {out_dir.name}/{gpkg.name} + .shp  ({len(cols)} attribute cols)")


def write_layer_pair(
    g_unc: gpd.GeoDataFrame,
    g_clip: gpd.GeoDataFrame,
    columns: list[str],
    stem: str,
) -> None:
    """Write both unclipped and clipped versions of the same layer."""
    print(f"-- {stem} --")
    write_layer(g_unc, columns, stem, OUT_UNCLIPPED)
    write_layer(g_clip, columns, stem, OUT_CLIPPED)


# ---------- Load source ----------
g = gpd.read_file(SRC)
g["GEOID"] = g["GEOID"].astype(str).str.zfill(11)
print(f"Loaded {len(g)} tracts; CRS: {g.crs}")
g = g.to_crs("EPSG:32612")

# Merge priority_reason from the standalone CSV (only the priority tracts get a value).
priority = pd.read_csv(PRIORITY_CSV, dtype={"GEOID": str})
priority["GEOID"] = priority["GEOID"].str.zfill(11)
g = g.merge(priority[["GEOID", "priority_reason"]], on="GEOID", how="left")
print(f"Merged priority_reason; {g['priority_reason'].notna().sum()} priority tracts flagged.")

# ---------- Phoenix polygon (for clipping) ----------
places = gpd.read_file(PLACES)
phoenix = places[places["NAME"] == "Phoenix"].copy().to_crs("EPSG:32612")
assert len(phoenix) == 1, f"Expected 1 Phoenix polygon, got {len(phoenix)}"
phoenix_geom = make_valid(phoenix.geometry.iloc[0])

# ---------- Build the clipped twin once; pre-clip carries every attribute column ----------
g_clipped = clip_to_phoenix(g, phoenix_geom)
ct = g_clipped.geometry.geom_type.value_counts().to_dict()
print(f"Clipped geometry types: {ct}")
total_clipped_km2 = float(g_clipped.geometry.area.sum() / 1e6)
phoenix_area_km2 = float(phoenix_geom.area / 1e6)
print(
    f"Clipped tract area sum: {total_clipped_km2:.1f} km^2  "
    f"(Phoenix polygon: {phoenix_area_km2:.1f} km^2  "
    f"-> coverage {100*total_clipped_km2/phoenix_area_km2:.1f}%)"
)

# ---------- F1: Phoenix municipal boundary (unclipped only) ----------
print("-- F1_phoenix_boundary --")
write_layer(
    phoenix,
    ["NAME", "NAMELSAD", "GEOID", "ALAND", "AWATER"],
    "F1_phoenix_boundary",
    OUT_UNCLIPPED,
)

# ---------- F2a: MODIS night LST (H_idx input) ----------
for frame in (g, g_clipped):
    frame["lst_q"] = quintile_int(frame["lst_mean"])
    frame["lst_label"] = quintile_label(frame["lst_mean"], fmt="{:.2f}", unit=" °C")
write_layer_pair(g, g_clipped, KEEP_BASE + ["lst_mean", "lst_q", "lst_label"], "F2a_lst")

# ---------- F2b: VIIRS DNB context (NOT in H_idx) ----------
for frame in (g, g_clipped):
    frame["dnb_q"] = quintile_int(frame["dnb_mean"])
    frame["dnb_label"] = quintile_label(
        frame["dnb_mean"], fmt="{:.1f}", unit=" nW/cm²/sr"
    )
write_layer_pair(g, g_clipped, KEEP_BASE + ["dnb_mean", "dnb_q", "dnb_label"], "F2b_dnb")

# ---------- F3a: Population-weighted density ----------
for frame in (g, g_clipped):
    frame["pwd_q"] = quintile_int(frame["pwd_residents_per_km2"])
    frame["pwd_label"] = quintile_label(
        frame["pwd_residents_per_km2"], fmt="{:,.0f}", unit=" /km²"
    )
write_layer_pair(
    g,
    g_clipped,
    KEEP_BASE + ["worldpop_total", "pwd_residents_per_km2", "pwd_q", "pwd_label"],
    "F3a_pwd",
)

# ---------- F3b: Vulnerability composite + V1..V4 inputs ----------
for frame in (g, g_clipped):
    frame["vidx_q"] = quintile_int(frame["V_idx"])
    frame["vidx_label"] = quintile_label(frame["V_idx"], fmt="{:.2f}", unit="")
write_layer_pair(
    g,
    g_clipped,
    KEEP_BASE
    + [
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
for frame in (g, g_clipped):
    frame["risk_label"] = quintile_label(frame["Risk"], fmt="{:.2f}", unit="")
write_layer_pair(
    g,
    g_clipped,
    KEEP_BASE + ["H_idx", "E_idx", "V_idx", "Risk", "risk_quintile", "risk_label"],
    "F4_risk",
)

# ---------- F5: Dominant-driver categorical ----------
write_layer_pair(
    g,
    g_clipped,
    KEEP_BASE + ["H_idx", "E_idx", "V_idx", "dominant_driver"],
    "F5_dominant_driver",
)

# ---------- F6a: Cool-roof suitability ----------
for frame in (g, g_clipped):
    frame["cool_roof_q"] = quintile_int(frame["cool_roof_score"])
    frame["cool_roof_label"] = quintile_label(
        frame["cool_roof_score"], fmt="{:.2f}", unit=""
    )
write_layer_pair(
    g,
    g_clipped,
    KEEP_BASE
    + [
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
for frame in (g, g_clipped):
    frame["canopy_q"] = quintile_int(frame["tree_canopy_score"])
    frame["canopy_label"] = quintile_label(
        frame["tree_canopy_score"], fmt="{:.2f}", unit=""
    )
write_layer_pair(
    g,
    g_clipped,
    KEEP_BASE
    + [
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

print(
    f"\nAll layers written to {OUT_UNCLIPPED} and {OUT_CLIPPED}\n"
    f"CRS: EPSG:32612 (UTM zone 12N, metres) -- ArcGIS Pro will pick up correctly."
)
