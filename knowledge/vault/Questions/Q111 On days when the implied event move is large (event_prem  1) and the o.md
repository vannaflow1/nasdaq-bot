---
tags: [question, curiosity]
asked: 2026-12-04
---
# On days when the implied event move is large (event_prem > 1) and the overnight gap is negative (k_gap < 0), does Nasdaq‑100 tend to post a positive first‑hour return?
Volta asked this itself. Inspired by: Volta's own question (inspired by: Marked INAR model and the rough Hawkes--Heston limit; Earnings Announcement Timing and Investor Reactions in Volat)

Answer formula: `y_first_hour_return`
Predictor: `(event_prem > 1) * (k_gap < 0)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.00772, median 0.0202 over 2907 sessions (2014-19: 0.00451, 2020-25: 0.0109). Predictor: lowest-fifth days -0.00408 vs highest-fifth 0.00143, skill -0.3% vs the base rate, better in 5/9 unseen years

Part of [[Questions Volta asked]]