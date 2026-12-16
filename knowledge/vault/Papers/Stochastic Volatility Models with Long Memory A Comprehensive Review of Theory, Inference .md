---
tags: [paper]
relevance: 3
read: 2026-12-16
---
# Stochastic Volatility Models with Long Memory: A Comprehensive Review of Theory, Inference and Applications
★★★☆☆  ·  OpenAlex  ·  [source](https://arxiv.org/pdf/2612.10246)

## What Volta learned
The paper reviews stochastic volatility models that incorporate long-memory and cyclical (Gegenbauer) dynamics, describing long‑memory SV (LMSV) and Gegenbauer SV (GSV) extensions, their estimation methods (Bayesian, particle filtering, spectral‑domain), and their relevance for better volatility forecasting and risk management.

## Why it matters (or not)
Provides a solid overview of advanced SV models that could improve volatility forecasts for indices and options.

## Concepts
long‑memory sv, gegenbauer sv, bayesian / particle filter inference, realized‑volatility‑based forecasts

## Idea
Build a forecasting model for 30‑day ATM IV using a Long‑Memory Stochastic Volatility (LMSV) framework: regress next‑day 30d IV (l_iv30) on lagged log realized volatility (l_rv20) and its fractional lagged terms (e.g., apply a fractional differencing filter with d≈0.4) plus the term slope (term) and leverage proxy (skew). Use the residuals to adjust option pricing or position sizing.

## Test
queued for testing

Part of [[Research engine]]