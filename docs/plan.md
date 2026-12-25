# Plan

Written on 25 December 2026, before any real data was downloaded and before any real-data result. Later changes are added at the end with a date and a reason.

## Question
A country introduces an energy policy. A study compares its electricity price with prices in other countries. Those countries are connected to the same grid, so the policy moves their prices too.

1. How much of the policy's true price effect does the comparison find?
2. Does this depend on how strongly the country is connected?
3. Does leaving out the direct neighbours solve it?

Question 3 comes from a real study. Haro Ruiz, Schult and Wunder (2024) measured the gas price cap in Spain and Portugal and left France out of the comparison, because the cap may have changed French prices.

## Market model
- **Area and time:** ENTSO-E bidding zones, hourly, January 2021 to June 2023, solved one week at a time.
- **Decision:** the cheapest way to meet demand in every zone and hour.
- **Fixed at observed values:** demand, wind, solar, nuclear, run-of-river hydro and other must-run output.
- **Chosen by the model:** gas, hard coal, lignite and oil plants, reservoir and pumped hydro, and flows between zones.
- **Plant cost:** (fuel price + CO2 price x emission factor) / efficiency.
- **Reservoir hydro:** each week uses the observed weekly energy, placed freely within the week.
- **Border limits:** published transfer capacities. Where none are published, the 99th percentile of the border's observed hourly exchange in that year, per direction.
- **Price:** the cost of supplying one more MWh in that zone and hour (the dual value of the balance equation).
- **Implementation:** our own linear program, checked against PyPSA on the same small case.

## Is the model good enough?
Simulated prices with the real Iberian cap switched on are compared with observed prices for 2022. Both conditions must hold:

- median correlation of daily prices across zones of at least 0.70;
- median absolute error of monthly mean prices across zones of at most 25%.

If either fails, the results are still reported, but as results for a simplified grid and not for the real one.

## Policy and true effect
- **Policy:** the Iberian rule. From 15 June 2022, power plants pay at most 40 EUR/MWh for gas, 45 from 14 December 2022, then 5 more each month.
- **Who gets it:** each country in turn, and Spain and Portugal together. No other country has it in that run.
- **True effect:** mean price with the policy minus mean price without it, July 2022 to June 2023.
- A country is left out if its true effect is smaller than 2 EUR/MWh, because a share of almost nothing means little. The countries left out are listed.

## Comparisons tested
All use weekly mean simulated prices. The weeks from January 2021 to 14 June 2022 are the period before the policy.

| Name | Compared with |
|---|---|
| E1 | Average of direct neighbours, difference-in-differences |
| E2 | Average of all other countries, difference-in-differences |
| E3 | Synthetic control from all other countries |
| **E4 (main)** | Synthetic control without direct neighbours |

## Splitting the error
For all four, estimate = true effect - spillover + ordinary difference.

- **Spillover:** the policy's effect on the comparison countries, with the same weights.
- **Ordinary difference:** what the method reports when there is no policy at all.

The weights use only the period before the policy, so this split is exact. A test checks it.

## Main result and expectations
**Main number:** share of the true effect that remains after the spillover, (true effect - spillover) / true effect, for E4 in each country.

- **H1:** the share is lower in better connected countries. Connection = (import + export limits) / mean demand. Measured by Spearman's rank correlation across countries.
- **H2:** leaving out neighbours (E4 against E3) reduces the spillover but does not remove it.
- **H3:** Iberia is weakly connected, so its spillover under E4 is below 10% of the true effect. This would support the choice made by Haro Ruiz et al.

Results against these expectations are reported in the same way as results for them.

## Checks, all reported
1. Border limits x0.5, x1.5 and x2.
2. Reservoir hydro fixed at its observed hourly output.
3. A 20% gas subsidy instead of the cap.
4. Demand that falls by 0.5% when the price rises by 10%.
5. Daily and monthly mean prices instead of weekly.

## Next to published numbers
The model's effect for Iberia is shown beside published estimates: about -40% (Haro Ruiz et al. 2024) and -35.3% (Lou et al. 2025). Periods and methods differ, so agreement or disagreement is not a test of those studies.

## Order of work
1. Data, market model and the check against real prices.
2. Policy runs, the four comparisons and the checks.
3. Map of Europe coloured by how much of the true effect a comparison finds, and an interactive page.
4. Only after that, as separate and clearly labelled simulated scenarios: EV charging, home batteries and factories that shift their work.

## Limits known now
- One price per zone hides bottlenecks inside countries.
- Plants bid their cost. Real prices also contain market power and start-up costs.
- Observed wind, nuclear and run-of-river output cannot react to the policy.
- Gas prices are taken as given, so a policy that raises gas demand does not raise the gas price.
- Border limits without published values are estimates.
- Results describe one period with extreme gas prices.

## Seen before writing this plan
- The prototype on invented data. H1 is therefore partly informed by it.
- Published descriptions of other models' accuracy, which guided the two thresholds.

---

## Additions of 25 December 2026
Written after downloading and inspecting the data, and before comparing any simulated price with an observed one. While inspecting the data I saw the yearly mean of the observed prices in each zone.

**Development and test.** The model may be changed after comparing it with prices of **2021**. Prices of **2022** are then compared once, with the thresholds above. Any change after that is reported as such.

**How the two thresholds are calculated.** Zones with observed prices, without duplicates. Correlation: daily mean prices of 2022, one value per zone, then the median. Error: |simulated - observed| / observed for each monthly mean, averaged over the 12 months of a zone, then the median across zones.

**Details the plan left open**

| Topic | Rule | Reason |
|---|---|---|
| Missing hours | Gaps up to 24 hours are interpolated. Longer gaps, and zones that report nothing (Great Britain, Albania, southern Sweden in 2021), use the output simulated by PyPSA-Eur Backcast | Not in the ENTSO-E data |
| Unreported output | Demand minus reported output minus net imports, averaged per month and hour of the day, is added as fixed output. Pumping is estimated from turbine output / 0.75 | Several countries report only part of their output. Dutch solar, for example, is almost absent |
| Border limits | The source fills unpublished limits in Central Europe with the month's largest exchange. These are found by that pattern and replaced by the 99th percentile, as planned | A limit copied from the flow would hide spillovers |
| Coal and lignite plants | At most the month's highest observed output | Outages and coal shortages |
| All fossil plants | At least the month's lowest observed output | Heat supply and similar duties |
| Efficiency | Listed value, otherwise estimated from the construction year with the PyPSA-Eur rule | Only a few plants have a listed value |
| Plant classes | 6 gas, 4 coal, 3 lignite and 2 oil classes per zone, by efficiency | Keeps the program small |
| Pumped hydro | Highest observed output, 8 hours of storage, 75% efficiency | Storage size is an assumption |
| Too much or too little power | Surplus can be thrown away for free, so prices are never negative. A shortage costs 4,000 EUR/MWh | Keeps every week solvable |
| Fuel prices | One monthly price for all zones: World Bank gas, South African coal and Brent oil. Lignite is constant | No daily or national prices in the data |

**One more source.** The World Bank prices are in US dollars. The monthly euro exchange rates come from the European Central Bank and are stored in `data/ecb_usd_per_eur.csv`.

**Result of the test (25 December 2026).** Passed: 0.704 and 19.7%. Details are in [model_check.md](model_check.md).

**Decided after the test and before any policy run**
- A country with several zones gets one price, the mean of its zones weighted by demand.
- The model fails in northern Norway and northern Sweden. The main result keeps both countries, as planned. An extra check (6) leaves both out, as countries with the policy and as comparison countries, and is reported next to the main result.

**Change after the test (25 December 2026).** Oil plants are now limited to the month's highest observed output, like coal and lignite. Before, German oil plants replaced gas in summer 2022 and produced more than ten times their reported output. The change was made after seeing the 2022 comparison and before any policy run. The model with free oil plants becomes extra check 7. From here on the model is not changed any more.

## Second additions of 25 December 2026
Written before any policy run on real data.

- **Countries:** 33, plus Spain and Portugal together. The runs without a policy have no cap anywhere, also not in Iberia.
- **Neighbours:** countries joined by at least one line or sea cable in the model.
- **Period before:** 1 January 2021 to 12 June 2022. The week in which the policy starts is left out, because the model solves it as one piece and the policy could change its first two days.
- **Period after:** 1 July 2022 to 30 June 2023, as planned. All means are over hours, so weekly, daily or monthly data (check 5) only change the synthetic control weights.
- **Average of other countries (E1, E2):** every country counts the same.
- **Synthetic control (E3, E4):** weights are at least zero and add up to one, and minimise the squared distance to the price before the policy. No other variables are used.
- **Connection (H1):** limits towards other countries, July 2022 to June 2023. Spain and Portugal together are not counted in the rank correlation, because each is already in it alone.
- **Check 4:** the reaction to the price is built from small steps of demand around the demand and price without the policy. Prices below 10 EUR/MWh count as 10.
- **Check 6** also leaves Norway and Sweden out of the averages and the synthetic controls.

**Added after the policy runs (25 December 2026).** The planned check with other border limits showed that the answer depends on them. Two things were added, and are marked as added in [results.md](results.md): a run with limits x0.75, and a comparison of how often neighbours have the same price in reality and in the model. The model and the main result were not changed.
