---
tags: [paper]
relevance: 3
read: 2026-12-20
---
# State Dependence of the Implied Historical Volatility Spread and SPX Call Returns under a Fixed Initial Delta One Day Hedge
★★★☆☆  ·  OpenAlex  ·  [source](https://doi.org/10.61173/fe11502)

## What Volta learned
The paper finds that the predictive power of the spread between implied vol (IV) of a 30‑day SPX call and recent historical vol (20‑day RV) for next‑day call returns depends on the VIX regime: a positive slope in low‑VIX periods but a significantly lower (negative) slope when VIX is high, with a difference of –0.35 (p ≈ 5e‑5). The result holds with various IV/HRV benchmarks but disappears with RV60 or GARCH benchmarks.

## Why it matters (or not)
Provides a concrete, regime‑dependent signal that could be added to option‑return models for SPX calls.

## Concepts
iv‑hrv spread, vix regime, one‑day delta‑hedged call, state‑dependent return predictability

## Idea
Construct a daily signal = (IV_30d_call – RV_20d) * I(VIX < threshold) – (IV_30d_call – RV_20d) * I(VIX ≥ threshold) and go long the delta‑neutral, one‑day‑held SPX call when the signal is positive, short when negative; evaluate profitability and Sharpe using the Volta daily dataset.

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: 2267 signal days, hit 49.2% (always-long 56.4%), strategy -5.7 bps/day vs +1.4 for the same average exposure held constantly -> timing adds -7.0 bps/day, t=-2.28, positive in 2/10 years
How: long/short on `(iv30 - rv20) * where(vix < 20, 1, -1)` (positive = signal on)
Touches: [[Options nerd]]

Part of [[Research engine]]