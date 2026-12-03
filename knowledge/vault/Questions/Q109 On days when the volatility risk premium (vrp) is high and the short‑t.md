---
tags: [question, curiosity]
asked: 2026-12-03
---
# On days when the volatility risk premium (vrp) is high and the short‑term IV term structure is steep (term > 1.1), does Nasdaq‑100 produce a larger first‑hour return relative to its typical 20‑day average range?
Volta asked this itself. Inspired by: Volta's own question (inspired by: Marked INAR model and the rough Hawkes--Heston limit; Earnings Announcement Timing and Investor Reactions in Volat)

Answer formula: `y_first_hour_return / k_range20`
Predictor: `vrp * (term > 1.1)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.00311, median 0.0157 over 2906 sessions (2014-19: 0.00253, 2020-25: 0.00368). Predictor: lowest-fifth days -0.0128 vs highest-fifth 0.0227, skill -0.4% vs the base rate, better in 4/9 unseen years

Part of [[Questions Volta asked]]