---
tags: [question, curiosity]
asked: 2026-12-24
---
# Does the change in the ATM put‑call IV spread from yesterday's close to today's open predict the sign of NQ returns in the first 30 minutes?
Volta asked this itself. Inspired by: Volta's self-check: Test whether daily movement in ATM put‑call IV spread signals intraday NQ direction after the open, capturing dealer skew pressure

Answer formula: `y_first30_return`
Predictor: `pc_atm_iv - lag(pc_atm_iv, 1)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.00915, median 0.0259 over 2907 sessions (2014-19: 0.00799, 2020-25: 0.0103). Predictor: lowest-fifth days -0.00487 vs highest-fifth 0.048, skill +0.1% vs the base rate, better in 6/9 unseen years

Part of [[Questions Volta asked]]