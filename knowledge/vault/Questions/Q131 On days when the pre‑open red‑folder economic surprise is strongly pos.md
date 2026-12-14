---
tags: [question, curiosity]
asked: 2026-12-14
---
# On days when the pre‑open red‑folder economic surprise is strongly positive (k_red_surprise > 1), does the Nasdaq‑100 achieve a larger proportion of its first‑hour range on the upside (i.e., does the high‑minus‑open move make up a bigger share of the first‑hour range) compared to other days?
Volta asked this itself. Inspired by: Volta's own question (inspired by: Forecasting Bitcoin Return Distributions with Hidden Markov ; Evaluating Relative Strength Index and Bollinger Band

Answer formula: `y_up_from_open / y_first_hour_range`
Predictor: `where(k_red_surprise > 1, 1, 0)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 0.915, median 0.826 over 2907 sessions (2014-19: 0.907, 2020-25: 0.924). Predictor: lowest-fifth days 0.947 vs highest-fifth 0.913, skill -0.1% vs the base rate, better in 4/9 unseen years

Part of [[Questions Volta asked]]