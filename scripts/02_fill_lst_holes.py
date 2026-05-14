"""Fill every NaN pixel in the MODIS raster, regardless of hole size.

Iterative neighbour-mean: each pass averages 3x3 valid neighbours into NaN
pixels that have at least one valid neighbour. Pixels filled in this pass
become valid for the next, so fill propagates inward from every edge until
no NaN remains.
"""
from pathlib import Path
import numpy as np
import rasterio
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "raw" / "modis_lst_night.tif"
DST = ROOT / "data" / "derived" / "modis_lst_night_filled.tif"
DST.parent.mkdir(parents=True, exist_ok=True)

MAX_ITERS = 1000

with rasterio.open(SRC) as r:
    arr = r.read(1).astype("float32")
    profile = r.profile.copy()

nan_mask = ~np.isfinite(arr)
print(f"Input NaN pixels: {int(nan_mask.sum())} of {arr.size}")

if not np.isfinite(arr).any():
    raise SystemExit("No valid pixels to seed fill from.")

filled = arr.copy()
remaining = nan_mask.copy()
kernel = np.ones((3, 3), dtype="float32")

iters = 0
while remaining.any() and iters < MAX_ITERS:
    valid = np.isfinite(filled).astype("float32")
    vals = np.where(np.isfinite(filled), filled, 0.0).astype("float32")
    nbr_sum = ndimage.convolve(vals, kernel, mode="constant", cval=0.0)
    nbr_count = ndimage.convolve(valid, kernel, mode="constant", cval=0.0)

    candidates = remaining & (nbr_count > 0)
    if not candidates.any():
        break

    filled[candidates] = nbr_sum[candidates] / nbr_count[candidates]
    remaining &= ~candidates
    iters += 1

print(f"Iterations: {iters}  unfilled remaining: {int(remaining.sum())}")

profile.update(dtype="float32", nodata=np.nan, count=1)
with rasterio.open(DST, "w", **profile) as dst:
    dst.write(filled, 1)

print(f"Wrote {DST}")
print(f"Valid pixels: input={int(np.isfinite(arr).sum())} -> "
      f"output={int(np.isfinite(filled).sum())} of {arr.size}")
