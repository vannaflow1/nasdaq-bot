---
tags: [question, curiosity]
asked: 2026-12-20
---
# Do extreme changes in the daily vanna proxy predict the sign of the next 5‑minute (approximated by first‑15‑minute) return?
Volta asked this itself. Inspired by: Volta's self-check: To verify whether a positive (or negative) 5‑minute vanna spike predicts the sign of the next price move, providing a mechanistic 

Answer formula: `y_first15_return > 0`
Predictor: `abs(lag(vanna,1) - vanna) > rank(abs(lag(vanna,1) - vanna), 252)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: happens on 52% of 2907 sessions (2014-19: 52%, 2020-25: 52%). Predictor: lowest-fifth days 52% vs highest-fifth 48%, skill -0.4% vs the base rate, better in 6/9 unseen years

Part of [[Questions Volta asked]]