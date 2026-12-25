"""Compare what four standard methods find with the true effect.

Run after policy.py: python -m grid_spillovers.estimate
"""
import numpy as np
import pandas as pd
from scipy.optimize import nnls
from scipy.stats import spearmanr

from .inputs import DERIVED, ROOT, load_inputs
from .policy import FIRST_POLICY_WEEK, PAIR, SCENARIOS, country, groups

AFTER = slice("2022-07-01", "2023-06-30")
SMALLEST = 2.0  # EUR/MWh; countries with a smaller true effect are left out
LIMITS = ["limits_x0.5", "limits_x0.75", "main", "limits_x1.5", "limits_x2"]  # five sizes of the border limits
METHODS = {"E1": "Neighbours", "E2": "All others", "E3": "Synthetic control, all",
           "E4": "Synthetic control, no neighbours"}


def synthetic_weights(y, x):
    """Weights >= 0 that add up to 1 and bring x @ w closest to y (least squares)."""
    strong = 1e3 * np.abs(x).max() * np.sqrt(len(y))
    w, _ = nnls(np.vstack([x, np.full(x.shape[1], strong)]), np.append(y, strong), maxiter=100 * x.shape[1])
    return w / w.sum()


def country_prices(zones, demand):
    """Country price: mean of its zones, weighted by mean demand. zones: days x zones."""
    out = {c: (zones[z] * demand[z]).sum(axis=1) / demand[z].sum() for c, z in groups(zones.columns).items()}
    return pd.DataFrame(out)


def neighbours(limits):
    """Countries joined by at least one line or cable in the model."""
    out = {}
    for border in limits:
        a, b = (country(z) for z in border.split("->"))
        if a != b:
            out.setdefault(a, set()).add(b)
            out.setdefault(b, set()).add(a)
    out[PAIR] = (out["ES"] | out["PT"]) - {"ES", "PT"}
    return out


def connection(limits, demand):
    """Import plus export limits divided by mean demand, July 2022 to June 2023."""
    mean, out = limits.loc[AFTER].mean(), {}
    use = demand.loc[AFTER].mean()
    for c, zones in groups(demand.columns).items():
        outside = [b for b in limits if sum(z in zones for z in b.split("->")) == 1]
        out[c] = mean[outside].sum() / use[zones].sum()
    return pd.Series(out)


def compare(before, without, with_policy, treated, donors, method):
    """One method for one country. All prices: periods or days x countries.

    before: weekly means before the policy; without and with_policy: mean prices after it started.
    """
    if method in ("E1", "E2"):
        w = np.full(len(donors), 1 / len(donors))
        level = before["mean"][treated] - before["mean"][donors] @ w  # difference before the policy
        fit = np.nan
    else:
        x = before["series"]
        w = synthetic_weights(x[treated].to_numpy(), x[donors].to_numpy())
        level = 0.0
        fit = float(np.sqrt(np.mean((x[treated] - x[donors] @ w) ** 2)))
    true = with_policy[treated] - without[treated]
    spillover = with_policy[donors] @ w - without[donors] @ w
    ordinary = without[treated] - without[donors] @ w - level
    estimate = with_policy[treated] - with_policy[donors] @ w - level
    return {"true": true, "estimate": estimate, "spillover": spillover, "ordinary": ordinary,
            "share": (true - spillover) / true if true else np.nan, "fit_before": fit,
            "weights": dict(zip(donors, np.round(w, 4)))}


def estimates(table, demand, near, frequency="W-SUN", leave_out=()):
    """All methods for all countries in one scenario."""
    prices = {p: country_prices(table[p], demand) for p in table.columns.unique(0)}
    base = prices["none"]
    past = base.loc[: FIRST_POLICY_WEEK - pd.Timedelta(days=1)]
    before = {"mean": past.mean(), "series": past.groupby(past.index.to_period(frequency)).mean()}
    without = base.loc[AFTER].mean()
    singles = [c for c in base if c != PAIR and c not in leave_out]
    rows = []
    for c in [*singles, PAIR]:
        mine = {"ES", "PT"} if c == PAIR else {c}
        after = prices[c].loc[AFTER].mean()
        others = [k for k in singles if k not in mine]
        far = [k for k in others if k not in near[c]]
        close = [k for k in others if k in near[c]]
        for method, donors in (("E1", close), ("E2", others), ("E3", others), ("E4", far)):
            if donors:
                rows.append({"country": c, "method": method, "price_without": without[c],
                             **compare(before, without, after, c, donors, method)})
    return pd.DataFrame(rows)


def summary(out):
    """One row per scenario. Medians are across countries, without the pair Spain and Portugal."""
    rows = []
    for name, t in out.groupby("scenario", sort=False):
        used = t[t.used & (t.country != PAIR)]
        share = used.pivot(index="country", columns="method", values="share")
        size = (used.estimate / used.true - 1).abs().groupby(used.method).median()
        link = used.drop_duplicates("country").set_index("country").connection
        rho, p = spearmanr(link.reindex(share.index), share.E4)
        pair = t[t.country == PAIR].set_index("method")
        rows.append({"scenario": name, "countries": len(share), **{f"share_{m}": share[m].median() for m in METHODS},
                     **{f"miss_{m}": size[m] for m in METHODS},  # |estimate / true effect - 1|
                     "E4_better_than_E3": int((share.E4 > share.E3).sum()), "E4_spillover_over_10": int((share.E4 < 0.9).sum()),
                     "H1_rank_correlation": rho, "H1_p": p, "iberia_true": pair.true["E4"],
                     "iberia_percent": 100 * pair.true["E4"] / pair.price_without["E4"], "iberia_estimate_E4": pair.estimate["E4"],
                     "iberia_spillover_percent_E4": 100 * (1 - pair.share["E4"])})
    return pd.DataFrame(rows)


def main():
    d = load_inputs()
    demand, near = d["load"].mean(), neighbours(d["limits"])
    tables = {n: pd.read_pickle(DERIVED / f"policy_{n}.pkl") for n in SCENARIOS}
    parts = {n: estimates(t, demand, near) for n, t in tables.items()}
    parts["daily_means"] = estimates(tables["main"], demand, near, "D")
    parts["monthly_means"] = estimates(tables["main"], demand, near, "M")
    parts["without_NO_SE"] = estimates(tables["main"], demand, near, leave_out=("NO", "SE"))
    out = pd.concat(parts, names=["scenario"]).reset_index(level=0)
    out["used"] = out.true.abs() >= SMALLEST
    link = connection(d["limits"], d["load"])
    out["connection"] = out.country.map(link)
    folder = ROOT / "results"
    digits = {c: 6 if c == "share" else 4 for c in out.select_dtypes("number")}
    out.drop(columns="weights").round(digits).to_csv(folder / "estimates.csv", index=False, lineterminator="\n")
    summary(out).round(6).to_csv(folder / "summary.csv", index=False, lineterminator="\n")
    w = out[out.scenario.isin(LIMITS) & out.method.isin(["E3", "E4"])]
    long = [(r.scenario, r.country, r.method, k, v) for r in w.itertuples() for k, v in r.weights.items() if v >= 0.001]
    pd.DataFrame(long, columns=["scenario", "country", "method", "compared_with", "weight"]).to_csv(
        folder / "synthetic_weights.csv", index=False, lineterminator="\n")
    parts = {}
    for name in LIMITS:  # price change in every country (columns) from the policy in one country (rows)
        t = tables[name]
        prices = pd.DataFrame({p: country_prices(t[p], demand).loc[AFTER].mean() for p in t.columns.unique(0)}).T
        parts[name] = prices.drop(index="none") - prices.loc["none"]
    pd.concat(parts, names=["scenario", "policy_in"]).round(3).to_csv(folder / "effects.csv", lineterminator="\n")
    return out


if __name__ == "__main__":
    print(summary(main()).set_index("scenario").round(3).T.to_string())
