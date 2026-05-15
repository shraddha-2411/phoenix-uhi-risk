"""F2: 3-panel hazard map — (a) MODIS night LST H_storage,
(b) VIIRS DNB H_anthro, (c) Composite max with attribution overlay."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from _common import (
    add_north_arrow,
    add_scale_bar,
    load_tracts,
    save_fig,
    style_axes,
)

tracts = load_tracts()

fig, axes = plt.subplots(1, 3, figsize=(20, 8))

# Panel a -- H_storage (MODIS night LST mean, deg C)
tracts.plot(
    column="lst_mean",
    ax=axes[0],
    cmap="magma_r",
    legend=True,
    scheme="quantiles",
    k=5,
    legend_kwds={"loc": "lower left", "fontsize": 8, "title": "Night LST (°C)"},
)
style_axes(axes[0])
add_north_arrow(axes[0])
add_scale_bar(axes[0])
axes[0].set_title(
    "(a) H_storage: MODIS night LST mean,\n1 May–30 Sep 2023",
    loc="left",
    fontsize=10,
)

# Panel b -- H_anthro (VIIRS DNB mean radiance)
tracts.plot(
    column="dnb_mean",
    ax=axes[1],
    cmap="cividis",
    legend=True,
    scheme="quantiles",
    k=5,
    legend_kwds={"loc": "lower left", "fontsize": 8, "title": "DNB radiance\n(nW/cm²/sr)"},
)
style_axes(axes[1])
add_north_arrow(axes[1])
add_scale_bar(axes[1])
axes[1].set_title(
    "(b) H_anthro: VIIRS DNB Black Marble,\n1 May–30 Sep 2023",
    loc="left",
    fontsize=10,
)

# Panel c -- Composite max with attribution overlay
tracts.plot(
    column="H_idx",
    ax=axes[2],
    cmap="YlOrRd",
    legend=True,
    scheme="quantiles",
    k=5,
    legend_kwds={"loc": "lower left", "fontsize": 8, "title": "H_idx (max)"},
)
# Hatch anthropogenic-dominated tracts to show attribution
anthro = tracts[tracts["h_dominant_component"] == "anthro"]
if len(anthro) > 0:
    anthro.plot(
        ax=axes[2],
        facecolor="none",
        edgecolor="black",
        hatch="///",
        linewidth=0.0,
        alpha=0.6,
    )
storage = tracts[tracts["h_dominant_component"] == "storage"]
storage.plot(ax=axes[2], facecolor="none", edgecolor="grey", linewidth=0.2, alpha=0.3)
style_axes(axes[2])
add_north_arrow(axes[2])
add_scale_bar(axes[2])
axes[2].set_title(
    "(c) H_idx = max(H_storage, H_anthro);\nhatch = anthropogenic-dominated tract",
    loc="left",
    fontsize=10,
)

# Add a hatch legend swatch on panel c
hatch_patch = mpatches.Patch(facecolor="white", edgecolor="black", hatch="///",
                              label=f"Anthropogenic-dominated (n = {len(anthro)})")
axes[2].legend(handles=[hatch_patch], loc="lower right", fontsize=8, framealpha=0.95)

fig.suptitle(
    "Figure 2. Hazard layer — two-component construction.",
    fontsize=12,
    x=0.02,
    ha="left",
    y=0.98,
)
fig.tight_layout(rect=[0, 0, 1, 0.95])
save_fig(fig, "F2_hazard_3panel.png")
