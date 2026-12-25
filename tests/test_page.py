"""The interactive page must show the numbers in the result files."""
import json
import math
import re

import pandas as pd
import pytest

from grid_spillovers import page
from grid_spillovers.estimate import LIMITS, METHODS
from grid_spillovers.inputs import ROOT

TEMPLATE = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
SUMMARY = pd.read_csv(ROOT / "results" / "summary.csv", index_col=0)


@pytest.fixture(scope="module")
def shown():
    return page.results()


@pytest.mark.parametrize("limits", LIMITS)
def test_typical_share_matches_summary(shown, limits):
    rows = [r for c, r in shown[limits]["countries"].items() if r["used"] and c != page.PAIR]
    shares = pd.Series([(r["true"] - r["methods"]["E4"][1]) / r["true"] for r in rows])
    assert len(rows) == SUMMARY.loc[limits, "countries"]
    assert shares.median() == pytest.approx(SUMMARY.loc[limits, "share_E4"], abs=1e-3)
    assert (shares < 0.9).sum() == SUMMARY.loc[limits, "E4_spillover_over_10"]


def test_percentages_round_like_the_result_file(shown):
    e = pd.read_csv(ROOT / "results" / "estimates.csv")
    for r in e[e.scenario.isin(LIMITS) & e.used].itertuples():
        on_page = shown[r.scenario]["countries"][r.country]
        share = (on_page["true"] - on_page["methods"][r.method][1]) / on_page["true"]
        assert math.floor(100 * share + 0.5) == math.floor(100 * r.share + 0.5), (r.scenario, r.country, r.method)


@pytest.mark.parametrize("limits", LIMITS)
def test_every_country_adds_up(shown, limits):
    for c, r in shown[limits]["countries"].items():
        assert set(r["methods"]) == set(METHODS)
        for estimate, spillover, ordinary in r["methods"].values():
            assert estimate == pytest.approx(r["true"] - spillover + ordinary, abs=2e-3)
        effects = shown[limits]["effects"][c]
        if c != page.PAIR:
            assert effects[c] == pytest.approx(r["true"], abs=0.02)
        for m, w in shown[limits]["weights"][c].items():
            assert sum(w.values()) == pytest.approx(1, abs=0.02)
            assert -sum(v * effects[k] for k, v in w.items()) == pytest.approx(-r["methods"][m][1], abs=0.15)


def test_data_has_no_gaps(shown):
    json.dumps(shown, allow_nan=False)
    assert all(math.isfinite(v) for s in shown.values() for e in s["effects"].values() for v in e.values())


def test_page_loads_nothing_from_the_web():
    assert TEMPLATE.count("/*DATA*/null") == 1
    addresses = set(re.findall(r"https?://[^\s\"'<)]+", TEMPLATE))
    # the first is a name and the second a link for the reader; neither is downloaded
    assert addresses == {"http://www.w3.org/2000/svg", "https://github.com/Kamalsky-dev/grid-spillovers"}
    assert not re.search(r"<link|<script[^>]+src|@import|url\(|fetch\(", TEMPLATE)


def test_built_page_is_up_to_date(shown):
    built = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    before, after = TEMPLATE.split("/*DATA*/null")
    assert built.startswith(before) and built.endswith(after)
    data = json.loads(built[len(before):len(built) - len(after)])
    assert data["results"] == json.loads(json.dumps(shown))
    assert set(data["map"]) | {page.PAIR} == set(data["names"])
    assert all(m["d"].startswith("M") for m in data["map"].values())


def test_labels_match_the_methods_and_limits():
    for key in [*LIMITS, *METHODS]:
        assert key in TEMPLATE
