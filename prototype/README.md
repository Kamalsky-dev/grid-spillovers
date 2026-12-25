# Prototype on invented data

This tests the idea and says nothing about real countries. It has 28 invented countries and 4 invented weeks. One country at a time (three in turn) gets 40% cheaper gas for its power plants. The weather is the same with and without the policy, so the only error is the effect on the neighbours.

| Border capacity | True price change, EUR/MWh | Change in neighbours | Comparison reports | Share of the true effect |
|---|---|---|---|---|
| x0.1 | -32.4 | -0.7 | -31.7 | 98% |
| x0.5 | -29.0 | -2.6 | -26.4 | 91% |
| x1 | -20.5 | -2.8 | -17.7 | 86% |
| x2 | -5.2 | -2.0 | -3.2 | 62% |
| x4 | -1.3 | -1.2 | -0.1 | 10% |

Run `python prototype/policy.py` (about 20 seconds, needs numpy and scipy). The saved output is in `output.txt`.
