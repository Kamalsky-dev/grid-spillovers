"""The numbers in docs/results.md and README.md must match the result files."""
import pandas as pd
import pytest
from scipy.stats import spearmanr

from grid_spillovers.inputs import ROOT

TEXT = (ROOT / "docs" / "results.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
S = pd.read_csv(ROOT / "results" / "summary.csv", index_col=0)
E = pd.read_csv(ROOT / "results" / "estimates.csv")
NAMES = {"main": "**Main**", "limits_x0.5": "1. Border limits x0.5", "limits_x1.5": "1. Border limits x1.5",
         "limits_x2": "1. Border limits x2", "fixed_hydro": "2. Reservoir hydro fixed", "subsidy_20": "3. Gas subsidy of 20%",
         "elastic_demand": "4. Demand reacts to the price", "daily_means": "5. Daily prices", "monthly_means": "5. Monthly prices",
         "without_NO_SE": "6. Without Norway and Sweden", "free_oil": "7. Oil plants not limited",
         "limits_x0.75": "*Added later:* border limits x0.75"}


def share(country, scenario="main", method="E4"):
    return E[(E.country == country) & (E.scenario == scenario) & (E.method == method)].share.item()


@pytest.mark.parametrize("scenario", NAMES)
def test_table_of_checks(scenario):
    r = S.loc[scenario]
    line = next(x for x in TEXT.splitlines() if x.startswith(f"| {NAMES[scenario]} "))
    cells = [c.strip().strip("*") for c in line.split("|")[2:-1]]
    assert cells == [f"{r.share_E4:.0%}", f"{r.E4_spillover_over_10:.0f} of {r.countries:.0f}",
                     f"{r.H1_rank_correlation:.2f} ({r.H1_p:.3f})", f"{r.iberia_spillover_percent_E4:.0f}%"]


def test_every_scenario_is_reported():
    assert set(S.index) == set(NAMES)


def test_table_of_methods():
    r = S.loc["main"]
    for m, name in (("E1", "Direct neighbours"), ("E2", "All other countries, equal weights"),
                    ("E3", "Synthetic control, all countries"), ("E4", "**Synthetic control without neighbours (main)**")):
        line = next(x for x in TEXT.splitlines() if x.startswith(f"| {name} "))
        assert [c.strip().strip("*") for c in line.split("|")[2:-1]] == [f"{r[f'share_{m}']:.0%}", f"{r[f'miss_{m}']:.0%}"]


def test_expectations():
    r = S.loc["main"]
    assert (r.E4_better_than_E3, r.E4_spillover_over_10, r.countries) == (25, 21, 27)
    planned = S.drop(index=["main", "limits_x0.75"])
    assert (S.H1_rank_correlation < 0).all() and len(planned) == 10 and (planned.H1_p > 0.05).sum() == 3
    assert (S.E4_better_than_E3 > S.countries / 2).all()
    assert S.iberia_spillover_percent_E4.max() == pytest.approx(9.5, abs=0.05)


def test_the_split_adds_up():
    assert (E.true - E.spillover + E.ordinary).to_numpy() == pytest.approx(E.estimate.to_numpy(), abs=3e-4)


def test_numbers_in_the_text():
    effect = pd.read_csv(ROOT / "results" / "effects.csv", index_col=[0, 1]).loc["main"]
    assert effect.loc["DE_LU", ["DE_LU", "AT", "RO"]].round().tolist() == [-60, -52, -47]
    assert [round(100 * share(c, "limits_x0.75")) for c in ("RS", "RO", "FR")] == [31, 32, 56]
    assert (round(100 * share("RO")), round(100 * share("FR")), round(100 * share("ES+PT"))) == (5, 42, 96)
    w = pd.read_csv(ROOT / "results" / "synthetic_weights.csv").set_index(["scenario", "country", "method", "compared_with"]).weight
    assert w["main", "RO", "E4", "MK"] == pytest.approx(0.95, abs=0.005)
    m = E[(E.scenario == "main") & (E.method == "E4") & E.used & (E.country != "ES+PT")]
    assert spearmanr(m.fit_before, m.share)[0] == pytest.approx(0.58, abs=0.005)
    r = S.loc["main"]
    assert (round(r.iberia_percent), round(r.iberia_true), round(r.iberia_estimate_E4)) == (-49, -110, -104)
    for shown in ("68%", "83 to 93%", "96%", "42%"):
        assert shown in README
    out = E[(E.scenario == "main") & ~E.used].country.unique()
    assert set(out) == {"AL", "BA", "CH", "ME", "SI", "XK"}


def test_grid_strength():
    t = pd.read_csv(ROOT / "results" / "coupling_2022.csv", index_col=0)
    assert len(t) == 71
    line = next(x for x in TEXT.splitlines() if x.startswith("| Hours with the same price"))
    order = ["observed", "limits_x0.5", "limits_x0.75", "limits_x1", "limits_x1.5", "limits_x2"]
    assert [c.strip().strip("*") for c in line.split("|")[2:-1]] == [f"{v:.0%}" for v in t[order].mean()]
    other = pd.read_csv(ROOT / "results" / "coupling_tolerance.csv")
    assert len(other) == 8
    between = (other["limits_x0.5"] <= other.observed) & (other.observed <= other["limits_x0.75"])
    assert between.sum() == 6
    below = (other["limits_x0.5"] - other.observed)[~between]
    assert len(below) == 2 and below.between(0, 0.03).all()


def test_model_check_in_readme():
    a = pd.read_csv(ROOT / "results" / "accuracy_2022_first_test.csv")
    assert f"a correlation of {a.daily_correlation.median():.3f}" in README
    assert f"an error of {a.monthly_error.median():.1%}" in README
