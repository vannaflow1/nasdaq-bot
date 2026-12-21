---
tags: [question, curiosity]
asked: 2026-12-21
---
# Does an increase in daily ATM put‑call IV spread (puts cheaper than calls) forecast a negative 15‑minute return?
Volta asked this itself. Inspired by: Volta's self-check: If a rapid rise in implied skew (calls cheaper than puts) reflects market fear, it may herald a short‑term downside move; testing 

Answer formula: `y_first15_return`
Predictor: `lag(pc_atm_iv, 1) - pc_atm_iv`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.00116, median 0.0103 over 2907 sessions (2014-19: 0.0119, 2020-25: -0.00937). Predictor: lowest-fifth days -0.00623 vs highest-fifth 0.000751, skill -0.0% vs the base rate, better in 6/9 unseen years

Part of [[Questions Volta asked]]