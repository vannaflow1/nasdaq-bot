---
tags: [question, curiosity]
asked: 2026-12-08
---
# On low‑GEX days (gex_rank < 0.2), how strongly does the first‑15‑minute return predict the full‑day high‑low range?
Volta asked this itself. Inspired by: Volta's self-check: Validate whether the first‑15‑minute return itself carries predictive power for the daily range on low‑GEX days, a pattern hinted 

Answer formula: `corr(y_first15_return, y_range)`
Predictor: `where(gex_rank < 0.2, 1, 0)`

[[TRANSLATION FAILED]] - TRANSLATION FAILED - not allowed: Call(func=Name(id='corr', ctx=Load()), args=[Name(id='y_firs

Part of [[Questions Volta asked]]