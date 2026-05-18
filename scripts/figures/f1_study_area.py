"""F1: Study-area locator — three panels, ArcGIS-style layout.

Right (main):  City of Phoenix red-filled on a Positron basemap.
Top-left:      CONUS with Arizona highlighted in red.
Bottom-left:   Arizona with Phoenix highlighted in red.
"""
from pathlib import Path

import contextily as cx
import geopandas as gpd
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

from _common import (
    ROOT,
    add_north_arrow,
    add_scale_bar,
    load_phoenix_boundary,
    save_fig,
    style_axes,
)

PHOENIX_FILL = "#3D4A7A"
PHOENIX_EDGE = "#1F2747"
AZ_FILL = "#E8D4A8"
STATE_FILL = "#E2E6EC"
STATE_EDGE = "#A6B0BC"

US_STATES = ROOT / "data" / "raw" / "us_states" / "cb_2023_us_state_20m.shp"


def load_us_states_conus() -> gpd.GeoDataFrame:
    states = gpd.read_file(US_STATES)
    return states[~states["STUSPS"].isin(["AK", "HI", "PR"])]


def neatline(ax) -> None:
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("black")
        spine.set_linewidth(0.8)


phoenix = load_phoenix_boundary()
states = load_us_states_conus()
arizona = states[states["STUSPS"] == "AZ"]

phoenix_3857 = phoenix.to_crs("EPSG:3857")
states_conus = states.to_crs("EPSG:5070")  # Albers Equal Area for CONUS
az_state = states_conus[states_conus["STUSPS"] == "AZ"]
arizona_4269 = arizona.to_crs("EPSG:4269")
phoenix_4269 = phoenix.to_crs("EPSG:4269")

fig = plt.figure(figsize=(15, 10), facecolor="white")
gs = GridSpec(
    nrows=2,
    ncols=2,
    figure=fig,
    width_ratios=[1.0, 2.2],
    height_ratios=[1.0, 1.0],
    wspace=0.06,
    hspace=0.08,
)

# ---------- Top-left inset: CONUS, Arizona highlighted ----------
ax_us = fig.add_subplot(gs[0, 0])
states_conus.plot(ax=ax_us, facecolor=STATE_FILL, edgecolor="white", linewidth=0.4)
states_conus.boundary.plot(ax=ax_us, color=STATE_EDGE, linewidth=0.3)
az_state.plot(ax=ax_us, facecolor=PHOENIX_FILL, edgecolor=PHOENIX_EDGE, linewidth=0.6)
ax_us.set_xticks([])
ax_us.set_yticks([])
ax_us.set_aspect("equal")
neatline(ax_us)

# ---------- Bottom-left inset: Arizona, Phoenix highlighted ----------
ax_az = fig.add_subplot(gs[1, 0])
arizona_4269.plot(ax=ax_az, facecolor=AZ_FILL, edgecolor=STATE_EDGE, linewidth=0.6)
phoenix_4269.plot(
    ax=ax_az, facecolor=PHOENIX_FILL, edgecolor=PHOENIX_EDGE, linewidth=0.6
)
# Arizona label, slightly above the state centroid (computed in a projected CRS)
az_centroid = arizona.to_crs("EPSG:32612").geometry.centroid.to_crs("EPSG:4269").iloc[0]
ax_az.annotate(
    "Arizona",
    xy=(az_centroid.x, az_centroid.y + 0.35),
    ha="center",
    va="center",
    fontsize=10,
    color="#222222",
)
ax_az.set_xticks([])
ax_az.set_yticks([])
ax_az.set_aspect("equal")
neatline(ax_az)

# ---------- Right main panel: Phoenix red-filled on basemap ----------
ax_main = fig.add_subplot(gs[:, 1])
phoenix_3857.plot(
    ax=ax_main,
    facecolor=PHOENIX_FILL,
    edgecolor=PHOENIX_EDGE,
    linewidth=0.8,
    alpha=0.85,
)
# Padded extent so neighbouring city labels show up
minx, miny, maxx, maxy = phoenix_3857.total_bounds
pad_x = (maxx - minx) * 0.35
pad_y = (maxy - miny) * 0.10
ax_main.set_xlim(minx - pad_x, maxx + pad_x)
ax_main.set_ylim(miny - pad_y, maxy + pad_y)
cx.add_basemap(
    ax_main,
    source=cx.providers.CartoDB.Positron,
    crs="EPSG:3857",
    zoom=10,
    attribution_size=7,
)
# 'City of Phoenix' label inside the polygon
rep = phoenix_3857.geometry.representative_point().iloc[0]
ax_main.annotate(
    "City of\nPhoenix",
    xy=(rep.x, rep.y),
    ha="center",
    va="center",
    fontsize=12,
    fontweight="bold",
    color="#1a1a1a",
    path_effects=[pe.withStroke(linewidth=3, foreground="white")],
)
ax_main.set_xticks([])
ax_main.set_yticks([])
ax_main.set_aspect("equal")
neatline(ax_main)
add_north_arrow(ax_main)
add_scale_bar(ax_main, length_km=10)

fig.text(
    0.5,
    0.04,
    "Figure 1. Study area — City of Phoenix in regional, state, and national context.",
    ha="center",
    fontsize=11,
)
fig.text(
    0.02,
    0.015,
    "Data sources: U.S. Census Bureau TIGER/Line 2024 (places), 2023 (states); basemap © CartoDB Positron, © OpenStreetMap contributors.",
    ha="left",
    fontsize=7,
    color="#555555",
)

save_fig(fig, "F1_study_area.png")
