---
tags: [question, curiosity]
asked: 2026-12-06
---
# On days when the implied skew is high (skew > 0.6) and the overnight gap is positive (k_gap > 0), does Nasdaq‑100 tend to hit the overnight high within the first hour of trading?
Volta asked this itself. Inspired by: Volta's own question (inspired by: ORS FXNet a reinforcement learning assisted dual phase LSTM ; Large deviations for integrated exponentials of Gauss

Answer formula: `where(y_took_overnight_high and (y_high_minute <= 60), 1, 0)`
Predictor: `(skew > 0.6) and (k_gap > 0)`

[[TRANSLATION FAILED]] - TRANSLATION FAILED - formula gives too little usable data

Part of [[Questions Volta asked]]