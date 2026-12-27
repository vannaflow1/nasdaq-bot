---
tags: [paper]
relevance: 3
read: 2026-12-27
---
# A Comparison of EWMA and GARCH for Financial Volatility Forecasting
★★★☆☆  ·  OpenAlex  ·  [source](https://aemps.ewaoa.com/article/view/40300.pdf)

## What Volta learned
EWMA and GARCH are both popular for forecasting volatility; EWMA is simpler and reacts fast but lacks mean‑reversion, while GARCH adds a long‑run variance component but needs stable parameter estimates. Their relative performance varies with asset, horizon, volatility proxy, and loss function.

## Why it matters (or not)
Provides general guidance on choosing volatility models, useful for building forecasts but no specific quantitative results for Nasdaq/QQQ.

## Concepts
ewma, [[GARCH]], decay factor λ, [[mean reversion]], forecast horizon

## Idea
Calibrate EWMA decay λ daily on the past 30‑day realized volatility (y_rv_vol) by minimizing MAPE, then use the resulting EWMA forecast as the volatility input for a delta‑neutral options straddle trade on NQ, scaling position size by the forecasted variance.

## Test
queued for testing

Part of [[Research engine]]