"""Give the policy to each country in turn and save the daily mean prices of every zone.

Run: python -m grid_spillovers.policy            (all scenarios)
     python -m grid_spillovers.policy main ...   (some of them)
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from .inputs import DERIVED, END, START, load_inputs
from .model import _one_week, weeks

PAIR = "ES+PT"
FIRST_POLICY_WEEK = pd.Timestamp("2022-06-13")  # Monday of the week in which the policy starts
SCENARIOS = {  # name: (options of the model, policy)
    "main": ({}, {"kind": "cap"}),
    "limits_x0.5": ({"limit_scale": 0.5}, {"kind": "cap"}),
    "limits_x1.5": ({"limit_scale": 1.5}, {"kind": "cap"}),
    "limits_x2": ({"limit_scale": 2.0}, {"kind": "cap"}),
    "fixed_hydro": ({"fixed_hydro": True}, {"kind": "cap"}),
    "subsidy_20": ({}, {"kind": "subsidy", "share": 0.2}),
    "elastic_demand": ({"elasticity": 0.05}, {"kind": "cap"}),
    "free_oil": ({"free_oil": True}, {"kind": "cap"}),
    "limits_x0.75": ({"limit_scale": 0.75}, {"kind": "cap"}),  # added after the other runs, see docs/results.md
}


def country(zone):
    """DE_LU and IE_SEM are one zone each; IT, SE, NO and DK have several."""
    return zone if zone in ("DE_LU", "IE_SEM") else zone.split("_")[0]


def groups(zones):
    """Country -> its zones, plus Spain and Portugal together."""
    out = {}
    for z in zones:
        out.setdefault(country(z), []).append(z)
    return {**out, PAIR: ["ES", "PT"]}


def _daily(job):
    prices, _ = _one_week(job)
    return {name: p.resample("D").mean() for name, p in prices.items()}


def main(names, workers=8):
    treated = groups(load_inputs()["areas"])
    jobs, owner = [], []
    for name in names:
        options, policy = SCENARIOS[name]
        runs = {"none": None, **{c: {"areas": z, **policy} for c, z in treated.items()}}
        for hours in weeks(pd.date_range(START, END, freq="h")):
            jobs.append((hours, runs if hours[0] >= FIRST_POLICY_WEEK else {"none": None}, options, False))
            owner.append(name)
    order = sorted(range(len(jobs)), key=lambda i: -len(jobs[i][1]))  # long jobs first
    start, done = time.time(), {}
    with ProcessPoolExecutor(workers) as pool:
        for k, (i, result) in enumerate(zip(order, pool.map(_daily, [jobs[i] for i in order])), 1):
            done[i] = result
            if k % 50 == 0:
                print(f"{k} of {len(jobs)} weeks, {time.time() - start:.0f} s", flush=True)
    for name in names:
        parts = [done[i] for i in range(len(jobs)) if owner[i] == name]
        table = pd.concat({p: pd.concat([x[p] for x in parts if p in x]) for p in ["none", *treated]}, axis=1)
        table.to_pickle(DERIVED / f"policy_{name}.pkl")
        print("saved", name, table.shape, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(SCENARIOS))
