"""Checks of the four comparison methods on invented prices."""
import numpy as np
import pandas as pd
import pytest

from grid_spillovers.estimate import compare, estimates, synthetic_weights
from grid_spillovers.model import Week
from grid_spillovers.policy import FIRST_POLICY_WEEK
from test_model import HOURS, small_case

DAYS = pd.date_range("2021-01-01", "2023-06-30")
ZONES = ["ES", "PT", "FR", "DE_LU", "PL", "GR"]


def invented(spill=0.0, seed=0):
    """Six countries with random prices. The policy lowers its own price by 50 and France's by `spill`."""
    rng = np.random.default_rng(seed)
    common = rng.normal(100, 20, len(DAYS))
    base = pd.DataFrame({z: common * rng.uniform(0.7, 1.3) + rng.normal(0, 5, len(DAYS)) for z in ZONES}, DAYS)
    runs = {"none": base}
    for c in [*ZONES, "ES+PT"]:
        x = base.copy()
        after = x.index >= FIRST_POLICY_WEEK
        x.loc[after, c.split("+")] -= 50
        if c != "FR":
            x.loc[after, "FR"] -= spill
        runs[c] = x
    return pd.concat(runs, axis=1), pd.Series(1.0, ZONES)


NEAR = {"ES": {"PT", "FR"}, "PT": {"ES"}, "FR": {"ES", "DE_LU"}, "DE_LU": {"FR", "PL"}, "PL": {"DE_LU"}, "GR": {"PL"},
        "ES+PT": {"FR"}}


@pytest.mark.parametrize("spill", [0.0, 10.0])
def test_split_is_exact(spill):
    out = estimates(*invented(spill), NEAR)
    assert (out.true - out.spillover + out.ordinary).to_numpy() == pytest.approx(out.estimate.to_numpy())
    assert out.true.to_numpy() == pytest.approx(-50)


def test_no_spillover_means_full_share():
    assert estimates(*invented(0.0), NEAR).share.to_numpy() == pytest.approx(1)


def test_spillover_by_hand():
    out = estimates(*invented(10.0), NEAR).set_index(["country", "method"])
    assert out.loc[("ES", "E1"), "spillover"] == pytest.approx(-5)  # France is one of two neighbours
    assert out.loc[("ES+PT", "E1"), "spillover"] == pytest.approx(-10)
    assert out.loc[("PL", "E2"), "spillover"] == pytest.approx(-2)  # one of five others
    assert out.loc[("ES+PT", "E4"), "share"] == pytest.approx(1)  # France is left out
    assert out.loc[("ES+PT", "E1"), "share"] == pytest.approx(0.8)


def test_weights_find_a_known_mixture():
    rng = np.random.default_rng(3)
    x = rng.normal(100, 20, (76, 5))
    true = np.array([0.5, 0.3, 0.2, 0, 0])
    w = synthetic_weights(x @ true, x)
    assert w == pytest.approx(true, abs=1e-5) and w.sum() == pytest.approx(1)


def test_weights_match_another_solver():
    from scipy.optimize import minimize

    rng = np.random.default_rng(4)
    x, y = rng.normal(100, 20, (76, 6)), rng.normal(100, 20, 76)
    w = synthetic_weights(y, x)
    r = minimize(lambda v: np.mean((y - x @ v) ** 2), np.full(6, 1 / 6), method="SLSQP", bounds=[(0, 1)] * 6,
                 constraints={"type": "eq", "fun": lambda v: v.sum() - 1}, options={"ftol": 1e-12, "maxiter": 1000})
    assert np.mean((y - x @ w) ** 2) == pytest.approx(r.fun, rel=1e-5)


def test_difference_in_differences_by_hand():
    before = {"mean": pd.Series({"a": 10.0, "b": 6.0, "c": 8.0}), "series": None}
    without, after = pd.Series({"a": 20.0, "b": 15.0, "c": 17.0}), pd.Series({"a": 12.0, "b": 13.0, "c": 17.0})
    r = compare(before, without, after, "a", ["b", "c"], "E1")
    assert r["estimate"] == pytest.approx((12 - 10) - (15 - 7))
    assert (r["true"], r["spillover"], r["ordinary"]) == pytest.approx((-8, -1, 1))


def test_elastic_demand():
    d = small_case(limit=80, seed=1)
    before = Week(d, HOURS).solve()
    w = Week(d, HOURS, elastic=(0.05, before))
    assert w.solve().to_numpy() == pytest.approx(before.to_numpy(), abs=0.2)  # nothing changes without a policy
    w.solve({"areas": ["B"], "kind": "cap"})
    more = w.output()["more"].B.sum(axis=1) if w.output()["more"].B.ndim > 1 else w.output()["more"].B
    assert more.sum() > 0
    assert (more / d["load"].B).max() < 0.3 ** -0.05 - 1 + 1e-9
