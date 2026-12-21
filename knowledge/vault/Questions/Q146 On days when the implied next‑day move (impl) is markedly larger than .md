---
tags: [question, curiosity]
asked: 2026-12-21
---
# On days when the implied next‑day move (impl) is markedly larger than the 20‑day realized volatility (rv20), does Nasdaq‑100 tend to realize a higher intraday volatility than the walk‑forward HAR‑CJ + options forecast (k_rvfc_vol)?
Volta asked this itself. Inspired by: Volta's own question (inspired by: How does the variance reduction effectiveness of variance sw; State Dependence of the Implied Historical Volatility

Answer formula: `y_rv_vol / k_rvfc_vol`
Predictor: `impl / rv20`

[[NOT CONFIRMED]] - NOT CONFIRMED on my data: FACT: average 1.04, median 0.985 over 2648 sessions (2014-19: 1.03, 2020-25: 1.04). Predictor: lowest-fifth days 1.02 vs highest-fifth 1.08, skill +0.4% vs the base rate, better in 7/9 unseen years

Part of [[Questions Volta asked]]