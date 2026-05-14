"""Step 1+2: download WorldPop USA 2020 constrained, crop to Phoenix bbox.

Constrained product: population is allocated only to pixels with Maxar
building footprints, which directly addresses the residential-classification
concern (no smearing across non-built pixels).

Source: WorldPop USA constrained, 100 m, top-down un-adjusted, year 2020.
The maxar_v1 folder only covers African countries; the USA constrained
raster lives under .../Global_2000_2020_Constrained/2020/BSGM/USA/.
"""
from pathlib import Path
import urllib.request
import geopandas as gpd
import rasterio
from rasterio.mask import mask as rio_mask
from shapely.geometry import box

ROOT = Path(__file__).resolve().parent.parent
TRACTS = ROOT / "output" / "tracts_phoenix_overlap" / "tracts_overlapping_phoenix.geojson"
SRC = ROOT / "data" / "raw" / "worldpop_usa_2020_constrained.tif"
DST = ROOT / "data" / "derived" / "worldpop_phoenix.tif"
DST.parent.mkdir(parents=True, exist_ok=True)
SRC.parent.mkdir(parents=True, exist_ok=True)

URL = (
    "https://data.worldpop.org/GIS/Population/Global_2000_2020_Constrained/"
    "2020/BSGM/USA/usa_ppp_2020_constrained.tif"
)

if not SRC.exists():
    print(f"Downloading {URL} (~1.1 GB)")
    req = urllib.request.Request(URL, headers={"User-Agent": "phoenix-research"})
    with urllib.request.urlopen(req, timeout=1800) as r, open(SRC, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    print(f"  wrote {SRC} ({SRC.stat().st_size / 1e9:.2f} GB)")
else:
    print(f"Reusing cached raster {SRC}")

tracts = gpd.read_file(TRACTS)
print(f"Loaded {len(tracts)} tracts (CRS: {tracts.crs})")

with rasterio.open(SRC) as src:
    # WorldPop is EPSG:4326, tracts are 4269 — close enough for bbox crop, but
    # reproject the tract bbox to the raster CRS to be exact.
    tracts_src = tracts.to_crs(src.crs)
    minx, miny, maxx, maxy = tracts_src.total_bounds
    buf = 0.01  # ~1 km padding to avoid edge clipping during zonal stats
    geom = [box(minx - buf, miny - buf, maxx + buf, maxy + buf)]
    out_arr, out_transform = rio_mask(src, geom, crop=True)
    meta = src.meta.copy()
    meta.update(
        height=out_arr.shape[1],
        width=out_arr.shape[2],
        transform=out_transform,
        compress="deflate",
    )
    with rasterio.open(DST, "w", **meta) as dst:
        dst.write(out_arr)

print(f"Cropped to {DST}  shape={out_arr.shape}  CRS={meta['crs']}")
