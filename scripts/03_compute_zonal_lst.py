"""Zonal-mean LST per Phoenix-overlapping tract for two raster variants."""
from pathlib import Path
import geopandas as gpd
import numpy as np
import rasterio
from rasterstats import zonal_stats

ROOT = Path(__file__).resolve().parent.parent
TRACTS = ROOT / "output" / "tracts_phoenix_overlap" / "tracts_overlapping_phoenix.geojson"
OUT_ROOT = ROOT / "output"

VARIANTS = {
    "tracts_lst_allfilled": ROOT / "data" / "derived" / "modis_lst_night_filled.tif",
    "tracts_lst_withholes": ROOT / "data" / "raw" / "modis_lst_night.tif",
}

NODATA = -9999.0

tracts = gpd.read_file(TRACTS)
print(f"Loaded {len(tracts)} tracts (CRS: {tracts.crs})")

for folder, raster_path in VARIANTS.items():
    print(f"\n=== {folder} :: {raster_path.name} ===")
    out_dir = OUT_ROOT / folder
    out_dir.mkdir(exist_ok=True)

    with rasterio.open(raster_path) as r:
        raster_crs = r.crs
        raster_transform = r.transform
        raster_arr = r.read(1).astype("float32")

    mask = ~np.isfinite(raster_arr)
    raster_arr = np.where(mask, NODATA, raster_arr).astype("float32")
    print(f"Raster CRS: {raster_crs}  masked nodata pixels: {int(mask.sum())}")

    tracts_v = tracts.to_crs(raster_crs) if tracts.crs != raster_crs else tracts.copy()

    stats = zonal_stats(
        tracts_v,
        raster_arr,
        affine=raster_transform,
        stats=["mean", "count"],
        geojson_out=False,
        all_touched=True,
        nodata=NODATA,
    )

    tracts_v["lst_mean"] = [s["mean"] for s in stats]
    tracts_v["lst_pixel_count"] = [s["count"] for s in stats]

    zero_count = int((tracts_v["lst_pixel_count"] == 0).sum())
    print(f"Tracts with 0 valid pixels: {zero_count} of {len(tracts_v)}")
    print("lst_mean summary:")
    print(tracts_v["lst_mean"].describe())

    tracts_v.to_file(out_dir / "tracts_lst.geojson", driver="GeoJSON")
    tracts_v.to_file(out_dir / "tracts_lst.shp")
    tracts_v.drop(columns="geometry").to_csv(
        out_dir / "tracts_lst.csv", index=False
    )
    print(f"Wrote outputs to {out_dir}")
