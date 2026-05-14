"""Compute population-weighted density (PWD) per Phoenix tract from WorldPop 100 m.

Step 1: Crop the USA-wide WorldPop raster to Phoenix bbox -> data/derived/worldpop_phoenix_4326.tif
Step 2: For each tract, weight every WorldPop pixel by its own population:
        PWD_t = Σ(pop_p * density_p) / Σ pop_p, where density_p = pop_p / pixel_area_km².
Step 3: Cross-check tract-summed WorldPop totals against ACS B01003 (loaded later in 06).
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.mask import mask as rio_mask
from rasterio.windows import from_bounds
from shapely.geometry import mapping

ROOT = Path(__file__).resolve().parent.parent
TRACTS_PATH = ROOT / "output" / "tracts_phoenix_overlap" / "tracts_overlapping_phoenix.geojson"
WORLDPOP_USA = ROOT / "data" / "raw" / "worldpop_usa_2020_constrained.tif"
WORLDPOP_PHX = ROOT / "data" / "derived" / "worldpop_phoenix_4326.tif"
OUT_CSV = ROOT / "data" / "derived" / "tracts_pwd.csv"

WORLDPOP_PHX.parent.mkdir(parents=True, exist_ok=True)

tracts = gpd.read_file(TRACTS_PATH).to_crs("EPSG:4326")
print(f"Loaded {len(tracts)} tracts; bbox: {tracts.total_bounds}")

# --- Crop USA WorldPop to Phoenix bbox + small buffer ---
buf = 0.05  # ~5 km buffer in degrees
left, bottom, right, top = tracts.total_bounds
left, bottom, right, top = left - buf, bottom - buf, right + buf, top + buf

with rasterio.open(WORLDPOP_USA) as src:
    win = from_bounds(left, bottom, right, top, transform=src.transform)
    arr = src.read(1, window=win)
    transform = src.window_transform(win)
    profile = src.profile.copy()
    profile.update(
        height=arr.shape[0],
        width=arr.shape[1],
        transform=transform,
        compress="lzw",
    )
    nodata = src.nodata if src.nodata is not None else -99999.0

with rasterio.open(WORLDPOP_PHX, "w", **profile) as dst:
    dst.write(arr, 1)

valid = (arr != nodata) & np.isfinite(arr)
total_in_window = float(arr[valid].sum()) if valid.any() else 0.0
print(f"Wrote {WORLDPOP_PHX}; shape: {arr.shape}; total population in window: {total_in_window:,.0f}")

# Pixel area in km^2 — at Phoenix's ~33.5 deg latitude, 0.000833 deg ~ 92.7 m E-W
# (cos(33.5°)*111 km * 0.000833) and 92.7 m N-S; use mean for a constant.
mean_lat_rad = np.deg2rad(0.5 * (bottom + top))
deg_lon_km = 111.32 * np.cos(mean_lat_rad)
deg_lat_km = 110.57
pixel_lon_km = abs(transform.a) * deg_lon_km
pixel_lat_km = abs(transform.e) * deg_lat_km
pixel_area_km2 = pixel_lon_km * pixel_lat_km
print(f"Pixel area: {pixel_area_km2:.5f} km^2 (≈ 100 m grid at lat {0.5*(bottom+top):.2f})")

# --- Per-tract PWD ---
with rasterio.open(WORLDPOP_PHX) as src:
    pwd_values: list[float] = []
    pop_totals: list[float] = []
    for geom in tracts.geometry:
        try:
            cropped, _ = rio_mask(src, [mapping(geom)], crop=True, filled=True, nodata=nodata)
        except ValueError:
            pwd_values.append(0.0)
            pop_totals.append(0.0)
            continue
        pop = cropped[0].astype("float64")
        pop = np.where(pop == nodata, 0.0, pop)
        pop = np.where(np.isfinite(pop), pop, 0.0)
        pop = np.where(pop < 0, 0.0, pop)
        total = float(pop.sum())
        if total <= 0:
            pwd_values.append(0.0)
            pop_totals.append(0.0)
            continue
        density = pop / pixel_area_km2
        pwd = float((pop * density).sum() / total)
        pwd_values.append(pwd)
        pop_totals.append(total)

tracts["worldpop_total"] = pop_totals
tracts["pwd_residents_per_km2"] = pwd_values

print(
    f"PWD distribution: "
    f"min={min(pwd_values):,.0f}, "
    f"median={float(np.median(pwd_values)):,.0f}, "
    f"max={max(pwd_values):,.0f}"
)
zeros = sum(1 for v in pop_totals if v == 0)
print(f"Tracts with zero population: {zeros} of {len(tracts)}")

assert len(tracts) == 387
assert max(pwd_values) > 0, "PWD must produce non-zero values"

tracts.drop(columns="geometry").to_csv(OUT_CSV, index=False)
print(f"Wrote {OUT_CSV}")
