---
tags: [question, curiosity]
asked: 2026-12-23
---
# Do the largest daily vanna values (top 5% of absolute vanna) predict a statistically significant price move in the first 15 minutes of the next session, and does the sign of the vanna spike correlate with the direction of that move?
Volta asked this itself. Inspired by: Volta's self-check: To test whether intraday vanna spikes have a consistent directional bias that can be exploited for short‑term NQ trades.

Answer formula: `y_first15_return`
Predictor: `abs(vanna)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.00116, median 0.0103 over 2907 sessions (2014-19: 0.0119, 2020-25: -0.00937). Predictor: lowest-fifth days -0.00303 vs highest-fifth -0.00016, skill -0.5% vs the base rate, better in 4/9 unseen years

Part of [[Questions Volta asked]]