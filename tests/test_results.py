"""The numbers in docs/model_check.md must match the result files."""
import pandas as pd
import pytest

from grid_spillovers.inputs import ROOT

TEXT = (ROOT / "docs" / "model_check.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("name, correlation, error, within", [
    ("2022_first_test", 0.704, 0.197, 0.665), ("2022", 0.837, 0.150, 0.698), ("2021", 0.943, 0.148, 0.719)])
def test_accuracy(name, correlation, error, within):
    m = pd.read_csv(ROOT / "results" / f"accuracy_{name}.csv").median(numeric_only=True)
    assert m.daily_correlation == pytest.approx(correlation, abs=6e-4)
    assert m.monthly_error == pytest.approx(error, abs=6e-4)
    assert m.within_month_correlation == pytest.approx(within, abs=6e-4)
    for shown in (f"{correlation:.3f}", f"{error:.1%}", f"{within:.3f}"):
        assert shown in TEXT


def test_the_planned_thresholds_hold():
    m = pd.read_csv(ROOT / "results" / "accuracy_2022_first_test.csv").median(numeric_only=True)
    assert m.daily_correlation >= 0.70 and m.monthly_error <= 0.25


def test_named_weak_spots():
    t = pd.read_csv(ROOT / "results" / "accuracy_2022.csv", index_col=0)
    ratio = t.simulated_mean / t.observed_mean
    assert ratio[["NO_3", "NO_4", "SE_1", "SE_2"]].between(2.35, 4.95).all()
    assert t.monthly_error[["ES", "PT"]].between(0.105, 0.125).all()
    assert ratio["PL"] - 1 == pytest.approx(0.26, abs=0.01)
