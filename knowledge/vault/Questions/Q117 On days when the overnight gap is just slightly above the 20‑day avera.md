---
tags: [question, curiosity]
asked: 2026-12-07
---
# On days when the overnight gap is just slightly above the 20‑day average NY range (k_gap > k_range20 × 0.01 but ≤ k_range20 × 0.02), does the total NY session range increase disproportionately (i.e., y_range / k_range20 is significantly larger than on days with a similar but smaller gap)?
Volta asked this itself. Inspired by: Volta's own question (inspired by: Transport phenomena in nanofluidics; VolSDEFactor: Learning Symbolic Factors for Stochastic Volat)

Answer formula: `y_range / k_range20`
Predictor: `where(k_gap > 0.01 * k_range20 and k_gap <= 0.02 * k_range20, k_gap / k_range20)`

[[TRANSLATION FAILED]] - TRANSLATION FAILED - TypeError: <lambda>() missing 1 required positional argument: 'b'

Part of [[Questions Volta asked]]