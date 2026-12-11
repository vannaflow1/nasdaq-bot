---
tags: [question, curiosity]
asked: 2026-12-11
---
# What is the mean and distribution of NQ's first‑30‑minute return on days when the implied‑volatility change between the previous close and the open exceeds 0.5% (proxy for high vanna)?
Volta asked this itself. Inspired by: Volta's self-check: Quantify the early‑session bias when dealer vanna is high to see if a reversal edge exists.

Answer formula: `y_first30_return`
Predictor: `abs(iv30 - lag(iv30, 1)) > 0.005`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.00915, median 0.0259 over 2907 sessions (2014-19: 0.00799, 2020-25: 0.0103). Predictor: lowest-fifth days 0.0178 vs highest-fifth -0.0189, skill -0.1% vs the base rate, better in 4/9 unseen years

Part of [[Questions Volta asked]]