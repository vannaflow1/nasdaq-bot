---
tags: [paper]
relevance: 3
read: 2026-12-06
---
# A Regime-Adaptive Fractional-Order Neural Stochastic State-Space Model: A Financial Volatility Forecasting Framework Integrating Long-Term Memory, Market State Switching, and Nonlinear Learning
★★★☆☆  ·  OpenAlex  ·  [source](https://www.mdpi.com/2227-7390/14/23/4409/pdf)

## What Volta learned
The paper proposes a state‑space volatility model that combines hidden market regimes, fractional (long‑memory) dynamics, and neural‑network nonlinear residuals, achieving top rankings for RMSE and QLIKE versus standard GARCH and neural benchmarks.

## Why it matters (or not)
Provides advanced volatility‑forecasting ideas that could be back‑tested against our daily volatility‑related columns.

## Concepts
[[regime switching]], fractional memory, state‑space model, student‑t mixture, neural residuals

## Idea
Fit the regime‑adaptive fractional‑order neural state‑space model on past NQ (or QQQ) volatility proxies (e.g., l_rng, l_rv20) and generate one‑step‑ahead volatility forecasts; then trade a delta‑neutral straddle where the expected move (from the model) exceeds the market‑implied move (event_prem) by a threshold.

## Test
NOT TESTABLE (fewer than 100 trade days)
How: `where(ewm(rv20,10) - event_prem > 0.02, -1, 0)`: > 0 sell volatility (QQQ iron fly, wings 2x the straddle), < 0 buy the straddle, else no trade
Touches: [[Short-vol strategy]]

Part of [[Research engine]]