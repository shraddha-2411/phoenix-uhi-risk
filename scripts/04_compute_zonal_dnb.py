"""Zonal mean of VIIRS DNB (anthropogenic-heat proxy) per Phoenix tract."""
from pathlib import Path
import geopandas as gpd
import numpy as np
import rasterio
from rasterstats import zonal_stats

ROOT = Path(__file__).resolve().parent.parent
TRACTS = ROOT / "output" / "tracts_phoenix_overlap" / "tracts_overlapping_phoenix.geojson"
RASTER = ROOT / "data" / "raw" / "viirs_dnb_summer_2023.tif"
OUT = ROOT / "data" / "derived" / "tracts_dnb_zonal.csv"
OUT.parent.mkdir(parents=True, exist_ok=True)

NODATA = -9999.0

tracts = gpd.read_file(TRACTS)
print(f"Loaded {len(tracts)} tracts (CRS: {tracts.crs})")

with rasterio.open(RASTER) as r:
    raster_crs = r.crs
    raster_transform = r.transform
    arr = r.read(1).astype("float32")

mask = ~np.isfinite(arr)
arr = np.where(mask, NODATA, arr).astype("float32")
print(f"Raster CRS: {raster_crs}; nodata pixels: {int(mask.sum())} of {arr.size}")

tracts_v = tracts.to_crs(raster_crs) if tracts.crs != raster_crs else tracts.copy()

stats = zonal_stats(
    tracts_v,
    arr,
    affine=raster_transform,
    stats=["mean", "count"],
    geojson_out=False,
    all_touched=True,
    nodata=NODATA,
)

tracts_v["dnb_mean"] = [s["mean"] for s in stats]
tracts_v["dnb_pixel_count"] = [s["count"] for s in stats]

zero_count = int((tracts_v["dnb_pixel_count"] == 0).sum())
print(f"Tracts with 0 valid DNB pixels: {zero_count} of {len(tracts_v)}")
print("dnb_mean summary:")
print(tracts_v["dnb_mean"].describe())

assert len(tracts_v) == 387, f"Expected 387 tracts, got {len(tracts_v)}"
assert zero_count == 0, f"All tracts must have DNB coverage; {zero_count} are empty"

tracts_v.drop(columns="geometry").to_csv(OUT, index=False)
print(f"Wrote {OUT}")
