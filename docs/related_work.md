# Related work

Checked on 25 December 2026 with web searches. Papers marked * were opened and read in part. The others are known only from search results and must be read before they are cited in a report.

## What already exists
| Work | What it did | What we take from it |
|---|---|---|
| [PyPSA-Eur](https://github.com/PyPSA/pypsa-eur) | Open model of the European energy system | Data sources, and PyPSA as a check on our model |
| [PyPSA-Eur Backcast](https://github.com/open-energy-transition/pypsa-eur-backcast)* | Simulates day-ahead prices per bidding zone for 2019 to 2024, including the Iberian cap | Its published hourly data. We do not claim a better price model |
| [Karkossa et al. 2026](https://arxiv.org/abs/2606.16486)* | Tests PyPSA-Eur against real prices for 2020 to 2024; notes that Spain departs from the model once the cap starts | Evidence on how accurate such models are |
| [Haro Ruiz, Schult and Wunder 2024](https://www.econstor.eu/bitstream/10419/283618/1/188124461X.pdf)* | Synthetic control for the Iberian cap, about -40%; excludes France because it may be affected | The main comparison (E4) and question 3 |
| [Lou et al. 2025](https://www.jbs.cam.ac.uk/wp-content/uploads/2025/06/eprg-wp2513.pdf)* | Simulates the Iberian market, -35.3% | A second published number |
| [Hidalgo-Pérez et al. 2024](https://doi.org/10.1016/j.enpol.2024.114092), [working paper](https://www.esade.edu/ecpol/wp-content/uploads/2023/11/20231127_WP_tope.pdf) | Effects of the cap, including exports to France | Evidence that the policy crossed the border |
| [Guo and Newbery](https://www.iaee.org/ej/ejexec/ej44-1-Newbery-exsum.pdf) | British carbon tax raised French and Dutch prices | A second real case of spillover |
| [Cao and Dowd 2019](https://arxiv.org/abs/1902.07343) | Synthetic control when comparison units are affected | A possible correction to test later |
| [Mealli and Viviens 2025](https://arxiv.org/abs/2512.21176)* | Shows that the estimate is the effect on the treated minus the effect on the comparison group | The error split in the plan |
| [Munro, Wager and Xu](https://arxiv.org/abs/2109.11647) | Treatment effects when prices link everyone | Theory for spillovers through a market |

## What we did not find
No study was found that uses a power market model with a known true effect to test these comparisons across European countries. The searches covered simulated markets with difference-in-differences or synthetic control, the Iberian cap, cross-border spillovers and interference in markets.

This is a limited search, not proof. The project does not call itself new. The safe wording is: "We did not find a study that does this."
