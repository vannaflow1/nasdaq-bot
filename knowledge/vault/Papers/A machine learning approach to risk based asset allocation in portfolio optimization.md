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
queued for testing

Part of [[Research engine]]