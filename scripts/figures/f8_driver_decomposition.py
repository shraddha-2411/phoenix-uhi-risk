"""F8: Driver decomposition along the Risk gradient.

Tracts ranked left-to-right by composite Risk; H_idx, E_idx, V_idx plotted as
three lines. Visual proof of the §3 finding that V is the discriminating
component in the top quintile while H and E plateau.
"""
import matplotlib.pyplot as plt
import pandas as pd

from _common import FIG_DIR, ROOT

DRIVER_COLOURS = {"H": "#FF7562", "E": "#6BD3D2", "V": "#AF80BA"}

df = pd.read_csv(ROOT / "output" / "tracts_risk.csv")
df = df.sort_values("Risk").reset_index(drop=True)
df["rank"] = df.index + 1
n = len(df)

# Smooth each component with a centred 20-tract rolling mean so the trends
# read at a glance without hiding the dispersion (raw points retained as
# faint dots beneath).
window = 20
smoothed = {
    "H": df["H_idx"].rolling(window, center=True, min_periods=1).mean(),
    "E": df["E_idx"].rolling(window, center=True, min_periods=1).mean(),
    "V": df["V_idx"].rolling(window, center=True, min_periods=1).mean(),
}

fig, ax = plt.subplots(figsize=(10, 6))

# Quintile boundaries -- vertical guides + top-quintile shading
quintile_breaks = [n // 5, 2 * n // 5, 3 * n // 5, 4 * n // 5]
for b in quintile_breaks:
    ax.axvline(b, color="#cccccc", linewidth=0.6, linestyle=":", zorder=0)
ax.axvspan(quintile_breaks[-1], n, color="#f4ece6", alpha=0.6, zorder=0)
ax.text(
    (quintile_breaks[-1] + n) / 2,
    1.02,
    "Top quintile (Q5)",
    ha="center",
    fontsize=9,
    color="#7a6a5e",
)

# Raw points (faint) + smoothed lines (bold) for each component
for key, col, ls in [
    ("H", "H_idx", "-"),
    ("E", "E_idx", "--"),
    ("V", "V_idx", ":"),
]:
    ax.scatter(
        df["rank"],
        df[col],
        s=4,
        color=DRIVER_COLOURS[key],
        alpha=0.18,
        zorder=1,
    )
    ax.plot(
        df["rank"],
        smoothed[key],
        color=DRIVER_COLOURS[key],
        linewidth=2.2,
        linestyle=ls,
        label=f"{col}",
        zorder=3,
    )

ax.set_xlabel("Tract rank by composite Risk (low → high)", fontsize=10)
ax.set_ylabel("Component value (min-max normalised, [0, 1])", fontsize=10)
ax.set_xlim(1, n)
ax.set_ylim(-0.02, 1.05)
ax.legend(loc="upper left", fontsize=10, frameon=False)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# Cross-check against §3 prose: top-quintile mean values should match
# H_idx 0.68, E_idx 0.67, V_idx 0.45.
top_q = df.iloc[quintile_breaks[-1]:]
print(
    f"Top-quintile means (n={len(top_q)}): "
    f"H_idx={top_q['H_idx'].mean():.2f}, "
    f"E_idx={top_q['E_idx'].mean():.2f}, "
    f"V_idx={top_q['V_idx'].mean():.2f}"
)

# Bypass _common.save_fig here: that helper uses bbox_inches="tight" which
# strips margin around the axes; we want a generous outer padding so the
# figure breathes on the report page.
out = FIG_DIR / "F8_driver_decomposition.png"
fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.25, facecolor="white")
plt.close(fig)
print(f"Wrote {out}")
