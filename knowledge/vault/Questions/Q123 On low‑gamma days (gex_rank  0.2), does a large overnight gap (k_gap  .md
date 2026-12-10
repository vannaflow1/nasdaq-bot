---
tags: [question, curiosity]
asked: 2026-12-10
---
# On low‑gamma days (gex_rank < 0.2), does a large overnight gap (|k_gap| > 20‑day average NY range) lead to a disproportionately large first‑hour range?
Volta asked this itself. Inspired by: Volta's own question (inspired by: The Consensus Trap: LLM-Driven Algorithmic Trading, Crowding; Integrating High-Frequency Realized Measures Into ASH

Answer formula: `y_first_hour_range / k_on_range`
Predictor: `where(gex_rank < 0.2 and abs(k_gap) > k_range20, 1, 0)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.961, median 0.851 over 2907 sessions (2014-19: 1, 2020-25: 0.922). Predictor: lowest-fifth days 0.931 vs highest-fifth 1.01, skill -2.0% vs the base rate, better in 6/9 unseen years

Part of [[Questions Volta asked]]