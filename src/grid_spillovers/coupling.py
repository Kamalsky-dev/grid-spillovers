"""How often do neighbouring zones have the same price, in reality and in the model?

Equal prices mean the line between two zones is not full. This tells how realistic the border limits are.
Added after the policy runs, see docs/results.md. Run: python -m grid_spillovers.coupling
"""
import sys

import numpy as np
import pandas as pd

from .compare import IBERIA, observed_prices
from .inputs import DERIVED, ROOT, load_inputs
from .model import run

SCALES = (0.5, 0.75, 1.0, 1.5, 2.0)
SAME = 1.0  # EUR/MWh


def same_price(prices, pairs, same=SAME):
    """Share of hours in which the two prices differ by less than `same`."""
    out = {}
    for a, b in pairs:
        gap = (prices[a] - prices[b]).abs().dropna()
        out[f"{a}-{b}"] = (gap < same).mean()
    return pd.Series(out)


def simulate(scale):
    x = run("2022-01-01", "2022-12-31 23:00", {"cap": IBERIA}, {"limit_scale": scale}, workers=4)["cap"]
    x.to_pickle(DERIVED / f"coupling_{scale}.pkl")


def main():
    seen, limits = observed_prices(2022), load_inputs()["limits"]
    pairs = sorted({tuple(sorted(b.split("->"))) for b in limits if limits[b].max() > 0})
    pairs = [p for p in pairs if p[0] in seen and p[1] in seen]
    prices = {"observed": seen, **{f"limits_x{s:g}": pd.read_pickle(DERIVED / f"coupling_{s}.pkl") for s in SCALES}}
    table = pd.DataFrame({name: same_price(x, pairs) for name, x in prices.items()})
    # Switzerland and Serbia are not part of the common price auction, so their prices are almost never equal.
    joint = [p for p in pairs if not {"CH", "RS"} & set(p)]
    rows = [{"borders": label, "within_eur": same, **{n: same_price(x, some, same).mean() for n, x in prices.items()}}
            for label, some in (("all", pairs), ("without CH and RS", joint)) for same in (1, 5, 10, 20)]
    pd.DataFrame(rows).round(4).to_csv(ROOT / "results" / "coupling_tolerance.csv", index=False, lineterminator="\n")
    table.round(4).to_csv(ROOT / "results" / "coupling_2022.csv", index_label="border", lineterminator="\n")
    return table


if __name__ == "__main__":
    if len(sys.argv) > 1:
        simulate(float(sys.argv[1]))
    else:
        t = main()
        print(t.round(2).to_string())
        print("\nmean", t.mean().round(3).to_dict(), "\nmedian", t.median().round(3).to_dict())
        print("mean distance from observed", {c: round(float(np.abs(t[c] - t.observed).mean()), 3) for c in t if c != "observed"})
