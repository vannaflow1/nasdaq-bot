---
tags: [question, curiosity]
asked: 2026-12-25
---
# On days when the zero‑vanna implied volatility approximation (iv30 × (1 - 0.5 × skew)) is higher than the plain 30‑day ATM implied volatility, does the realized intraday volatility (y_rv_vol) tend to be larger than the forecasted vol from iv30 alone?
Volta asked this itself. Inspired by: Volta's own question (inspired by: An Analytical Smile-Based Approximation to Volatility Swaps ; Public News and the Term Structure of Option-Implied 

Answer formula: `y_rv_vol / iv30`
Predictor: `where(iv30 * (1 - 0.5 * skew) > iv30, 1, 0)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 4.34, median 4.08 over 2907 sessions (2014-19: 4.31, 2020-25: 4.36). Predictor: lowest-fifth days 5.03 vs highest-fifth 3.8, skill -1.9% vs the base rate, better in 3/9 unseen years

Part of [[Questions Volta asked]]