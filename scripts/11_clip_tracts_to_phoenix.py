"""Clip the 387 Phoenix-overlapping tracts to the City of Phoenix polygon.

Input:
  output/tracts_phoenix_overlap/tracts_overlapping_phoenix.geojson   (387 tracts)
  data/raw/phoenix_boundary/tl_2024_04_place.shp                     (TIGER/Line)

Output:
  output/tracts_clipped_to_phoenix/tracts_clipped_to_phoenix.gpkg
  output/tracts_clipped_to_phoenix/tracts_clipped_to_phoenix.shp + sidecars

Each tract's geometry is replaced with its intersection with the Phoenix
polygon. ALL 387 tracts are preserved in the output (count is asserted) so
the result stays in 1:1 correspondence with the risk-analysis framework --
even the few tracts whose inside-Phoenix portion is tiny are kept with
whatever sliver remains within the city limit. Two new columns
(`clipped_area_m2`, `clipped_area_km2`) record the post-clip area; the
original ALAND values are dropped so they cannot be confused with the
clipped area in ArcGIS Pro.

Output CRS is EPSG:32612 (UTM 12N, metres) for consistency with the
output/arcgis_pro_layers/ exports and so the area columns read directly
in metric units.
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
from shapely.geometry import GeometryCollection, MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.validation import make_valid


def keep_polygonal(geom: BaseGeometry) -> BaseGeometry:
    """Strip non-polygon parts from a (possibly mixed) intersection result.

    Polygon ∩ Polygon can yield a GeometryCollection containing the polygon
    plus stray LineStrings/Points where the cut grazes a vertex. Shapefile
    / GeoPackage cannot store mixed-type collections in a polygon column, so
    we keep only the polygonal pieces.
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
        # Flatten any nested MultiPolygons
        parts: list[Polygon] = []
        for p in polys:
            if isinstance(p, MultiPolygon):
                parts.extend(p.geoms)
            else:
                parts.append(p)
        return MultiPolygon(parts)
    # Anything else (LineString, Point) means the intersection has no area
    return Polygon()

ROOT = Path(__file__).resolve().parent.parent
TRACTS_IN = ROOT / "output" / "tracts_phoenix_overlap" / "tracts_overlapping_phoenix.geojson"
BOUNDARY = ROOT / "data" / "raw" / "phoenix_boundary" / "tl_2024_04_place.shp"
OUT_DIR = ROOT / "output" / "tracts_clipped_to_phoenix"
OUT_GPKG = OUT_DIR / "tracts_clipped_to_phoenix.gpkg"
OUT_SHP = OUT_DIR / "tracts_clipped_to_phoenix.shp"

METRIC = "EPSG:32612"

# --- Load + reproject to a metric CRS ---
tracts = gpd.read_file(TRACTS_IN).to_crs(METRIC)
print(f"Loaded {len(tracts)} input tracts (CRS: {METRIC})")
assert len(tracts) == 387, f"Expected 387 input tracts, got {len(tracts)}"

places = gpd.read_file(BOUNDARY).to_crs(METRIC)
phoenix = places[places["NAME"] == "Phoenix"].copy()
assert len(phoenix) == 1, f"Expected 1 Phoenix polygon row, got {len(phoenix)}"
phoenix_geom = make_valid(phoenix.geometry.iloc[0])

# --- Make tract geometries valid before intersection (TIGER polygons sometimes
# have self-touching rings that make .intersection() raise GEOSException). ---
tracts["geometry"] = tracts.geometry.apply(make_valid)

# --- Per-tract clip ---
tracts["geometry"] = tracts.geometry.intersection(phoenix_geom)

# Strip non-polygon fragments from mixed GeometryCollection outputs (where the
# cut grazes a tract vertex and produces a polygon + stray line/point).
n_collections_before = int((tracts.geometry.geom_type == "GeometryCollection").sum())
tracts["geometry"] = tracts.geometry.apply(keep_polygonal)
geom_types = tracts.geometry.geom_type.value_counts().to_dict()
print(f"Output geometry types after cleanup: {geom_types}")
if n_collections_before:
    print(f"Cleaned up {n_collections_before} mixed GeometryCollection results.")

# --- Verify count + no empty geometries ---
n_empty = int(tracts.geometry.is_empty.sum())
assert n_empty == 0, f"{n_empty} tracts have empty geometry after clipping"
assert len(tracts) == 387, f"Expected 387 output tracts, got {len(tracts)}"

# --- Recompute area attributes for the clipped polygons ---
tracts["clipped_area_m2"] = tracts.geometry.area
tracts["clipped_area_km2"] = tracts["clipped_area_m2"] / 1_000_000.0

# --- Trim columns: keep canonical IDs + clipped-area metrics; drop ALAND/AWATER
# (they were the unclipped tract-level totals and would mislead in ArcGIS). ---
keep = [
    "STATEFP", "COUNTYFP", "TRACTCE", "GEOID", "NAMELSAD",
    "overlap_pct", "overlap_m2",
    "clipped_area_m2", "clipped_area_km2",
    "geometry",
]
keep = [c for c in keep if c in tracts.columns]
tracts = tracts[keep]

# --- Write ---
OUT_DIR.mkdir(parents=True, exist_ok=True)
tracts.to_file(OUT_GPKG, driver="GPKG", layer="tracts_clipped_to_phoenix")
tracts.to_file(OUT_SHP)

# --- Summary diagnostics ---
total_clipped = float(tracts["clipped_area_km2"].sum())
phoenix_area = float(phoenix_geom.area / 1e6)
print(f"Wrote {OUT_GPKG.name} + .shp ({len(tracts)} tracts)")
print(f"Total clipped tract area: {total_clipped:.1f} km^2")
print(f"Phoenix polygon area:     {phoenix_area:.1f} km^2")
print(f"Coverage of city by tracts: {100*total_clipped/phoenix_area:.1f}%")

# Spot-check: 5 smallest clipped tracts (the tracts that barely overlap).
print("\n5 smallest clipped tracts (mostly outside city, kept anyway):")
print(
    tracts.nsmallest(5, "clipped_area_km2")[
        ["GEOID", "NAMELSAD", "overlap_pct", "clipped_area_km2"]
    ].to_string(index=False)
)
