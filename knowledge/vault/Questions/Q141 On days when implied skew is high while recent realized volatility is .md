---
tags: [question, curiosity]
asked: 2026-12-19
---
# On days when implied skew is high while recent realized volatility is low (a potential volatility‑regime shift), does Nasdaq‑100 produce a larger first‑hour return?
Volta asked this itself. Inspired by: Volta's own question (inspired by: Decentralization of Governance and Development; Regime-switching seasonal stochastic volatility for commodit)

Answer formula: `y_first_hour_return`
Predictor: `skew * (iv30 / (rv20 + 1e-6))`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.00772, median 0.0202 over 2907 sessions (2014-19: 0.00451, 2020-25: 0.0109). Predictor: lowest-fifth days -0.000227 vs highest-fifth -0.017, skill -0.1% vs the base rate, better in 3/9 unseen years

Part of [[Questions Volta asked]]