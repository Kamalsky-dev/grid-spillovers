"""The numbers in docs/model_check.md must match the result files."""
import pandas as pd
import pytest

from grid_spillovers.inputs import ROOT

TEXT = (ROOT / "docs" / "model_check.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("year, correlation, error, within", [(2021, 0.927, 0.160, 0.737), (2022, 0.704, 0.197, 0.665)])
def test_accuracy(year, correlation, error, within):
    m = pd.read_csv(ROOT / "results" / f"accuracy_{year}.csv").median(numeric_only=True)
    assert m.daily_correlation == pytest.approx(correlation, abs=6e-4)
    assert m.monthly_error == pytest.approx(error, abs=6e-4)
    assert m.within_month_correlation == pytest.approx(within, abs=6e-4)
    for shown in (f"{correlation:.3f}", f"{error:.1%}", f"{within:.3f}"):
        assert shown in TEXT


def test_the_planned_thresholds_hold():
    m = pd.read_csv(ROOT / "results" / "accuracy_2022.csv").median(numeric_only=True)
    assert m.daily_correlation >= 0.70 and m.monthly_error <= 0.25


def test_named_weak_spots():
    t = pd.read_csv(ROOT / "results" / "accuracy_2022.csv", index_col=0)
    ratio = t.simulated_mean / t.observed_mean
    assert ratio[["NO_3", "NO_4", "SE_1", "SE_2"]].between(2.3, 4.9).all()
    assert ratio[["AT", "CH", "CZ", "DE_LU", "FR", "HU", "SK", "SI", "BE", "NL"]].between(0.75, 0.86).all()
    assert t.monthly_error[["ES", "PT"]].round(2).eq(0.12).all()
    pl = [pd.read_csv(ROOT / "results" / f"accuracy_{y}.csv", index_col=0).loc["PL"] for y in (2021, 2022)]
    assert all(0.19 < x.simulated_mean / x.observed_mean - 1 < 0.28 for x in pl)
