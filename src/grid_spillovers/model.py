"""The market model: the cheapest way to meet demand in every zone and hour of one week.

A linear program solved with HiGHS. The price of a zone and hour is the cost of supplying
one more MWh there (the dual value of its balance equation).
"""
from concurrent.futures import ProcessPoolExecutor

import highspy
import numpy as np
import pandas as pd

from .inputs import PUMP_EFFICIENCY, PUMP_HOURS, load_inputs

SHORTAGE_COST = 4000.0  # EUR/MWh, the European price limit in 2022
FLOW_COST = 0.1  # EUR/MWh, avoids pointless loops
PRICE_BELOW = (1.0, 0.9, 0.8, 0.65, 0.5, 0.3)  # steps of the demand curve, relative to the reference price
PRICE_ABOVE = (1.0, 1.1, 1.25, 1.5, 2.0)
CAP_START = pd.Timestamp("2022-06-15")


def cap_price(hours):
    """Gas price limit of the Iberian rule in EUR/MWh; infinite before it starts."""
    steps = [(CAP_START, 40.0)] + [(pd.Timestamp("2022-12-14") + pd.DateOffset(months=k), 45.0 + 5 * k) for k in range(12)]
    out = np.full(len(hours), np.inf)
    for start, price in steps:
        out[hours >= start] = price
    return out


def plant_cost(d, hours, policy=None):
    """Cost in EUR/MWh for every plant class (rows) and hour (columns).

    policy: {"areas": [...], "kind": "cap"} or {"areas": [...], "kind": "subsidy", "share": 0.2}
    """
    c = d["classes"]
    month = hours.to_period("M")
    fuel = {f: d["fuel"][f].reindex(month).to_numpy() for f in ("gas", "coal", "lignite", "oil", "co2")}
    out = np.empty((len(c), len(hours)))
    for i, (area, name, eta) in enumerate(zip(c.area, c.fuel, c.eta)):
        price = fuel[name]
        if policy and name == "gas" and area in policy["areas"]:
            if policy["kind"] == "cap":
                price = np.minimum(price, cap_price(hours))
            else:
                price = np.where(hours >= CAP_START, price * (1 - policy["share"]), price)
        out[i] = (price + fuel["co2"] * d["co2_factor"][name]) / eta + d["other_cost"][name]
    return out


class Week:
    """The linear program of one week. Columns are blocks of one variable per hour."""

    def __init__(self, d, hours, limit_scale=1.0, fixed_hydro=False, free_oil=False, elastic=None):
        self.d, self.hours, self.T = d, hours, len(hours)
        T, areas = self.T, d["areas"]
        month = hours.to_period("M")
        row = {a: k for k, a in enumerate(areas)}
        self.low, self.up, self.cost, self.names = [], [], [], []
        self.entries = []  # (row numbers, column numbers, value)
        rows = len(areas) * T
        self.rhs_low = (d["load"].loc[hours] - d["must_run"].loc[hours]).to_numpy().T.ravel()
        self.rhs_up = self.rhs_low.copy()
        t = np.arange(T)

        def block(name, low, up, cost, area=None, sign=1.0):
            start = len(self.names) * T
            self.names.append(name)
            for store, v in ((self.low, low), (self.up, up), (self.cost, cost)):
                store.append(np.broadcast_to(np.asarray(v, float), T))
            if area is not None:
                self.entries.append((row[area] * T + t, start + t, sign))
            return start + t

        # Power plants. Coal, lignite and oil: at most the month's highest observed output (outages, fuel
        # shortage, plants kept in reserve). free_oil=True is the model as first tested, without this for oil.
        limited = ("coal", "lignite") if free_oil else ("coal", "lignite", "oil")
        # All fuels: at least the month's lowest observed output (heat supply and similar duties).
        cost, c = plant_cost(d, hours), d["classes"]
        for (area, fuel), group in c.groupby(["area", "fuel"], sort=False):
            total = group.mw.sum()
            seen = (area, fuel) in d["month_high"]
            high = d["month_high"][area, fuel].reindex(month).to_numpy() if seen else np.zeros(T)
            least = d["month_low"][area, fuel].reindex(month).to_numpy() if seen else np.zeros(T)
            share = np.minimum(1, high / total) if fuel in limited else np.ones(T)
            for i in group.index:
                size = c.mw[i] * share
                low = np.minimum(size, least)
                least = least - low
                block(("plant", i), low, size, cost[i], area)

        # Reservoir hydro: the observed energy of the week, at most the highest observed output.
        for area in d["hydro"]:
            x = d["hydro"][area]
            if x.max() < 1 or area not in row:
                continue
            seen = x.loc[hours].to_numpy()
            if fixed_hydro:
                block(("hydro", area), seen, seen, 0, area)
                continue
            col = block(("hydro", area), 0, x.max(), 0, area)
            self.entries.append((np.full(T, rows), col, 1.0))
            self.rhs_low, self.rhs_up = np.append(self.rhs_low, -np.inf), np.append(self.rhs_up, seen.sum())
            rows += 1

        # Pumped hydro: ends the week as full as it began.
        for area, mw in d["pumped_mw"].items():
            out = block(("turbine", area), 0, mw, 0, area)
            pump = block(("pump", area), 0, mw, 0, area, -1.0)
            level = block(("level", area), 0, mw * PUMP_HOURS, 0)
            r = rows + t
            self.entries += [(r, level, 1.0), (r, np.roll(level, 1), -1.0), (r, pump, -PUMP_EFFICIENCY), (r, out, 1.0)]
            self.rhs_low, self.rhs_up = np.append(self.rhs_low, np.zeros(T)), np.append(self.rhs_up, np.zeros(T))
            rows += T

        # Extra check only: demand that reacts to the price. elastic = (elasticity, reference prices).
        # Each step is a small amount of demand that is bought or given up at its own price.
        if elastic:
            strength, reference = elastic
            for area in areas:
                q = d["load"][area].loc[hours].to_numpy()
                p0 = np.maximum(reference[area].to_numpy(), 10.0)
                for side in (PRICE_BELOW, PRICE_ABOVE):
                    for near, far in zip(side[:-1], side[1:]):
                        amount = q * abs(far ** -strength - near ** -strength)
                        value = p0 * np.sqrt(near * far)
                        if far < near:
                            block(("more", area, far), 0, amount, -value, area, -1.0)
                        else:
                            block(("less", area, far), 0, amount, value, area)

        for area in areas:
            block(("shortage", area), 0, np.inf, SHORTAGE_COST, area)
            block(("surplus", area), 0, np.inf, 0, area, -1.0)
        for border in d["limits"]:
            a, b = border.split("->")
            col = block(("flow", border), 0, d["limits"][border].loc[hours].to_numpy() * limit_scale, FLOW_COST, a, -1.0)
            self.entries.append((row[b] * T + t, col, 1.0))
        self.rows, self.cols = rows, len(self.names) * T
        self.plant_columns = np.concatenate([np.arange(k * T, (k + 1) * T) for k, n in enumerate(self.names) if n[0] == "plant"])
        self.plant_order = [n[1] for n in self.names if n[0] == "plant"]
        self._load()

    def _load(self):
        from scipy.sparse import coo_matrix

        r, c = (np.concatenate([e[k] for e in self.entries]) for k in (0, 1))
        v = np.concatenate([np.full(len(e[0]), e[2]) for e in self.entries])
        a = coo_matrix((v, (r, c)), shape=(self.rows, self.cols)).tocsc()
        lp = highspy.HighsLp()
        lp.num_col_, lp.num_row_ = self.cols, self.rows
        lp.col_cost_, lp.col_lower_, lp.col_upper_ = (np.concatenate(x) for x in (self.cost, self.low, self.up))
        lp.row_lower_, lp.row_upper_ = self.rhs_low, self.rhs_up
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.start_, lp.a_matrix_.index_, lp.a_matrix_.value_ = a.indptr, a.indices, a.data
        self.h = highspy.Highs()
        self.h.setOptionValue("output_flag", False)
        self.h.setOptionValue("threads", 1)
        self.h.passModel(lp)

    def solve(self, policy=None):
        """Solve with a policy. Only plant costs change, so the last solution is the starting point."""
        cost = plant_cost(self.d, self.hours, policy)[self.plant_order].ravel()
        self.h.changeColsCost(len(cost), self.plant_columns.astype(np.int32), cost)
        self.h.run()
        if self.h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
            raise RuntimeError(f"{self.hours[0]}: {self.h.modelStatusToString(self.h.getModelStatus())}")
        s = self.h.getSolution()
        n = len(self.d["areas"])
        self.price = np.array(s.row_dual)[: n * self.T].reshape(n, self.T).T
        self.x = np.array(s.col_value).reshape(-1, self.T)
        self.total_cost = self.h.getInfo().objective_function_value
        return pd.DataFrame(self.price, self.hours, self.d["areas"])

    def output(self):
        """Hourly value of every variable, one column per block."""
        return pd.DataFrame(self.x.T, self.hours, pd.MultiIndex.from_tuples([n[:2] for n in self.names]))


def weeks(hours):
    """Calendar weeks, Monday to Sunday; the first and last are shorter."""
    return [hours[hours.to_period("W-SUN") == w] for w in hours.to_period("W-SUN").unique()]


_data = None


def _one_week(job):
    global _data
    if _data is None:
        _data = load_inputs()
    hours, policies, options, detail = job
    options = dict(options)
    strength = options.pop("elasticity", None)
    if strength:
        options["elastic"] = (strength, Week(_data, hours, **options).solve())
    w = Week(_data, hours, **options)
    prices = {name: w.solve(p) for name, p in policies.items()}
    return prices, (w.output() if detail else None)


def run(start, end, policies, options=None, detail=False, workers=5):
    """Hourly prices for every policy; with detail=True also the output of the last policy."""
    hours = pd.date_range(start, end, freq="h")
    jobs = [(h, policies, options or {}, detail) for h in weeks(hours)]
    with ProcessPoolExecutor(workers) as pool:
        done = list(pool.map(_one_week, jobs))
    prices = {name: pd.concat([p[name] for p, _ in done]) for name in policies}
    return (prices, pd.concat([o for _, o in done])) if detail else prices
