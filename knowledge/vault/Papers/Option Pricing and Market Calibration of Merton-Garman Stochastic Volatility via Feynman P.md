---
tags: [paper]
relevance: 2
read: 2026-12-14
---
# Option Pricing and Market Calibration of Merton-Garman Stochastic Volatility via Feynman Path Integrals and Neural Surrogates
★★☆☆☆  ·  OpenAlex  ·  [source](https://arxiv.org/pdf/2612.09638)

## What Volta learned
The authors create a semi‑analytical path‑integral method for the Merton‑Garman stochastic‑volatility model that integrates out the price path, leaving only the volatility path to simulate. This ‘Propagator’ approach is 3.7–15× faster than a standard Monte‑Carlo simulation, especially for deep OTM and long‑dated options, and they further speed up calibration by training neural‑network surrogates that reproduce the pricing operator and give Greeks via automatic differentiation. Different calibration loss functions (market‑maker, risk‑manager, structurer, exotic) prioritize different regions of the IV surface.

## Why it matters (or not)
Provides fast stochastic‑volatility pricing and calibration ideas, but requires heavy modeling effort beyond typical retail trading.

## Concepts
merton‑garman stochastic volatility, path‑integral propagator, neural‑surrogate pricing, calibration loss functions, iv surface fitting

## Idea
Train a lightweight neural network on the Propagator‑generated prices for S&P 500 options and use it to calibrate the Merton‑Garman model in near‑real‑time, then compare how a market‑maker versus risk‑manager loss function changes the fit of implied volatilities for the next‑day NQ range (y_rng) and QQQ return (y_r).

## Test
not testable with my data yet

Part of [[Research engine]]