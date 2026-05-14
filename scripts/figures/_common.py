"""Shared helpers for A2 figure generation."""
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent.parent
FIG_DIR = ROOT / "output" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

UTM_12N = "EPSG:32612"


def load_tracts() -> gpd.GeoDataFrame:
    """Load the 387 risk-classified Phoenix tracts in UTM 12N."""
    return gpd.read_file(ROOT / "output" / "tracts_risk.geojson").to_crs(UTM_12N)


def load_phoenix_boundary() -> gpd.GeoDataFrame:
    """Load the Phoenix Place polygon in UTM 12N."""
    places = gpd.read_file(
        ROOT / "data" / "raw" / "phoenix_boundary" / "tl_2024_04_place.shp"
    )
    phx = places[places["NAME"] == "Phoenix"]
    return phx.to_crs(UTM_12N)


def add_north_arrow(ax, x: float = 0.95, y: float = 0.95) -> None:
    ax.annotate(
        "N",
        xy=(x, y),
        xytext=(x, y - 0.08),
        arrowprops=dict(arrowstyle="->", color="black", lw=1.5),
        xycoords=ax.transAxes,
        ha="center",
        fontsize=12,
        fontweight="bold",
    )


def add_scale_bar(ax, length_km: int = 10) -> None:
    """Simple scale bar in metres (UTM 12N axes)."""
    xmin, xmax = ax.get_xlim()
    ymin, ymax = ax.get_ylim()
    span_x = xmax - xmin
    span_y = ymax - ymin
    bar_x = xmin + 0.05 * span_x
    bar_y = ymin + 0.05 * span_y
    bar_len = length_km * 1000
    ax.add_patch(
        Rectangle(
            (bar_x, bar_y),
            bar_len,
            span_y * 0.005,
            facecolor="black",
            edgecolor="black",
        )
    )
    ax.text(
        bar_x + bar_len / 2,
        bar_y + span_y * 0.012,
        f"{length_km} km",
        ha="center",
        fontsize=9,
    )


def style_axes(ax) -> None:
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)


def save_fig(fig, name: str) -> None:
    out = FIG_DIR / name
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Wrote {out}")
