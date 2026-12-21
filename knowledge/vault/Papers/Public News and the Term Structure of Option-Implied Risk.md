---
tags: [paper]
relevance: 3
read: 2026-12-20
---
# Public News and the Term Structure of Option-Implied Risk
★★★☆☆  ·  OpenAlex  ·  [source](https://www.researchsquare.com/article/rs-12059132/v1.pdf?c=1797452455000)

## What Volta learned
Option-implied variance, skewness and kurtosis for S&P 500 options move a lot around public news, especially macro releases, and most of the squared changes (≈65‑76%) happen in short news windows that cover only about half of all observations. The 91‑day minus 30‑day variance slope tends to fall after news (negative directional balance).

## Why it matters (or not)
Provides insight on how option-implied risk moments react to news, useful for timing volatility/skew trades but not a direct strategy.

## Concepts
option-implied variance, risk-neutral skewness, news-window concentration, term-structure slope, macro news impact

## Idea
When a macroeconomic release occurs, bias short-term (30‑day) variance upward relative to longer-term (91‑day) variance and go long short‑dated variance swaps while short longer‑dated variance swaps; close the position after the 30‑minute post‑news window.

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: in-sample 2014-2023: 894 trades, win 33%, avg -0.10R (-0.0 pts/trade after costs), PF 1.0, positive in 4/10 years, max drawdown -147.8R | PROP SIM best plan lucid_flex_50k: pass 19%, $85 paid out per eval, EV after the $104 fee -19 (2014-18 -104, 2019-23 +76)
How: strategy lab: {"kind": "strategy", "name": "Macro Release Short-Term Variance Tilt", "market": "NQ", "entry": {"type": "time", "at": "08:30", "side": "where(k_red_premarket, 1, 0)"}, "filter": "k_red_premarket", "stop": {"range": 0.2}, "target": {"points": 60}, "exit": "09:00", "prop": {"risk": 0.1, "eval_risk": 

Part of [[Research engine]]