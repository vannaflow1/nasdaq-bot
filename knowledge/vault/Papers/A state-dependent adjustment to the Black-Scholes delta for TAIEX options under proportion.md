---
tags: [paper]
relevance: 2
read: 2026-12-06
---
# A state-dependent adjustment to the Black-Scholes delta for TAIEX options under proportional transaction costs
★★☆☆☆  ·  OpenAlex  ·  [source](https://doi.org/10.5281/zenodo.24833268)

## What Volta learned
The authors propose a state‑dependent correction to the Black‑Scholes delta that is chosen from past data and applied to monthly index options, showing a modest reduction in after‑cost hedging error versus a flat‑volatility BSM hedge.

## Why it matters (or not)
The paper studies a specific TAIEX hedge improvement; the idea could inspire similar delta tweaks for S&P/NASDAQ futures options, but it offers no directly usable numbers for those markets.

## Concepts
state‑dependent delta adjustment, transaction‑cost‑adjusted hedging, root‑mean‑square hedging error, historical replay evaluation

## Idea
Create a rolling‑window regression that maps recent market state variables (e.g., implied vol term structure, realized volatility, gamma exposure rank) to a delta correction factor for S&P 500 index options, then backtest the resulting hedge against a standard BSM delta hedge with 1 bp futures transaction cost.

## Test
not testable with my data yet

Part of [[Research engine]]