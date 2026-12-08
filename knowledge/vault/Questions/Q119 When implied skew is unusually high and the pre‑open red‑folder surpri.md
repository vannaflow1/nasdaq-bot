---
tags: [question, curiosity]
asked: 2026-12-08
---
# When implied skew is unusually high and the pre‑open red‑folder surprise is unusually negative, does NASDAQ‑100 more often suffer an intra‑day crash (open‑to‑close return < –1%)?
Volta asked this itself. Inspired by: Volta's own question (inspired by: Momentum Crashes in China: Predicting Crash States with Fina; A Regime-Adaptive Fractional-Order Neural Stochastic 

Answer formula: `y_return < -0.01`
Predictor: `(rank(skew, 252) > 0.8) and (rank(k_red_surprise, 252) < 0.2)`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: happens on 44% of 2907 sessions (2014-19: 44%, 2020-25: 44%). Predictor: lowest-fifth days 48% vs highest-fifth 41%, skill -0.2% vs the base rate, better in 3/9 unseen years

Part of [[Questions Volta asked]]