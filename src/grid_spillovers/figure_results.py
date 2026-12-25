"""Figures: map of the share of the true effect that is found, and the effect of leaving out neighbours.

Run after estimate.py: python -m grid_spillovers.figure_results
"""
import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.patheffects as effects
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch
from shapely.geometry import box

from .inputs import RAW, ROOT, bus_area
from .policy import PAIR, country

INK, MUTED, GRID, LAND = "#191919", "#666666", "#e4e4e4", "#ececec"
BLUE, ORANGE = "#257de0", "#f47230"
STEPS = [(0.0, "#9dc8f7", "under 25%"), (0.25, "#6aabf1", "25 to 50%"), (0.5, "#338ced", "50 to 75%"),
         (0.75, "#1b64be", "75 to 90%"), (0.9, "#0e3d7e", "over 90%")]
NAMES = {"AL": "Albania", "AT": "Austria", "BA": "Bosnia and Herzegovina", "BE": "Belgium", "BG": "Bulgaria",
         "CH": "Switzerland", "CZ": "Czechia", "DE_LU": "Germany and Luxembourg", "DK": "Denmark", "EE": "Estonia",
         "ES": "Spain", "FI": "Finland", "FR": "France", "GB": "Great Britain", "GR": "Greece", "HR": "Croatia",
         "HU": "Hungary", "IE_SEM": "Ireland (whole island)", "IT": "Italy", "LT": "Lithuania", "LV": "Latvia",
         "ME": "Montenegro", "MK": "North Macedonia", "NL": "Netherlands", "NO": "Norway", "PL": "Poland",
         "PT": "Portugal", "RO": "Romania", "RS": "Serbia", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia",
         "XK": "Kosovo", PAIR: "Spain and Portugal"}
MOVE = {"NO": (-250, -480), "SE": (-60, -330), "FI": (0, -180), "HR": (180, 78), "GB": (45, -130), "FR": (20, 20),
        "GR": (15, 25), "IT": (-60, 130), "DK": (-60, 0), "PT": (22, 0), "MK": (0, 0), "NL": (15, 0)}  # km


def shapes():
    x = gpd.read_file(RAW / "backcast" / "backcast-2022" / "regions.geojson")
    x["country"] = x.name.map(bus_area()).map(country)
    x = x.dissolve("country").to_crs(3035)
    return x.clip(box(2.5e6, 1.35e6, 6.0e6, 5.4e6))


def style():
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK})


def share_map(share, path):
    style()
    x = shapes()
    color = {c: [s[1] for s in STEPS if v >= s[0]][-1] for c, v in share.items()}
    fig, ax = plt.subplots(figsize=(8.2, 9.3))
    x.plot(ax=ax, color=[color.get(c, LAND) for c in x.index], edgecolor="white", linewidth=0.9)
    for c, v in share.items():
        biggest = max(getattr(x.geometry[c], "geoms", [x.geometry[c]]), key=lambda g: g.area)
        p, (dx, dy) = biggest.representative_point(), MOVE.get(c, (0, 0))
        small = biggest.area < 6e10 or c in ("PT", "HR")
        text = ax.text(p.x + dx * 1e3, p.y + dy * 1e3, f"{v:.0%}", ha="center", va="center", fontsize=8.5 if small else 11,
                       fontweight="semibold", color="white" if v >= 0.5 else INK)
        if v >= 0.5:
            text.set_path_effects([effects.withStroke(linewidth=1.6, foreground=color[c])])
    ax.set_axis_off()
    ax.set_xlim(2.55e6, 5.85e6)
    ax.set_ylim(1.38e6, 5.32e6)
    fig.suptitle("How much of a policy's true effect is left\nwhen the neighbours are left out?", x=0.03, y=0.985, ha="left",
                 fontsize=16, fontweight="semibold", linespacing=1.15)
    fig.text(0.03, 0.918, "Gas price cap in one country at a time, compared with a\nsynthetic control without direct neighbours. Simulated\n"
             "European power market, border limits as planned.", color=MUTED, va="top", linespacing=1.4)
    keys = [Patch(color=s[1], label=s[2]) for s in STEPS] + [Patch(color=LAND, label="no or very small effect")]
    ax.legend(handles=keys, loc="upper left", bbox_to_anchor=(0.01, 0.90), frameon=False, fontsize=9.5, handlelength=1.2,
              title="Share left after the spillover", alignment="left", title_fontproperties={"weight": "semibold", "size": 9.5})
    fig.text(0.03, 0.015, "Simulated by grid-spillovers. Shapes: PyPSA-Eur. Each country is a separate experiment.", color=MUTED, fontsize=8.5)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.90, bottom=0.03)
    fig.savefig(path, dpi=160, facecolor="white")


def dots(table, path):
    style()
    t = table.sort_values("E4")
    fig, ax = plt.subplots(figsize=(8.2, 9.0))
    y = range(len(t))
    ax.hlines(y, t.E3, t.E4, color="#cfcfcf", lw=2, zorder=1)
    ax.scatter(t.E3, y, s=62, color=ORANGE, edgecolor="white", linewidth=1.5, zorder=2, label="All countries in the comparison")
    ax.scatter(t.E4, y, s=62, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3, label="Direct neighbours left out")
    ax.set_yticks(list(y), [NAMES[c] for c in t.index])
    ax.set_xlim(-0.03, 1.03)
    ax.set_ylim(-0.7, len(t) - 0.4)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0%", "25%", "50%", "75%", "100%"])
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.tick_params(axis="x", colors=MUTED)
    fig.suptitle("Leaving out the neighbours usually helps, but rarely solves it", x=0.02, y=0.985, ha="left", fontsize=15, fontweight="semibold")
    fig.text(0.02, 0.938, "Share of the policy's true price effect left after the spillover, synthetic control", color=MUTED)
    fig.legend(loc="upper left", bbox_to_anchor=(0.01, 0.932), ncols=2, frameon=False, handletextpad=0.3)
    fig.text(0.02, 0.012, "Simulated by grid-spillovers, border limits as planned. Gas price cap in one country at a time.", color=MUTED, fontsize=8.5)
    fig.tight_layout(rect=(0.005, 0.025, 0.995, 0.925))
    fig.savefig(path, dpi=160, facecolor="white")


def grid_strength(out, path):
    """Median share left for five sizes of the border limits."""
    style()
    scale = {"limits_x0.5": 0.5, "limits_x0.75": 0.75, "main": 1.0, "limits_x1.5": 1.5, "limits_x2": 2.0}
    t = out[out.scenario.isin(scale) & out.used & (out.country != PAIR) & out.method.isin(["E3", "E4"])]
    t = t.assign(size=t.scenario.map(scale)).groupby(["size", "method"]).share.median().unstack()
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    ax.axvspan(0.5, 0.75, color="#f0f0f0", lw=0)
    ax.text(0.625, 0.04, "closest to\nreal prices", ha="center", va="bottom", color=MUTED, fontsize=9.5)
    for m, color, name in (("E4", BLUE, "Neighbours left out"), ("E3", ORANGE, "All countries")):
        ax.plot(t.index, t[m], color=color, lw=2, marker="o", ms=8, mec="white", mew=1.5, label=name)
    for x, v in t.E4.items():
        ax.annotate(f"{v:.0%}", (x, v), xytext=(0, 10), textcoords="offset points", ha="center", fontweight="semibold")
    ax.set_xticks(list(t.index), ["half", "three\nquarters", "as\nplanned", "1.5 times", "double"])
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_ylim(0, 1.08)
    ax.set_xlim(0.42, 2.08)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, colors=MUTED)
    ax.set_xlabel("Border limits", color=MUTED)
    fig.suptitle("The stronger the grid, the less a comparison finds", x=0.02, y=0.98, ha="left", fontsize=15, fontweight="semibold")
    fig.text(0.02, 0.885, "Share of the true effect left after the spillover, median country, synthetic control", color=MUTED)
    fig.legend(loc="upper left", bbox_to_anchor=(0.01, 0.875), ncols=2, frameon=False)
    fig.tight_layout(rect=(0.005, 0.0, 0.995, 0.83))
    fig.savefig(path, dpi=160, facecolor="white")


def main(out=None):
    out = pd.read_csv(ROOT / "results" / "estimates.csv") if out is None else out
    m = out[(out.scenario == "main") & out.used & (out.country != PAIR)].pivot(index="country", columns="method", values="share")
    folder = ROOT / "docs" / "figures"
    share_map(m.E4, folder / "map.png")
    dots(m, folder / "neighbours.png")
    grid_strength(out, folder / "grid_strength.png")


if __name__ == "__main__":
    main()
