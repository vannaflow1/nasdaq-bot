---
tags: [paper]
relevance: 2
read: 2026-12-07
---
# Integrating High-Frequency Realized Measures Into ASHARV Framework for Enhanced Volatility Forecasting
★★☆☆☆  ·  OpenAlex  ·  [source](https://hightechjournal.org/index.php/HIJ/article/download/1284/413)

## What Volta learned
The paper adds realized‑volatility measures (and optionally their continuous‑vs‑jump split) to the ASHARV volatility model, creating ASHARV‑X and ASHARV‑CJ. Using a Bayesian MCMC estimator, the authors show that the exogenous realized term improves fit and short‑term forecasts, while the jump‑split adds only a small extra gain.

## Why it matters (or not)
The model is novel but is tested on Tokyo index data and focuses on advanced Bayesian estimation, offering limited direct actionable insight for US index futures traders.

## Concepts
asharv, [[realized volatility]], jump‑continuous decomposition, bayesian mcmc estimation, volatility‑of‑volatility

## Idea
Replace the ASHARV variance equation for NQ with an ASHARV‑X style version: h_t = β h_{t‑1} + δ * l_rv20_{t‑1} + (ϕ1+ϕ2 h_{t‑1}) ε_t^2 + (ϕ3+ϕ4 h_{t‑1}) ε_t^{-2}, then compare one‑day‑ahead volatility forecasts to the baseline ASHARV and to a standard Realized GARCH using our daily columns.

## Test
not testable with my data yet

Part of [[Research engine]]