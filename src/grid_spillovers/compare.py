"""Compare simulated with observed prices for one year.

Run: python -m grid_spillovers.compare 2021
     python -m grid_spillovers.compare 2022 first   (the model as first tested, see docs/model_check.md)
"""
import sys

import pandas as pd

from .inputs import ROOT, backcast, bus_area
from .model import run

IBERIA = {"areas": ["ES", "PT"], "kind": "cap"}


def observed_prices(year):
    x = backcast("prices", year)["observed"].astype("float64").drop(columns=["LUG1", "GBNI"], errors="ignore")
    return x.rename(columns=bus_area())


def accuracy(simulated, observed):
    """One row per zone. The first two columns are the planned test.

    The within-month correlation leaves out the common trend of prices over the year.
    """
    zones = [z for z in observed if z in simulated]
    s, o = simulated[zones], observed[zones]
    s = s.where(o.notna())
    day_s, day_o = s.resample("D").mean(), o.resample("D").mean()
    month_s, month_o = s.resample("MS").mean(), o.resample("MS").mean()
    month = day_s.index.to_period("M")
    within = [x - x.groupby(month).transform("mean") for x in (day_s, day_o)]
    return pd.DataFrame({"daily_correlation": day_s.corrwith(day_o),
                         "monthly_error": ((month_s - month_o).abs() / month_o.abs()).mean(),
                         "within_month_correlation": within[0].corrwith(within[1]),
                         "observed_mean": o.mean(), "simulated_mean": s.mean()})


def main(year, first=False):
    simulated = run(f"{year}-01-01 00:00", f"{year}-12-31 23:00", {"cap": IBERIA}, {"free_oil": first})["cap"]
    table = accuracy(simulated, observed_prices(year))
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    name = f"{year}_first_test" if first else str(year)
    table.round(4).to_csv(out / f"accuracy_{name}.csv", index_label="zone", lineterminator="\n")
    simulated.to_parquet(ROOT / "data" / "derived" / f"simulated_{name}.parquet")
    print(table.round(2).to_string())
    print(f"\n{year}, {len(table)} zones: median daily correlation {table.daily_correlation.median():.3f}, "
          f"median monthly error {table.monthly_error.median():.1%}, "
          f"median within-month correlation {table.within_month_correlation.median():.3f}")


if __name__ == "__main__":
    main(int(sys.argv[1]), first=sys.argv[2:] == ["first"])
