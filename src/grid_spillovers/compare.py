"""Compare simulated with observed prices for one year.

Run: python -m grid_spillovers.compare 2021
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
    """One row per zone: correlation of daily means, mean error of monthly means, and the bias."""
    zones = [z for z in observed if z in simulated]
    s, o = simulated[zones], observed[zones]
    s = s.where(o.notna())
    day_s, day_o = s.resample("D").mean(), o.resample("D").mean()
    month_s, month_o = s.resample("MS").mean(), o.resample("MS").mean()
    return pd.DataFrame({"daily_correlation": day_s.corrwith(day_o),
                         "monthly_error": ((month_s - month_o).abs() / month_o.abs()).mean(),
                         "observed_mean": o.mean(), "simulated_mean": s.mean()})


def main(year):
    simulated = run(f"{year}-01-01 00:00", f"{year}-12-31 23:00", {"cap": IBERIA})["cap"]
    table = accuracy(simulated, observed_prices(year))
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    table.round(4).to_csv(out / f"accuracy_{year}.csv", index_label="zone", lineterminator="\n")
    simulated.to_parquet(ROOT / "data" / "derived" / f"simulated_{year}.parquet")
    print(table.round(2).to_string())
    print(f"\n{year}, {len(table)} zones: median daily correlation {table.daily_correlation.median():.3f}, "
          f"median monthly error {table.monthly_error.median():.1%}")


if __name__ == "__main__":
    main(int(sys.argv[1]))
