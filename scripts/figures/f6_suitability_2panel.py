"""F6: 2-panel suitability surfaces — (a) cool-roof, (b) tree-canopy expansion."""
import matplotlib.pyplot as plt

from _common import (
    add_north_arrow,
    add_scale_bar,
    load_tracts,
    save_fig,
    style_axes,
)

tracts = load_tracts()

fig, axes = plt.subplots(1, 2, figsize=(14, 8))

# Panel a -- Cool-roof suitability
tracts.plot(
    column="cool_roof_score",
    ax=axes[0],
    cmap="Reds",
    legend=True,
    scheme="quantiles",
    k=5,
    legend_kwds={
        "loc": "lower left",
        "fontsize": 8,
        "title": "Cool-roof priority",
    },
)
style_axes(axes[0])
add_north_arrow(axes[0])
add_scale_bar(axes[0])
axes[0].set_title(
    "(a) Cool-roof retrofit suitability\n(0.4 × H_storage + 0.3 × Impervious + 0.3 × Risk)",
    loc="left",
    fontsize=10,
)

# Panel b -- Tree-canopy expansion suitability
tracts.plot(
    column="tree_canopy_score",
    ax=axes[1],
    cmap="Greens",
    legend=True,
    scheme="quantiles",
    k=5,
    legend_kwds={
        "loc": "lower left",
        "fontsize": 8,
        "title": "Canopy priority",
    },
)
style_axes(axes[1])
add_north_arrow(axes[1])
add_scale_bar(axes[1])
axes[1].set_title(
    "(b) Tree-canopy expansion suitability\n(0.5 × Risk + 0.5 × Canopy deficit)",
    loc="left",
    fontsize=10,
)

fig.suptitle(
    "Figure 6. Response-side suitability surfaces.",
    fontsize=12,
    x=0.02,
    ha="left",
    y=0.98,
)
fig.tight_layout(rect=[0, 0, 1, 0.95])
save_fig(fig, "F6_suitability_2panel.png")
