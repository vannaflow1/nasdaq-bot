---
tags: [paper]
relevance: 4
read: 2026-12-25
---
# The 0DTE Conundrum: Modeling Intraday Liquidity Distortions and Delta-Neutral Hedging Cascades in Same-Day Expiry Options
★★★★☆  ·  Hunt: intraday option gamma flow impact on index futures  ·  [source](https://doi.org/10.5281/zenodo.20572978)

## What Volta learned
Zero‑day‑to‑expiry (0DTE) options create massive, nonlinear gamma and speed near expiration, breaking the usual assumptions of continuous price dynamics and linear market depth. Dense open interest in 0DTE contracts forces market‑makers into rapid delta‑neutral hedging, which can cause sharp intraday liquidity distortions and self‑reinforcing price moves that often reverse later in the session.

## Why it matters (or not)
The paper directly addresses 0DTE dynamics that dominate Nasdaq index options and can be linked to available metrics like dealer gamma rank and intraday range.

## Concepts
0dte gamma explosion, delta‑neutral hedging cascades, intraday liquidity distortion, non‑linear market depth

## Idea
Use the daily dealer gamma rank (gex_rank) as a signal: when gex_rank is in the top 20% of its historical distribution, expect larger intraday NQ high‑low range (y_rng) and a higher probability of a short‑term reversal later in the day (e.g., a negative correlation between early‑session range and end‑of‑day return y_r). Build a simple rule‑based strategy that reduces long exposure or goes short after a large early‑session move when gex_rank is high.

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: range-forecast miss 0.557% -> 0.557% (-0.0%), better in 3/8 unseen years
How: feature `rank(gex_rank, 252)` added to the brain's range model
Touches: [[Brain]]

Part of [[Research engine]]