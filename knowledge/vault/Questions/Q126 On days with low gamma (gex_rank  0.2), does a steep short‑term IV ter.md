---
tags: [question, curiosity]
asked: 2026-12-12
---
# On days with low gamma (gex_rank < 0.2), does a steep short‑term IV term‑structure (iv30 - iv60) predict the sign of the first‑15‑minute return?
Volta asked this itself. Inspired by: Volta's self-check: To verify whether a steep short‑term IV term‑structure interacts with low gamma to generate a directional bias in the first 15 min

Answer formula: `y_first15_return`
Predictor: `where(gex_rank < 0.2, iv30 - iv60, 0)`

[[TRANSLATION FAILED]] - TRANSLATION FAILED - unknown column 'iv60'

Part of [[Questions Volta asked]]