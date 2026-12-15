---
tags: [question, curiosity]
asked: 2026-12-15
---
# When dealer vanna is in its top 10 % of the past year, is the first‑30‑minute return more likely to be opposite in sign to the open‑to‑close return, especially when gex_rank < 0.2?
Volta asked this itself. Inspired by: Volta's self-check: To verify the hypothesised vanna‑spike reversal mechanism and get a directional signal for low‑gamma sessions.

Answer formula: `y_first30_return`
Predictor: `rank(vanna,252) > 0.9 and gex_rank < 0.2`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.00915, median 0.0259 over 2907 sessions (2014-19: 0.00799, 2020-25: 0.0103). Predictor: lowest-fifth days 0.00662 vs highest-fifth -0.0159, skill -0.1% vs the base rate, better in 2/9 unseen years

Part of [[Questions Volta asked]]