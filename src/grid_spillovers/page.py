"""Build the interactive page from the result files: python -m grid_spillovers.page   (writes docs/index.html)"""
import json

import pandas as pd
import shapely

from .estimate import LIMITS, METHODS, neighbours
from .figure_results import MOVE, NAMES
from .inputs import ROOT, load_inputs
from .policy import PAIR
from .shapes import WINDOW, countries

KM = 5000  # metres per unit of the drawing


def outline(geometry):
    """SVG path; islands under 400 square km are left out."""
    left, _, _, top = WINDOW
    parts = getattr(geometry, "geoms", [geometry])
    biggest = max(p.area for p in parts)
    out = []
    for p in parts:
        if p.geom_type != "Polygon" or (p.area < 4e8 and p.area < biggest):
            continue
        for ring in (p.exterior, *p.interiors):
            points = [f"{(x - left) / KM:.1f} {(top - y) / KM:.1f}" for x, y in ring.coords[:-1]]
            out.append("M" + "L".join(points) + "Z")
    return "".join(out)


def map_data():
    x = countries()
    simple = shapely.coverage_simplify(x.geometry.values, 5000)
    left, _, _, top = WINDOW
    out = {}
    for c, g, full in zip(x.index, simple, x.geometry):
        biggest = max(getattr(full, "geoms", [full]), key=lambda p: p.area)
        p, (dx, dy) = biggest.representative_point(), MOVE.get(c, (0, 0))
        out[c] = {"d": outline(g), "x": round((p.x + dx * 1e3 - left) / KM, 1), "y": round((top - p.y - dy * 1e3) / KM, 1),
                  "small": biggest.area < 6e10 or c in ("PT", "HR")}
    return out


def results():
    folder = ROOT / "results"
    e = pd.read_csv(folder / "estimates.csv")
    effects = pd.read_csv(folder / "effects.csv").set_index(["scenario", "policy_in"])
    weights = pd.read_csv(folder / "synthetic_weights.csv")
    out = {}
    for s in LIMITS:
        now = e[e.scenario == s]
        rows = {}
        for c, t in now.groupby("country"):
            rows[c] = {"price": round(t.price_without.iloc[0], 1), "true": t.true.iloc[0], "used": bool(t.used.iloc[0]),
                       "methods": {r.method: [r.estimate, r.spillover, r.ordinary] for r in t.itertuples()}}
        w = {}
        for r in weights[weights.scenario == s].itertuples():
            w.setdefault(r.country, {}).setdefault(r.method, {})[r.compared_with] = r.weight
        out[s] = {"countries": rows, "weights": w,
                  "effects": {c: effects.loc[(s, c)].drop(PAIR).round(2).to_dict() for c in rows}}
    return out


def main():
    shapes = map_data()
    near = neighbours(load_inputs()["limits"])
    data = {"names": NAMES, "map": shapes, "near": {k: sorted(v) for k, v in near.items()}, "results": results(),
            "methods": METHODS, "pair": PAIR, "size": [(WINDOW[2] - WINDOW[0]) / KM, (WINDOW[3] - WINDOW[1]) / KM]}
    page = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    target = ROOT / "docs" / "index.html"
    target.write_text(page.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")
    print(f"{target.name}: {target.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
