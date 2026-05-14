"""Fetch 2020 Decennial Census housing units (H1_001N) per block for the
tracts that overlap Phoenix.

ACS doesn't publish below block-group; for per-block housing units the
authoritative source is the 2020 Decennial Census (DHC), table H1.

Output: CSV of block GEOID + housing units, plus a GeoJSON joining to
TIGER block polygons (subset to overlapping tracts only).
"""
from pathlib import Path
import os
import io
import json
import zipfile
import urllib.request
import urllib.parse
import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TRACTS = ROOT / "output" / "tracts_phoenix_overlap" / "tracts_overlapping_phoenix.geojson"
OUT_DIR = ROOT / "output" / "blocks_housing_units"
OUT_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR = ROOT / "data" / "raw" / "census_blocks"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

CENSUS_API_KEY = os.environ.get("CENSUS_API_KEY")  # optional; required only above ~500 calls/day
DATASET = "https://api.census.gov/data/2020/dec/dhc"

tracts = gpd.read_file(TRACTS)
tracts["GEOID"] = tracts["GEOID"].astype(str)
print(f"Loaded {len(tracts)} Phoenix-overlapping tracts")

# Group tract GEOIDs by (state, county) so we can issue one API call per county.
tracts["STATEFP"] = tracts["STATEFP"].astype(str).str.zfill(2)
tracts["COUNTYFP"] = tracts["COUNTYFP"].astype(str).str.zfill(3)
tract_geoids = set(tracts["GEOID"])
counties = sorted(set(zip(tracts["STATEFP"], tracts["COUNTYFP"])))
print(f"Counties spanned: {counties}")


def fetch_blocks_for_county(state: str, county: str) -> pd.DataFrame:
    """One Census API call returns every block in a county."""
    params = {
        "get": "H1_001N,NAME",
        "for": "block:*",
        "in": f"state:{state} county:{county}",
    }
    if CENSUS_API_KEY:
        params["key"] = CENSUS_API_KEY
    qs = urllib.parse.urlencode(params, safe=":,*")
    url = f"{DATASET}?{qs}"
    print(f"  GET {url[:160]}...")
    req = urllib.request.Request(url, headers={"User-Agent": "phoenix-research"})
    with urllib.request.urlopen(req, timeout=300) as r:
        body = r.read().decode("utf-8")
    try:
        rows = json.loads(body)
    except json.JSONDecodeError:
        raise RuntimeError(f"Census API did not return JSON. First 500 chars:\n{body[:500]}")
    if not rows or not isinstance(rows, list):
        raise RuntimeError(f"Unexpected API payload: {body[:500]}")
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df["H1_001N"] = pd.to_numeric(df["H1_001N"], errors="coerce").astype("Int64")
    df["GEOID_BLOCK"] = (
        df["state"].astype(str).str.zfill(2)
        + df["county"].astype(str).str.zfill(3)
        + df["tract"].astype(str).str.zfill(6)
        + df["block"].astype(str).str.zfill(4)
    )
    df["GEOID_TRACT"] = df["GEOID_BLOCK"].str[:11]
    return df


def fetch_block_geometries(state: str, county: str) -> gpd.GeoDataFrame:
    """Download TIGER 2020 block shapefile for a state (cached), filter to county."""
    fname = f"tl_2020_{state}_tabblock20"
    shp = CACHE_DIR / fname / f"{fname}.shp"
    if not shp.exists():
        url = f"https://www2.census.gov/geo/tiger/TIGER2020/TABBLOCK20/{fname}.zip"
        print(f"  Downloading {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "phoenix-research"})
        with urllib.request.urlopen(req, timeout=600) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
            z.extractall(CACHE_DIR / fname)
    gdf = gpd.read_file(shp)
    gdf["GEOID_BLOCK"] = gdf["GEOID20"].astype(str)
    gdf["GEOID_TRACT"] = gdf["GEOID_BLOCK"].str[:11]
    gdf = gdf[gdf["COUNTYFP20"].astype(str).str.zfill(3) == county]
    return gdf[["GEOID_BLOCK", "GEOID_TRACT", "geometry"]]


all_blocks = []
all_geoms = []
for state, county in counties:
    print(f"\n=== state={state} county={county} ===")
    df = fetch_blocks_for_county(state, county)
    df = df[df["GEOID_TRACT"].isin(tract_geoids)].copy()
    print(f"  blocks in overlapping tracts: {len(df)}")
    all_blocks.append(df)

    geoms = fetch_block_geometries(state, county)
    geoms = geoms[geoms["GEOID_TRACT"].isin(tract_geoids)].copy()
    print(f"  block polygons in overlapping tracts: {len(geoms)}")
    all_geoms.append(geoms)

blocks = pd.concat(all_blocks, ignore_index=True)
geoms = gpd.GeoDataFrame(pd.concat(all_geoms, ignore_index=True), crs=all_geoms[0].crs)

merged = geoms.merge(
    blocks[["GEOID_BLOCK", "H1_001N", "NAME"]], on="GEOID_BLOCK", how="left"
)
merged = merged.rename(columns={"H1_001N": "housing_units"})
missing = merged["housing_units"].isna().sum()
print(f"\nMerged blocks: {len(merged)}  missing housing_units: {missing}")
print("housing_units summary:")
print(merged["housing_units"].describe())
print(f"Blocks with housing_units > 0: {(merged['housing_units'] > 0).sum()}")

csv_path = OUT_DIR / "blocks_housing_units.csv"
geojson_path = OUT_DIR / "blocks_housing_units.geojson"
shp_path = OUT_DIR / "blocks_housing_units.shp"
merged.drop(columns="geometry").to_csv(csv_path, index=False)
merged.to_file(geojson_path, driver="GeoJSON")
merged.to_file(shp_path)
print(f"\nWrote {csv_path}")
print(f"Wrote {geojson_path}")
print(f"Wrote {shp_path}")
