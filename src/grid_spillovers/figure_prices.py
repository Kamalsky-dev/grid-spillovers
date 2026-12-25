"""Figure: simulated and observed monthly prices in six zones.

Run after compare.py for 2021 and 2022: python -m grid_spillovers.figure_prices
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .compare import observed_prices
from .inputs import DERIVED, ROOT

PANELS = {"DE_LU": "Germany and Luxembourg", "FR": "France", "ES": "Spain",
          "IT_NORD": "Northern Italy", "PL": "Poland", "NO_4": "Northern Norway"}
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"


def main():
    simulated = pd.concat([pd.read_parquet(DERIVED / f"simulated_{y}.parquet") for y in (2021, 2022)]).resample("MS").mean()
    observed = pd.concat([observed_prices(y) for y in (2021, 2022)]).resample("MS").mean()
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK})
    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.2), sharex=True, sharey=True)
    for ax, (zone, name) in zip(axes.flat, PANELS.items()):
        ax.axvspan(pd.Timestamp("2021-12-15"), pd.Timestamp("2022-12-15"), color="#f4f4f4", lw=0)
        ax.plot(observed.index, observed[zone], color=BLUE, lw=2, label="Observed")
        ax.plot(simulated.index, simulated[zone], color=ORANGE, lw=2, ls=(0, (4, 1.5)), label="Simulated")
        ax.set_title(name, loc="left", fontsize=11, fontweight="semibold")
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(length=0, colors=MUTED)
        ax.set_ylim(0, 580)
        ax.set_xlim(pd.Timestamp("2020-12-20"), pd.Timestamp("2022-12-15"))
        ax.set_xticks([pd.Timestamp(d) for d in ("2021-01-01", "2021-07-01", "2022-01-01", "2022-07-01")],
                      ["Jan 21", "Jul 21", "Jan 22", "Jul 22"])
    axes[0, 0].text(pd.Timestamp("2022-01-01"), 545, "test year", color=MUTED, fontsize=9)
    fig.suptitle("The model follows most prices, underrates the 2022 peak and fails in northern Norway",
                 x=0.012, y=0.985, ha="left", fontsize=14, fontweight="semibold")
    fig.text(0.012, 0.912, "Monthly mean day-ahead price, EUR/MWh", color=MUTED)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper right", bbox_to_anchor=(0.995, 0.945), ncols=2, frameon=False)
    fig.text(0.012, 0.012, "Observed: ENTSO-E Transparency Platform, prepared by PyPSA-Eur Backcast. Simulated: this project.", color=MUTED, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.03, 1, 0.91), h_pad=1.6)
    fig.savefig(ROOT / "docs" / "figures" / "prices.png", dpi=160, facecolor="white")


if __name__ == "__main__":
    main()
