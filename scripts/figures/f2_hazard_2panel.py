"""F2: 2-panel hazard context — (a) MODIS night LST = H_idx (used in Risk),
(b) VIIRS DNB radiance (acquired and shown for context, NOT included in H_idx).

DNB was excluded from H_idx on principled grounds: it peaks over non-residential
locations (Sky Harbor airport, downtown commercial corridors, freeway interchanges)
where the heat-vulnerable residential receptor is not present, and it is physically
incommensurable with LST when combined via max() of normalised ranks. The DNB panel
remains in this figure to make the spatial distribution visible to the reader; see
methodology section 2.2 and discussion section 4 for the principled-exclusion
argument and the unmodelled-spillover limitation.
"""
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

# Panel a -- H_idx (MODIS night LST mean, deg C). This IS the hazard input to Risk.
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
    "(a) H_idx hazard input — MODIS night LST mean,\n1 May–30 Sep 2023",
    loc="left",
    fontsize=10,
)

# Panel b -- VIIRS DNB context (NOT in H_idx). Shown to make waste-heat
# concentration visible alongside LST; see methodology for the exclusion.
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
    "(b) Anthropogenic-heat context — VIIRS DNB Black Marble,\n1 May–30 Sep 2023 (NOT included in H_idx)",
    loc="left",
    fontsize=10,
)

fig.suptitle(
    "Figure 2. Hazard layer (a) and anthropogenic-heat context (b).",
    fontsize=12,
    x=0.02,
    ha="left",
    y=0.98,
)
fig.tight_layout(rect=[0, 0, 1, 0.95])
save_fig(fig, "F2_hazard_2panel.png")
