# Does the model match real prices?

The model passes the test we set in advance, but only just, and it fails in northern Norway and Sweden.

![Simulated and observed monthly prices](figures/prices.png)

## The test
The model was developed on 2021. It was then compared once with 2022, without any change in between. The code and the thresholds were committed first ([plan](plan.md)).

| Median across zones | Needed | 2021 (development) | 2022 (test) |
|---|---|---|---|
| Correlation of daily prices | at least 0.70 | 0.927 | **0.704** |
| Error of monthly prices | at most 25% | 16.0% | **19.7%** |
| Daily correlation within months (extra, not part of the test) | none | 0.737 | 0.665 |

The last row leaves out the shared rise and fall of prices over the year. It was added after the test and says how well the model follows day-to-day changes.

All zones: [2021](../results/accuracy_2021.csv), [2022](../results/accuracy_2022.csv).

## What it gets right
- In 2021 the plants burn about the right fuels. Simulated gas output is 541 TWh and reported output is 518 TWh; hard coal 208 and 225, lignite 223 and 255.
- No zone runs short of power in 2021.
- In Spain and Portugal, the two countries with the real price cap, the monthly error in 2022 is 12%.

## What it gets wrong
- **Northern Norway and northern Sweden.** Simulated prices in 2022 are about 2.4 to 4.8 times the observed ones. Water there is saved across seasons, and the model only plans one week. It also misses bottlenecks inside the Nordic grid.
- **The level in 2022.** Simulated prices are about 15 to 25% too low in most of Central Europe. We use one monthly gas price and leave out start-up costs and market power, which are likely reasons but not tested ones.
- **Poland.** Simulated prices are about 20 to 27% too high.

## What this means for the results
The simulated market is close enough to be useful, but it is not the real one. The main question needs a realistic grid more than exact prices: we compare simulations with each other, and there the true effect is known.

## Run it again
```
python -m grid_spillovers.download
python -m grid_spillovers.inputs
python -m grid_spillovers.compare 2021
python -m grid_spillovers.compare 2022
python -m grid_spillovers.figure_prices
```
