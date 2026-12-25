# When countries share a power grid, is the neighbour still a fair comparison?

Studies often measure an energy policy by comparing the country that has it with countries that do not. European grids are connected, so a policy in one country also changes prices elsewhere. This project measures how much that distorts the comparison.

It simulates the European electricity market, hour by hour. In a simulation the policy can be switched on and off under the same weather, so its true effect is known. Standard statistical methods are then given only the prices, and their answer is compared with the truth.

![Share of the true effect left after the spillover, by country](docs/figures/map.png)

## What we found
- **For Spain and Portugal, leaving out the neighbour works.** In a [real study](https://www.econstor.eu/bitstream/10419/283618/1/188124461X.pdf) of their 2022 gas price cap, France was left out of the comparison. In our market 96% of the true effect is then left.
- **For many other countries it is not enough.** With the border limits we planned, 68% is left in a typical country, and 42% in France.
- **It depends on how tightly the grid is connected.** Our planned grid is more tightly connected than the real one. With limits closer to reality, 83 to 93% is left in a typical country.
- **The best match can be the worst comparison.** The countries whose prices move most alike are often those that the policy also reaches.

These are results for a simulated market, not for the real one. We did not find a study that does this, but our search was limited.

## Interactive page
**[Open the interactive map](https://kamalsky-dev.github.io/grid-spillovers/)**

Click a country to give it the gas price cap. The page shows where prices fall and how much of the effect each comparison finds.

[![The interactive page with the gas price cap in Germany and Luxembourg](docs/figures/page.png)](https://kamalsky-dev.github.io/grid-spillovers/)

It is one file, [docs/index.html](docs/index.html), that loads nothing from the web, so it also works offline.

## How it works
1. **Market.** 47 price zones in 33 countries, January 2021 to June 2023. For every hour, a linear program finds the cheapest way to meet demand. The price is the cost of one more unit of power.
2. **Policy.** One country at a time gets the gas price cap that Spain and Portugal had from June 2022. The change in its price is the true effect.
3. **Comparison.** Four methods estimate the effect from prices alone. Difference-in-differences compares the country with its direct neighbours, or with all other countries. Synthetic control compares it with a weighted mix of all other countries, or of all except the direct neighbours. The last one is our main method.
4. **Error.** The gap between estimate and truth splits exactly into a spillover and an ordinary difference between countries.

## How far to trust it
- The market model was tested once against real 2022 prices, with thresholds set in advance. It passed narrowly: a correlation of 0.704 (at least 0.70 was needed) and an error of 19.7% (at most 25%). One mistake found by the test was then corrected, and both versions are reported.
- It fails in northern Norway and northern Sweden, and the price peak of summer 2022 is too low.
- The planned border limits are too generous, so the planned numbers exaggerate the spillover.
- It is one policy in one unusual period.

## Read more
| Text | What is in it |
|---|---|
| [Results](docs/results.md) | All numbers, checks and limits |
| [Model check](docs/model_check.md) | Simulated against real prices, with what goes wrong |
| [Plan](docs/plan.md) | Committed before any real data was downloaded. Later additions are dated |
| [Related work](docs/related_work.md) | What this builds on |
| [Prototype](prototype/README.md) | The first test of the idea, on invented data |

## Run it
This needs Python 3.12. In PowerShell, from the main folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
```

The tests take a few seconds and need no data. To repeat everything from the raw data (170 MB to download):

```powershell
$env:PYTHONPATH = "src"
python -m grid_spillovers.download
python -m grid_spillovers.inputs
python -m grid_spillovers.policy
python -m grid_spillovers.estimate
python -m grid_spillovers.figure_results
python -m grid_spillovers.page
```

On Linux or macOS, use `source .venv/bin/activate` and `export PYTHONPATH=src`. The policy step solves about 130 weeks for each of nine versions of the market, and each version takes a few minutes on a laptop with six cores. The model check and the border check have their own commands in [model_check.md](docs/model_check.md) and [results.md](docs/results.md).

| Folder | Contents |
|---|---|
| `src/grid_spillovers/` | Market model, policy runs, estimates, figures and page |
| `results/` | Every number as CSV |
| `docs/` | Texts, figures and the interactive page |
| `tests/` | Checks of the model (also against PyPSA), the estimates, and the numbers in the texts |
| `data/` | List of sources with hashes, and exchange rates |

## Credit and licences
The code is under the [MIT licence](LICENSE). The data belong to their owners. The raw files are not in this repository; [sources.csv](data/sources.csv) says where each one comes from.

- **Electricity data.** Prices, demand, generation and exchanges come from the [ENTSO-E Transparency Platform](https://transparency.entsoe.eu/), in the version prepared by [PyPSA-Eur Backcast](https://github.com/open-energy-transition/pypsa-eur-backcast). Only averages and results calculated from them are shown here. ENTSO-E has no part in this project and does not endorse it.
- **Power plants and technology data.** [powerplantmatching](https://github.com/PyPSA/powerplantmatching) and [technology-data](https://github.com/PyPSA/technology-data), CC BY 4.0. Several modelling rules follow [PyPSA-Eur](https://github.com/PyPSA/pypsa-eur), and the model is checked against [PyPSA](https://github.com/PyPSA/PyPSA).
- **Fuel prices.** World Bank Commodity Markets, CC BY 4.0.
- **Carbon price.** [Instrat](https://energy-api.instrat.pl/).
- **Exchange rates.** European Central Bank ([file](data/ecb_usd_per_eur.csv)).
- **Map shapes.** [Natural Earth](https://www.naturalearthdata.com/), public domain.
- **The question** comes from Haro Ruiz, Schult and Wunder (2024), who left France out for this reason.
