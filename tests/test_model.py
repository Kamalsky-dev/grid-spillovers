"""Checks of the market model on small cases with known answers, and against PyPSA."""
import numpy as np
import pandas as pd
import pytest

from grid_spillovers.model import CAP_START, Week, cap_price, weeks

HOURS = pd.date_range("2022-08-01", periods=24, freq="h")


def small_case(limit=100.0, hydro=0.0, pumped=0.0, seed=None):
    """Two zones: A has cheap coal, B has only gas."""
    rng = np.random.default_rng(seed)
    shape = 1 + 0.3 * np.sin(np.arange(24) / 24 * 2 * np.pi)
    wobble = rng.uniform(0.9, 1.1, (24, 2)) if seed is not None else 1.0
    load = pd.DataFrame(np.column_stack([300 * shape, 500 * shape]) * wobble, HOURS, ["A", "B"])
    month = HOURS.to_period("M").unique()
    classes = pd.DataFrame([("A", "coal", 0, 600.0, 0.4), ("A", "gas", 0, 400.0, 0.5), ("B", "gas", 0, 500.0, 0.55),
                            ("B", "gas", 1, 500.0, 0.4)], columns=["area", "fuel", "class", "mw", "eta"])
    zero = pd.DataFrame(0.0, month, pd.MultiIndex.from_tuples([("A", "coal"), ("A", "gas"), ("B", "gas")]))
    high = zero + 1e4
    return {
        "areas": ["A", "B"], "load": load, "must_run": load * 0 + 20.0, "classes": classes, "month_low": zero,
        "month_high": high, "hydro": pd.DataFrame({"B": hydro * shape}, HOURS),
        "pumped_mw": pd.Series({"B": pumped})[lambda s: s > 0],
        "limits": pd.DataFrame({"A->B": limit, "B->A": limit}, HOURS),
        "fuel": pd.DataFrame({"gas": 200.0, "coal": 40.0, "lignite": 8.0, "oil": 50.0, "co2": 80.0}, month),
        "co2_factor": {"gas": 0.198, "coal": 0.3361, "lignite": 0.4069, "oil": 0.2571},
        "other_cost": {"gas": 5.0, "coal": 4.0, "lignite": 4.0, "oil": 8.0},
    }


def test_price_is_the_cost_of_the_last_plant():
    d = small_case()
    price = Week(d, HOURS).solve()
    coal = (40 + 80 * 0.3361) / 0.4 + 4
    gas = (200 + 80 * 0.198) / 0.55 + 5
    assert price["A"].to_numpy() == pytest.approx(coal)  # the line is full, coal is still free in A
    assert price["B"].min() == pytest.approx(gas)


def test_large_line_gives_one_price():
    price = Week(small_case(limit=1e5), HOURS).solve()
    assert (price.A - price.B).abs().max() <= 0.1 + 1e-6  # only the small cost of the flow remains


def test_cap_in_one_zone_moves_the_other():
    d = small_case(limit=1e5)
    w = Week(d, HOURS)
    before, after = w.solve(), w.solve({"areas": ["B"], "kind": "cap"})
    assert after.B.mean() < before.B.mean() and after.A.mean() < before.A.mean()
    assert w.solve().to_numpy() == pytest.approx(before.to_numpy())  # solving again changes nothing


def test_limits_zero_no_spillover():
    w = Week(small_case(limit=0.0), HOURS)
    assert w.solve().A.to_numpy() == pytest.approx(w.solve({"areas": ["B"], "kind": "cap"}).A.to_numpy())


def test_balance_limits_and_energy():
    d = small_case(limit=80, hydro=60, pumped=50, seed=1)
    w = Week(d, HOURS)
    w.solve()
    o = w.output()
    b = o["plant"][[2, 3]].sum(axis=1) + o["hydro", "B"] + o["turbine", "B"] - o["pump", "B"] + o["shortage", "B"]
    b += o["flow", "A->B"] - o["flow", "B->A"] - o["surplus", "B"] + 20
    assert b.to_numpy() == pytest.approx(d["load"].B.to_numpy())
    assert o["hydro", "B"].sum() == pytest.approx(d["hydro"].B.sum())
    assert o["flow"].to_numpy().max() <= 80 + 1e-6
    assert o["turbine", "B"].sum() == pytest.approx(0.75 * o["pump", "B"].sum())


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_same_result_as_pypsa(seed):
    pypsa = pytest.importorskip("pypsa")
    d = small_case(limit=80, hydro=60, pumped=50, seed=seed)
    w = Week(d, HOURS)
    ours = w.solve()
    n = pypsa.Network()
    n.set_snapshots(HOURS)
    n.add("Carrier", "power")
    c = d["classes"]
    for a in "AB":
        n.add("Bus", a, carrier="power")
        n.add("Load", f"load {a}", bus=a, p_set=d["load"][a] - 20)
        n.add("Generator", f"shortage {a}", bus=a, p_nom=1e6, marginal_cost=4000)
    for i, r in c.iterrows():
        cost = (d["fuel"][r.fuel].iloc[0] + 80 * d["co2_factor"][r.fuel]) / r.eta + d["other_cost"][r.fuel]
        n.add("Generator", f"plant {i}", bus=r.area, p_nom=r.mw, marginal_cost=cost)
    hydro = d["hydro"].B
    n.add("Generator", "hydro", bus="B", p_nom=hydro.max(), e_sum_max=hydro.sum())
    n.add("StorageUnit", "pumped", bus="B", p_nom=50, max_hours=8, efficiency_store=0.75, cyclic_state_of_charge=True)
    for a, b in ("AB", "BA"):
        n.add("Link", a + b, bus0=a, bus1=b, p_nom=80, marginal_cost=0.1)
    status, _ = n.optimize(solver_name="highs", log_to_console=False)
    assert status == "ok"
    assert w.total_cost == pytest.approx(n.objective, rel=1e-6)
    assert ours.to_numpy() == pytest.approx(n.buses_t.marginal_price[["A", "B"]].to_numpy(), abs=1e-3)


def test_cap_schedule():
    h = pd.DatetimeIndex(["2022-06-14 23:00", "2022-06-15", "2022-12-13", "2022-12-14", "2023-01-14", "2023-06-30"])
    assert cap_price(h).tolist() == [np.inf, 40, 40, 45, 50, 75]  # 45 + 6 steps of 5
    assert CAP_START == h[1]


def test_weeks_cover_every_hour_once():
    h = pd.date_range("2021-01-01", "2023-06-30 23:00", freq="h")
    parts = weeks(h)
    assert sum(len(p) for p in parts) == len(h) == 21864
    assert all(p[0].day_of_week == 0 for p in parts[1:])


def test_oil_is_limited_like_coal():
    d = small_case()
    d["classes"].loc[len(d["classes"])] = ("B", "oil", 0, 900.0, 0.38)
    d["month_high"]["B", "oil"], d["month_low"]["B", "oil"] = 30.0, 0.0
    for free, most in ((False, 30.0), (True, 900.0)):
        w = Week(d, HOURS, free_oil=free)
        w.solve()
        used = w.output()["plant"][4].max()
        assert used <= most + 1e-6
        assert (used > 30 + 1e-6) == free
