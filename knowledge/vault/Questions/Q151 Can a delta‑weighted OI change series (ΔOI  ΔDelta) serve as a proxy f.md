---
tags: [question, curiosity]
asked: 2026-12-24
---
# Can a delta‑weighted OI change series (ΔOI * ΔDelta) serve as a proxy for intraday dealer net flow and predict short‑term NQ moves?
Volta asked this itself. Inspired by: Volta's self-check: Create a synthetic intraday option flow proxy using changes in open interest weighted delta, to approximate dealer net demand with

Answer formula: `y_rth_relvol`
Predictor: `sum(delta * (oi - lag(oi,1))) over strikes within 5% ATM`

[[TRANSLATION FAILED]] - TRANSLATION FAILED - SyntaxError: invalid syntax (<unknown>, line 1)

Part of [[Questions Volta asked]]