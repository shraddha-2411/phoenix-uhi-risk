"""F1: Phoenix study area showing the City of Phoenix boundary, 387 census tracts,
and a basemap reference."""
import contextily as cx
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from _common import (
    add_north_arrow,
    add_scale_bar,
    load_phoenix_boundary,
    load_tracts,
    save_fig,
    style_axes,
)

tracts = load_tracts()
phoenix = load_phoenix_boundary()

fig, ax = plt.subplots(figsize=(10, 10))
tracts.plot(ax=ax, facecolor="none", edgecolor="grey", linewidth=0.4)
phoenix.boundary.plot(ax=ax, color="black", linewidth=1.6)
cx.add_basemap(ax, source=cx.providers.CartoDB.PositronNoLabels, crs=tracts.crs, alpha=0.7)
style_axes(ax)
add_north_arrow(ax)
add_scale_bar(ax, length_km=10)
ax.set_title(
    "Figure 1. Study area — City of Phoenix and 387 overlapping census tracts (TIGER/Line 2025)",
    fontsize=11,
    loc="left",
    pad=12,
)
legend_handles = [
    Line2D([0], [0], color="black", linewidth=1.6, label="City of Phoenix"),
    Line2D([0], [0], color="grey", linewidth=0.4, label="Census tract (n = 387)"),
]
ax.legend(handles=legend_handles, loc="lower right", fontsize=9, framealpha=0.95)
save_fig(fig, "F1_study_area.png")
