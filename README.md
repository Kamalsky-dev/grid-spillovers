# When countries share a power grid, is the neighbour still a fair comparison?

Studies often measure an energy policy by comparing the country that has it with countries that do not. European grids are connected, so a policy in one country also changes prices elsewhere. This project measures how much that distorts the comparison.

It uses a model of the European electricity market. In a model the policy can be switched on and off under the same weather, so its true effect is known. Standard statistical methods are then given only the prices, and their answer is compared with the truth.

![Share of the true effect left after the spillover, by country](docs/figures/map.png)

## What we found
- **For Spain and Portugal, leaving out the neighbour works.** In a [real study](https://www.econstor.eu/bitstream/10419/283618/1/188124461X.pdf) of their 2022 gas price cap, France was left out of the comparison. In our market 96% of the true effect is then left.
- **For many other countries it is not enough.** With the border limits we planned, 68% is left in a typical country, and 42% in France.
- **It depends on how tightly the grid is connected.** Our planned grid is more tightly connected than the real one. With limits closer to reality, 83 to 93% is left in a typical country.
- **The best match can be the worst comparison.** The countries whose prices move most alike are often those that the policy also reaches.

These are results for a simulated market, not for the real one. We did not find a study that does this, but our search was limited.

## Interactive page
Click a country to give it the gas price cap and see where the price falls, and how much of the effect each comparison finds. It is one file that loads nothing from the web. Build it, then open `docs/index.html`:

```
PYTHONPATH=src python -m grid_spillovers.page                  # Linux, macOS, Git Bash
$env:PYTHONPATH = "src"; python -m grid_spillovers.page       # Windows PowerShell
```

This needs the map shapes from the raw data. The built page is not in this repository yet, because those shapes come partly from Electricity Maps, under the AGPL licence.

**Status:** main results and the interactive page are done.

## Read more
- [Results](docs/results.md), with all checks and limits
- [Model check](docs/model_check.md): simulated against real prices, with what goes wrong
- [Plan](docs/plan.md), committed before any real data was downloaded. Later additions are dated
- [Related work](docs/related_work.md) that this builds on
- [Data files](data/sources.csv) and their licences. The raw files are not in this repository. Euro exchange rates come from the European Central Bank ([file](data/ecb_usd_per_eur.csv))
- [Prototype](prototype/README.md) on invented data
