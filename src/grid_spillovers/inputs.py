"""Turn the downloaded files into the inputs of the market model.

Run: python -m grid_spillovers.inputs   (writes data/derived/inputs.pkl)
The rules are explained in docs/plan.md, section "Additions of 25 December 2026".
"""
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW, DERIVED = ROOT / "data" / "raw", ROOT / "data" / "derived"
START, END = "2021-01-01 00:00", "2023-06-30 23:00"
YEARS = (2021, 2022, 2023)

THERMAL = {"gas": 6, "coal": 4, "lignite": 3, "oil": 2}  # fuel: number of efficiency classes
FLEXIBLE = [*THERMAL, "hydro", "PHS"]
PUMP_EFFICIENCY = 0.75
PUMP_HOURS = 8  # assumed storage, in hours at full power
# Only on borders inside this region does the source fill unpublished limits with observed exchanges.
CORE = {"AT", "BE", "CZ", "DE_LU", "FR", "HR", "HU", "NL", "PL", "RO", "SI", "SK"}
MWH_PER_MMBTU, MWH_PER_BARREL, MWH_PER_TONNE_COAL = 0.293071, 1.6998, 6.978  # coal: 6,000 kcal/kg

# Efficiency by construction year: at year0, gain per year, year0, best. From PyPSA-Eur.
EFFICIENCY = {"CCGT": (0.40, 0.004, 1980, 0.60), "OCGT": (0.28, 0.003, 1970, 0.41),
              "coal": (0.28, 0.003, 1960, 0.44), "lignite": (0.25, 0.003, 1960, 0.42),
              "oil": (0.28, 0.002, 1960, 0.38)}


def backcast(name, year):
    return pd.read_parquet(RAW / "backcast" / f"backcast-{year}" / f"{name}.parquet")


def bus_area():
    f = RAW / "backcast" / "backcast-2022" / "area_to_bus.csv"
    return pd.read_csv(f).set_index("bus").entsoe_area


def by_year(function):
    """Apply a function to every year and join the results on the study period."""
    return pd.concat([function(y) for y in YEARS]).astype("float64").loc[START:END]


def gap_length(missing):
    """Length of the gap each missing hour belongs to (0 where nothing is missing)."""
    run = (missing != missing.shift()).cumsum()
    return missing.groupby(run).transform("sum")


def generation():
    """Observed output by area and carrier; long gaps take the value simulated by the source project."""
    both = by_year(lambda y: backcast("generation", y))
    seen, simulated = both["entsoe"], both["model"].drop(columns="load shedding", level=1)
    never = [a for a in simulated.columns.unique(0) if a not in seen.columns.unique(0)]
    seen = pd.concat([seen, simulated[never] * np.nan], axis=1)
    out, share = {}, {}
    for key in seen.columns:
        x = seen[key]
        if key[1] == "PHS":  # missing while pumping
            out[key] = x.fillna(0)
            continue
        long = gap_length(x.isna()) > 24
        x = x.interpolate(limit_area="inside").mask(long)
        out[key] = x.fillna(simulated[key] if key in simulated else 0).fillna(0).clip(lower=0)
        share[key] = long.mean()
    return pd.DataFrame(out), pd.Series(share)


def demand(area):
    def one(y):
        x = backcast("load", y)["load"]
        return x.T.groupby(area.reindex(x.columns)).sum().T
    return by_year(one)


def exchanges():
    """Scheduled exchange per border (positive in the direction of the name) and hourly limits."""
    schedule = by_year(lambda y: backcast("flows", y)["scheduled"])
    limits = by_year(lambda y: backcast("flows", y)["ntc"]).fillna(0)
    p99 = {y: backcast("flows", y)["scheduled"].astype("float64") for y in YEARS}
    month = limits.index.to_period("M")
    replaced = {}
    for border in schedule.columns:
        a, b = border.split("->")
        back = f"{b}->{a}"
        if border not in limits or back not in limits or not {a, b} <= CORE:
            continue
        for m in month.unique():
            t = month == m
            up, down, x = limits.loc[t, border], limits.loc[t, back], schedule.loc[t, border]
            top = x.abs().max()
            # Such limits are the month's largest exchange, the same both ways.
            if up.nunique() == 1 and (up == down).all() and top > 0 and abs(up.iloc[0] - top) <= max(1, 0.001 * top):
                s = p99[m.year][border].dropna()
                limits.loc[t, border] = np.percentile(s.clip(lower=0), 99)
                limits.loc[t, back] = np.percentile((-s).clip(lower=0), 99)
                replaced[(border, str(m))] = top
    return schedule, limits, pd.Series(replaced, dtype=float)


def net_import(schedule, areas):
    out = pd.DataFrame(0.0, schedule.index, areas)
    for border in schedule:
        a, b = border.split("->")
        out[a] -= schedule[border].fillna(0)
        out[b] += schedule[border].fillna(0)
    return out


def unreported(load, output, imports):
    """Output missing from the statistics: mean of the balance gap per month and hour of the day.

    Pumping is not in the data, so its energy is estimated from turbine output and added back.
    """
    turbine = output.xs("PHS", axis=1, level=1).reindex(columns=load.columns, fill_value=0.0)
    total = output.T.groupby(level=0).sum().T.reindex(columns=load.columns, fill_value=0.0)
    gap = load - total - imports[load.columns]
    month = load.index.to_period("M")
    pumping = turbine.groupby(month).transform("mean") / PUMP_EFFICIENCY
    return gap.groupby([month, load.index.hour]).transform("mean") + pumping


def plants(area):
    """Plants running in 2022, their model area and an efficiency."""
    import geopandas as gpd

    names = {"Austria": "AT", "Belgium": "BE", "Bosnia and Herzegovina": "BA", "Bulgaria": "BG", "Croatia": "HR",
             "Czechia": "CZ", "Estonia": "EE", "Finland": "FI", "France": "FR", "Germany": "DE_LU",
             "Luxembourg": "DE_LU", "Greece": "GR", "Hungary": "HU", "Ireland": "IE_SEM", "Kosovo": "XK",
             "Latvia": "LV", "Lithuania": "LT", "Montenegro": "ME", "Netherlands": "NL", "North Macedonia": "MK",
             "Poland": "PL", "Portugal": "PT", "Romania": "RO", "Serbia": "RS", "Slovakia": "SK", "Slovenia": "SI",
             "Spain": "ES", "Switzerland": "CH", "Albania": "AL"}
    split = {"Italy": "IT", "Sweden": "SE", "Norway": "NO", "Denmark": "DK", "United Kingdom": "GB"}
    p = pd.read_csv(RAW / "powerplants.csv", low_memory=False)
    p = p[(p.DateIn.isna() | (p.DateIn <= 2022)) & ~(p.DateOut < 2022)]
    p = p[p.Fueltype.isin(["Natural Gas", "Hard Coal", "Lignite", "Oil"]) | (p.Technology == "Pumped Storage")].copy()
    p["fuel"] = p.Fueltype.map({"Natural Gas": "gas", "Hard Coal": "coal", "Lignite": "lignite", "Oil": "oil"}).fillna("PHS")
    p["area"] = p.Country.map(names)
    shapes = gpd.read_file(RAW / "backcast" / "backcast-2022" / "regions.geojson").to_crs(3035)
    shapes["zone"] = shapes.name.map(area)
    for country, prefix in split.items():
        here = p.Country == country
        points = gpd.GeoDataFrame(geometry=gpd.points_from_xy(p.lon[here], p.lat[here], crs=4326), index=p.index[here])
        zones = shapes[shapes.name.str.startswith(prefix)]
        found = points.to_crs(3035).sjoin_nearest(zones[["zone", "geometry"]])
        p.loc[here, "area"] = found[~found.index.duplicated()].zone
    kind = p.fuel.where(p.fuel != "gas", np.where(p.Technology == "CCGT", "CCGT", "OCGT"))
    year = p.DateIn.fillna(p.groupby("fuel").DateIn.transform("median"))
    rule = pd.DataFrame(EFFICIENCY, index=["at", "gain", "year0", "best"]).T.reindex(kind).set_index(p.index)
    estimate = (rule["at"] + rule.gain * (year - rule.year0)).clip(rule["at"], rule.best)
    p["eta"] = p.Efficiency.where(p.Efficiency.between(0.2, 0.62), estimate)
    return p.dropna(subset=["area"])[["area", "fuel", "Capacity", "eta"]]


def efficiency_classes(p, output):
    """Split each area's plants of one fuel into classes of equal capacity, best first."""
    rows = []
    for area in output.columns.unique(0):
        for fuel, n in THERMAL.items():
            x = p[(p.area == area) & (p.fuel == fuel)].sort_values("eta", ascending=False)
            reported = output[(area, fuel)].max() if (area, fuel) in output else 0
            if x.Capacity.sum() == 0:
                x = p[p.fuel == fuel].sort_values("eta", ascending=False).assign(Capacity=lambda d: d.Capacity * 1e-9)
            size = max(x.Capacity.sum(), reported)
            if size < 1:
                continue
            middle = (x.Capacity.cumsum() - x.Capacity / 2) / x.Capacity.sum()
            for k in range(n):
                part = x[(middle >= k / n) & (middle < (k + 1) / n)]
                eta = np.average(part.eta, weights=part.Capacity) if len(part) else np.interp((k + 0.5) / n, middle, x.eta)
                rows.append((area, fuel, k, size / n, eta))
    return pd.DataFrame(rows, columns=["area", "fuel", "class", "mw", "eta"])


def fuel_costs():
    """Monthly prices in EUR per MWh of fuel, and EUR per tonne of CO2."""
    x = pd.read_excel(RAW / "CMO-Historical-Data-Monthly.xlsx", sheet_name="Monthly Prices", header=4)
    x = x.set_index(x.columns[0]).loc["2021M01":"2023M06"]
    x.index = pd.PeriodIndex(x.index.str.replace("M", "-"), freq="M")
    usd = pd.read_csv(ROOT / "data" / "ecb_usd_per_eur.csv").set_index("month").usd_per_eur
    usd.index = pd.PeriodIndex(usd.index, freq="M")
    co2 = pd.DataFrame(json.loads((RAW / "co2_prices.json").read_text()))
    co2 = co2.set_index(pd.to_datetime(co2.date).dt.tz_localize(None).dt.to_period("M")).price
    technology = technology_data()
    return pd.DataFrame({
        "gas": x["Natural gas, Europe"].astype(float) / usd / MWH_PER_MMBTU,
        "coal": x["Coal, South African **"].astype(float) / usd / MWH_PER_TONNE_COAL,
        "oil": x["Crude oil, Brent"].astype(float) / usd / MWH_PER_BARREL,
        "lignite": technology["lignite", "fuel"],
        "co2": co2.groupby(level=0).mean().reindex(x.index)})


def technology_data():
    x = pd.read_csv(RAW / "costs_2025.csv").set_index(["technology", "parameter"]).value
    return x[~x.index.duplicated()]


def build():
    area = bus_area()
    load = demand(area)
    output, filled = generation()
    schedule, limits, replaced = exchanges()
    areas = [a for a in load.columns if a in output.columns.unique(0)]
    load = load[areas]
    limits = limits[[c for c in limits if set(c.split("->")) <= set(areas) and limits[c].max() > 0]]
    extra = unreported(load, output, net_import(schedule, areas))
    fixed = output[[c for c in output if c[1] not in FLEXIBLE]].T.groupby(level=0).sum().T.reindex(columns=areas, fill_value=0.0)
    p = plants(area)
    month = load.index.to_period("M")
    thermal = output[[c for c in output if c[1] in THERMAL]]
    turbine = output.xs("PHS", axis=1, level=1).max()
    pumped = pd.DataFrame({"seen": turbine, "listed": p[p.fuel == "PHS"].groupby("area").Capacity.sum()}).fillna(0)
    few = (output.xs("PHS", axis=1, level=1) > 0).mean().reindex(pumped.index).fillna(0) < 0.02
    technology = technology_data()
    return {
        "areas": areas, "load": load, "must_run": fixed + extra, "extra": extra, "output": output, "filled": filled,
        "limits": limits, "schedule": schedule, "replaced": replaced,
        "classes": efficiency_classes(p, output),
        "month_low": thermal.groupby(month).min(), "month_high": thermal.groupby(month).max(),
        "hydro": output.xs("hydro", axis=1, level=1),
        "pumped_mw": pumped.seen.where(~few, pumped.listed)[lambda s: s > 1].reindex([a for a in areas]).dropna(),
        "fuel": fuel_costs(),
        "co2_factor": {f: technology[f, "CO2 intensity"] for f in THERMAL},
        "other_cost": {"gas": technology["CCGT", "VOM"], **{f: technology[f, "VOM"] for f in ("coal", "lignite", "oil")}},
    }


def load_inputs():
    with open(DERIVED / "inputs.pkl", "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    DERIVED.mkdir(parents=True, exist_ok=True)
    data = build()
    with open(DERIVED / "inputs.pkl", "wb") as f:
        pickle.dump(data, f)
    print(f"{len(data['areas'])} zones, {len(data['load'])} hours, {data['limits'].shape[1]} border directions, "
          f"{len(data['classes'])} plant classes")
