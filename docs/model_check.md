# Does the model match real prices?

The model passed the test we set in advance, but only just. The test also showed a mistake in our rules. With that corrected, the match is clearly better. It still fails in northern Norway and Sweden.

![Simulated and observed monthly prices](figures/prices.png)

## The test
The model was developed on 2021. It was then compared once with 2022, without any change in between. The code and the thresholds were committed first ([plan](plan.md)).

| Median across zones | Needed | 2022, planned test | 2022, after the correction | 2021, after the correction |
|---|---|---|---|---|
| Correlation of daily prices | at least 0.70 | **0.704** | 0.837 | 0.943 |
| Error of monthly prices | at most 25% | **19.7%** | 15.0% | 14.8% |
| Daily correlation within months (extra, not part of the test) | none | 0.665 | 0.698 | 0.719 |

Only the planned test counts as a test. The corrected numbers are better partly because we had already seen 2022.

The last row leaves out the shared rise and fall of prices over the year. It says how well the model follows day-to-day changes.

All zones: [2021](../results/accuracy_2021.csv), [2022](../results/accuracy_2022.csv), and the first version for [2021](../results/accuracy_2021_first_test.csv) and [2022](../results/accuracy_2022_first_test.csv).

## The correction
In the first version, oil plants could always run at full power. When gas became very expensive in summer 2022, German oil plants replaced it and held the simulated price at about 230 EUR/MWh. They produced 8.8 TWh from July to September. The reported output is 0.7 TWh.

This matters for our question. If gas does not set the price in a country, a gas price cap there seems to do nothing.

Coal and lignite plants were already limited to the month's highest observed output. Oil plants now follow the same rule. The 2021 data had already shown the problem (28 TWh simulated, 14 TWh reported), but we noticed it only after the test. The first version stays in the code and is one of the extra checks.

## What it gets right
- In 2021 the plants burn about the right fuels, in TWh, simulated and reported: gas 556 and 518, hard coal 209 and 225, lignite 223 and 255, oil 12 and 14.
- No zone runs short of power in 2021.
- In Spain and Portugal, the two countries with the real price cap, the monthly error in 2022 is about 11 to 12%.

## What it gets wrong
- **Northern Norway and northern Sweden.** Simulated prices in 2022 are about 2.4 to 4.9 times the observed ones. Water there is saved across seasons, and the model only plans one week. It also misses bottlenecks inside the Nordic grid.
- **The peak of summer 2022.** Simulated prices are still too low, by about 25% in Germany and a third in France from July to September. We use one monthly gas price and leave out start-up costs and market power. These are likely reasons, not tested ones.
- **Poland.** Simulated prices in 2022 are about 26% too high.

## What this means for the results
The simulated market is close enough to be useful, but it is not the real one. We compare simulations with each other, and there the true effect is known.

## Run it again
Set up as described in the [README](../README.md#run-it), then:

```
python -m grid_spillovers.download
python -m grid_spillovers.inputs
python -m grid_spillovers.compare 2021
python -m grid_spillovers.compare 2022
python -m grid_spillovers.compare 2022 first
python -m grid_spillovers.figure_prices
```
