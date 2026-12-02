---
tags: [question, curiosity]
asked: 2026-12-02
---
# On days when the short‑term IV term structure is steep (term > 1.2) and the overnight gap is positive (k_gap > 0), does Nasdaq‑100 tend to post a higher return in the final hour of trading?
Volta asked this itself. Inspired by: Volta's own question (inspired by: Earnings Announcement Timing and Investor Reactions in Volat; A Hierarchical Reinforcement Learning Framework for I

Answer formula: `y_last_hour_return`
Predictor: `where(term>1.2, 1, 0) * where(k_gap>0, 1, 0)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average -0.000575, median 0.012 over 2907 sessions (2014-19: 0.00489, 2020-25: -0.00593). Predictor: lowest-fifth days 0.00544 vs highest-fifth 0.00267, skill -0.1% vs the base rate, better in 3/9 unseen years

Part of [[Questions Volta asked]]