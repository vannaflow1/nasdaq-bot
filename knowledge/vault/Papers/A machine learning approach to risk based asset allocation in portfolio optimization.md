---
tags: [paper]
relevance: 3
read: 2026-12-20
---
# A machine learning approach to risk based asset allocation in portfolio optimization
★★★☆☆  ·  Frontier (rising, < 18 months old)  ·  [source](https://www.nature.com/articles/s41598-025-26337-x.pdf)

## What Volta learned
The paper proposes an end‑to‑end neural framework that combines LSTM volatility forecasts, differentiable risk‑budgeting layers and regime‑switching signals to produce dynamic asset weights, reporting a Sharpe of 1.38 (55% better than risk parity) and 41% lower drawdowns in stress periods.

## Why it matters (or not)
The methodology is broadly applicable to multi‑asset risk‑based allocation, though the paper does not focus on Nasdaq/S&P futures or options.

## Concepts
dynamic risk budgeting, lstm volatility forecasting, [[regime‑switching allocation]], differentiable portfolio optimization

## Idea
Train an LSTM on the daily log‑implied‑move series (l_impl, l_bot) and market‑state features (event_prem, term, skew) to forecast next‑day volatility, then feed the forecast into a differentiable risk‑budgeting layer that caps the NQ exposure when forecast volatility exceeds a threshold, rebalancing daily.

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: 2267 signal days, hit 56.4% (always-long 56.4%), strategy +6.7 bps/day vs +6.7 for the same average exposure held constantly -> timing adds +0.0 bps/day, t=nan, positive in 0/10 years
How: long/flat on `(0.4 * mean(impl,5) + 0.3 * event_prem + 0.2 * skew) - 0.025` (positive = signal on)
Touches: [[Options nerd]]

Part of [[Research engine]]