# When countries share a power grid, is the neighbour still a fair comparison?

**Status: the market model works and has been checked against real prices. The policy comparison comes next, so there is no answer to the question yet.**

Studies often measure an energy policy by comparing the country that has it with countries that do not. European grids are connected, so a policy in one country also changes prices next door. This project measures how much that distorts the comparison.

It uses a model of the European electricity market. In a model the policy can be switched on and off under the same weather, so its true effect is known. Standard statistical methods are then given only the prices, and their answer is compared with the truth.

- [Plan](docs/plan.md), committed before any real data was downloaded. Later additions are dated
- [Model check](docs/model_check.md): simulated against real prices, with what goes wrong
- [Related work](docs/related_work.md) that this builds on
- [Data files](data/sources.csv) and their licences. The raw files are not in this repository. Euro exchange rates come from the European Central Bank ([file](data/ecb_usd_per_eur.csv))
- [Prototype](prototype/README.md) on invented data
