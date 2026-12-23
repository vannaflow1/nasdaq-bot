---
tags: [question, curiosity]
asked: 2026-12-23
---
# On days when the Asian overnight range is unusually narrow (less than half the 20‑day average NY range) but a large event‑driven move is priced in (event_prem > 1), does the NY open gap tend to get filled by the close?
Volta asked this itself. Inspired by: Volta's own question (inspired by: An Analytical Smile-Based Approximation to Volatility Swaps ; Quantitative Techniques for Financial Risk Management

Answer formula: `y_gap_filled`
Predictor: `(k_asia_range < 0.5 * k_range20) * (event_prem > 1)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: happens on 63% of 2808 sessions (2014-19: 63%, 2020-25: 62%). Predictor: lowest-fifth days 62% vs highest-fifth 62%, skill -0.5% vs the base rate, better in 3/9 unseen years

Part of [[Questions Volta asked]]