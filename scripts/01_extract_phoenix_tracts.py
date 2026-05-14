"""Output GeoJSON + Shapefile for every census tract that overlaps Phoenix."""
from pathlib import Path
import geopandas as gpd

ROOT = Path(__file__).resolve().parent.parent
TRACTS = ROOT / "data" / "raw" / "census_tracts" / "tl_2025_04_tract.shp"
PLACES = ROOT / "data" / "raw" / "phoenix_boundary" / "tl_2024_04_place.shp"
OUT_DIR = ROOT / "output" / "tracts_phoenix_overlap"
OUT_DIR.mkdir(parents=True, exist_ok=True)

places = gpd.read_file(PLACES)
phoenix = places[places["NAME"] == "Phoenix"].copy()
assert len(phoenix) == 1, f"Expected 1 Phoenix row, got {len(phoenix)}"

tracts = gpd.read_file(TRACTS)
phoenix = phoenix.to_crs(tracts.crs)

# Project to a metric CRS for accurate area math (UTM 12N covers Arizona).
METRIC = "EPSG:32612"
tracts_m = tracts.to_crs(METRIC)
phoenix_geom_m = phoenix.to_crs(METRIC).geometry.iloc[0]

overlap_area_m2 = tracts_m.geometry.intersection(phoenix_geom_m).area
tract_area_m2 = tracts_m.geometry.area
overlap_pct = overlap_area_m2 / tract_area_m2

# Drop near-zero slivers only. 0.1% of tract area is well below any real overlap.
MIN_OVERLAP_PCT = 0.001
mask = overlap_pct >= MIN_OVERLAP_PCT
tracts_phx = tracts[mask].copy()
tracts_phx["overlap_pct"] = overlap_pct[mask].values
tracts_phx["overlap_m2"] = overlap_area_m2[mask].values
print(
    f"Tracts overlapping Phoenix (>= {MIN_OVERLAP_PCT:.1%} of tract area): "
    f"{len(tracts_phx)} of {len(tracts)}"
)
dropped = (~mask & (overlap_area_m2 > 0)).sum()
print(f"Dropped near-zero sliver tracts: {dropped}")

out_geojson = OUT_DIR / "tracts_overlapping_phoenix.geojson"
out_shp = OUT_DIR / "tracts_overlapping_phoenix.shp"
tracts_phx.to_file(out_geojson, driver="GeoJSON")
tracts_phx.to_file(out_shp)

print(f"Wrote {out_geojson}")
print(f"Wrote {out_shp}")
