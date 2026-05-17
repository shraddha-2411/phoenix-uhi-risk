"""F5: Dominant-driver classification per tract (H/E/V/mixed)."""
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt

from _common import (
    add_north_arrow,
    add_scale_bar,
    load_tracts,
    save_fig,
    style_axes,
)

tracts = load_tracts()

# ColorBrewer Set2 (colourblind-safe) palette for the four classes
DRIVER_COLORS = {
    "H": "#fc8d62",      # warm orange — heat
    "E": "#66c2a5",      # teal       — exposure
    "V": "#958dcb",      # blue-grey  — vulnerability
    "mixed": "#cccccc",  # neutral grey
    "none": "#ffffff",
}
tracts["color"] = tracts["dominant_driver"].map(DRIVER_COLORS).fillna("#ffffff")

fig, ax = plt.subplots(figsize=(10, 10))
tracts.plot(color=tracts["color"], ax=ax, edgecolor="white", linewidth=0.3)
style_axes(ax)
add_north_arrow(ax)
add_scale_bar(ax)

# Build a legend with class counts
counts = tracts["dominant_driver"].value_counts()
labels = {
    "H": f"H-led — hazard ({counts.get('H', 0)} tracts)",
    "E": f"E-led — exposure ({counts.get('E', 0)} tracts)",
    "V": f"V-led — vulnerability ({counts.get('V', 0)} tracts)",
    "mixed": f"Mixed ({counts.get('mixed', 0)} tracts)",
}
handles = [
    mpatches.Patch(color=DRIVER_COLORS[k], label=labels[k]) for k in ["H", "E", "V", "mixed"]
]
ax.legend(
    handles=handles,
    loc="lower left",
    fontsize=9,
    title="Dominant driver (Z ≥ 0.5σ)",
    framealpha=0.95,
)

ax.set_title(
    "Figure 5. Dominant-driver classification — per-tract argmax of Z-scored {H_idx, E_idx, V_idx}.",
    fontsize=11,
    loc="left",
    pad=12,
)
save_fig(fig, "F5_dominant_driver.png")
