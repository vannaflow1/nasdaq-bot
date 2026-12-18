---
tags: [question, curiosity]
asked: 2026-12-18
---
# On days when an event‑driven implied move is expected (event_prem > 1) and the overnight gap is negative, does the market tend to continue the gap direction after the close (i.e., is the end‑of‑day continuation measure y_eod_cont typically positive)?
Volta asked this itself. Inspired by: Volta's own question (inspired by: Option-Implied Risk Premia and Cryptocurrency Market Regimes; Evaluating Relative Strength Index and Bollinger Band

Answer formula: `y_eod_cont`
Predictor: `where(event_prem > 1 and k_gap < 0, 1, 0)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.00836, median 0 over 2859 sessions (2014-19: 0.00798, 2020-25: 0.00873). Predictor: lowest-fifth days 0.0656 vs highest-fifth -0.0048, skill -0.6% vs the base rate, better in 2/9 unseen years

Part of [[Questions Volta asked]]