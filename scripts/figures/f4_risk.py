"""F4: Composite risk index, quintile-classified."""
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

from _common import (
    add_north_arrow,
    add_scale_bar,
    load_tracts,
    save_fig,
    style_axes,
)

tracts = load_tracts()

fig, ax = plt.subplots(figsize=(10, 10))

# YlOrRd discretised to 5 quintile colours so the categorical legend reads cleanly
ramp = ListedColormap(["#fee5d9", "#fcae91", "#fb6a4a", "#de2d26", "#a50f15"])
tracts.plot(
    column="risk_quintile",
    ax=ax,
    cmap=ramp,
    categorical=True,
    legend=True,
    edgecolor="white",
    linewidth=0.2,
    legend_kwds={
        "loc": "lower left",
        "fontsize": 9,
        "title": "Risk quintile (1 = lowest, 5 = highest)",
    },
)
style_axes(ax)
add_north_arrow(ax)
add_scale_bar(ax)
ax.set_title(
    "Figure 4. Composite risk index — Risk = H × E × V (quintile-classified, n = 387 tracts).",
    fontsize=11,
    loc="left",
    pad=12,
)
save_fig(fig, "F4_risk.png")
