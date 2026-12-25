# Results

**Is it enough to leave out the neighbours? It works for Spain and Portugal, the case studied in reality. In many other countries it does not, and how much is lost depends on how tightly the grid is connected.**

- With the border limits we planned, 68% of the true effect is left in a typical country.
- Our simulated grid turned out to be more tightly connected than the real one. With limits closer to reality, 83 to 93% is left.
- Some countries stay difficult. With limits at three quarters, 31% is left in Serbia, 32% in Romania and 56% in France.

![Share of the true effect left after the spillover](figures/map.png)

## The experiment
One country at a time gets a gas price cap for its power plants. The model gives prices with and without the cap, so the true effect is known. Four common comparisons then get only the prices. The rules were committed before the first run ([plan](plan.md)). This section and the next use the border limits as planned.

The cap has an effect of at least 2 EUR/MWh in 27 of 33 countries. Albania, Bosnia and Herzegovina, Kosovo, Montenegro, Slovenia and Switzerland burn little or no gas for power and are left out.

| Comparison | Share of the true effect left after the spillover | Typical distance of the full estimate from the truth |
|---|---|---|
| Direct neighbours | 46% | 58% |
| All other countries, equal weights | 79% | 49% |
| Synthetic control, all countries | 43% | 57% |
| **Synthetic control without neighbours (main)** | **68%** | **32%** |

Values are medians across the 27 countries. The spillover is only one part of the error. The other part is the ordinary difference: prices would have moved apart also without the policy. This is why equal weights look good in the first column and poor in the second.

## What we expected
| Expectation, written before the runs | Result |
|---|---|
| **H1.** Less is found in better connected countries | Yes, but the link is moderate: rank correlation -0.41 (p = 0.033) |
| **H2.** Leaving out neighbours reduces the spillover but does not remove it | Yes. It is smaller in 25 of 27 countries, but in 21 of 27 it is still more than 10% of the true effect |
| **H3.** For Spain and Portugal the spillover is below 10% | Yes, 4%. This supports leaving out France, as Haro Ruiz et al. (2024) did |

![Synthetic control with and without neighbours](figures/neighbours.png)

## Why leaving out neighbours is not enough
The effect does not stop at the border. A cap in Germany lowers the German price by 60 EUR/MWh. In Austria, which has no cap in that run, the price falls by 52. In Romania, which has no common border with Germany, it falls by 47.

A synthetic control looks for countries whose price moved most like the price of the country with the policy. On a shared grid, these are often the countries that the policy reaches most. For Romania it chooses North Macedonia (95% of the weight), which is not a direct neighbour. The two prices are almost the same with and without the policy, and only 5% of the true effect is left.

We noticed this pattern after the runs: the better the match before the policy, the less of the effect is left (rank correlation between the error of the match and the share left: 0.58 for the main comparison). It was not one of the planned expectations.

## Spain and Portugal
| | Effect on the price |
|---|---|
| This model, true effect | -49% (-110 EUR/MWh) |
| Haro Ruiz et al. 2024, real prices | about -40% |
| Lou et al. 2025, real prices | -35.3% |

Periods and methods differ, so this is only for orientation. The main comparison estimates -104 EUR/MWh, close to the true -110.

## Does the answer depend on our choices?
**Yes, on one of them: the size of the border limits.**

![Share left for five sizes of the border limits](figures/grid_strength.png)

| Check | Share left, typical country | Spillover over 10% of the effect | H1: rank correlation (p) | Spillover for Spain and Portugal |
|---|---|---|---|---|
| **Main** | **68%** | 21 of 27 | -0.41 (0.033) | 4% |
| 1. Border limits x0.5 | 93% | 9 of 28 | -0.27 (0.171) | 1% |
| 1. Border limits x1.5 | 31% | 22 of 25 | -0.41 (0.042) | 3% |
| 1. Border limits x2 | 9% | 20 of 22 | -0.61 (0.003) | 10% |
| 2. Reservoir hydro fixed | 69% | 21 of 26 | -0.39 (0.048) | 3% |
| 3. Gas subsidy of 20% | 81% | 8 of 14 | -0.29 (0.318) | 4% |
| 4. Demand reacts to the price | 73% | 20 of 26 | -0.41 (0.038) | 3% |
| 5. Daily prices | 60% | 22 of 27 | -0.44 (0.023) | 4% |
| 5. Monthly prices | 67% | 21 of 27 | -0.39 (0.045) | 1% |
| 6. Without Norway and Sweden | 69% | 19 of 25 | -0.48 (0.016) | 4% |
| 7. Oil plants not limited | 74% | 19 of 25 | -0.28 (0.180) | 4% |
| *Added later:* border limits x0.75 | 83% | 21 of 27 | -0.52 (0.005) | 2% |

- **H1** points the same way in every check, but in three of the ten planned checks it is too weak to be sure.
- **H2** holds in every check: leaving out neighbours reduces the spillover in most countries, and a rest remains in many.
- **H3** holds in every check. With double limits the spillover is 9.5%, just under our 10%.
- With half the limits, some northern zones run short of power in the model, so their numbers there are less reliable.

### Which border limits are realistic?
This check was not planned. We added it because the answer depends on the limits. If the line between two zones is not full, their prices are equal. So we counted how often neighbours had the same price in 2022, across 71 borders.

| | Real prices | x0.5 | x0.75 | As planned | x1.5 | x2 |
|---|---|---|---|---|---|---|
| Hours with the same price (within 1 EUR/MWh) | **45%** | 48% | 59% | 67% | 81% | 89% |

The planned limits connect the grid too tightly. One likely reason is that we give each border in Central Europe its own limit, while in reality these borders share the same lines and cannot all be full at once. Real prices fit best with limits of about half to three quarters. We tried eight versions of this count, with tolerances from 1 to 20 EUR/MWh, and with and without Switzerland and Serbia, which are not part of the common price auction. In six of them the real value lies between half and three quarters. In the other two it is at or just below half, by up to 3 percentage points.

The model itself was not changed after this check. [All borders](../results/coupling_2022.csv), [other tolerances](../results/coupling_tolerance.csv).

## Limits
- The planned border limits are too generous, so the planned numbers exaggerate the spillover (see above).
- These are simulated prices. The model follows real prices well in most countries but not in northern Norway and Sweden, and the peak of summer 2022 is too low ([model check](model_check.md)).
- Synthetic controls here use only prices. A real study can add other information.
- The gas price is fixed. In reality, a cap can raise gas demand and the gas price for everyone.
- The result is for one policy in one unusual period. After February 2023 gas is cheaper than the cap and the cap does nothing.
- The neighbours are those in the model. France and Germany are neighbours; Romania and Germany are not.

## Files
[All estimates](../results/estimates.csv), [summary](../results/summary.csv), [effect of each policy on each country](../results/effects.csv), [synthetic control weights](../results/synthetic_weights.csv).

Set up as described in the [README](../README.md#run-it), then:

```
python -m grid_spillovers.policy
python -m grid_spillovers.estimate
python -m grid_spillovers.coupling 0.5     # then the same with 0.75, 1, 1.5 and 2
python -m grid_spillovers.coupling
python -m grid_spillovers.figure_results
```
