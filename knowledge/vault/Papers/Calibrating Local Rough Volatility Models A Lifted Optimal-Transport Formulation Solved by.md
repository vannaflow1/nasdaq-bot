---
tags: [paper]
relevance: 3
read: 2026-12-20
---
# Calibrating Local Rough Volatility Models: A Lifted Optimal-Transport Formulation Solved by Neural Operators
★★★☆☆  ·  arXiv  ·  [source](https://arxiv.org/abs/2612.28139v1)

## What Volta learned
The paper proposes a fast, repeatable calibration method for local stochastic volatility models that incorporate rough volatility (e.g., rough Heston). By approximating the fractional variance kernel with a small number of exponential factors, the calibration becomes a finite‑dimensional optimal‑transport problem whose dual is a Hamilton‑Jacobi‑Bellman (HJB) PDE. Instead of solving this PDE each time market quotes change, the authors train a physics‑informed DeepONet (a neural operator) offline to approximate the whole family of HJB solutions. During live calibration the trained operator is evaluated and differentiated to get surrogate option prices, enabling sub‑second intraday recalibration even for 3‑ and 5‑factor lifted models.

## Why it matters (or not)
Provides a novel fast calibration tool for advanced volatility models that could be applied to Nasdaq/​S&P options pricing, but does not give direct trading rules.

## Concepts
local rough volatility, lifted markovian approximation of fractional kernel, semimartingale optimal transport with option‑price constraints, dual hjb equation and explicit spot‑variance feedback, physics‑informed deeponet for neural‑operator pricing

## Idea
Train a DeepONet on historical NQ (Nasdaq) option surfaces using the lifted rough Heston framework, then use the trained operator to generate near‑real‑time local variance surfaces as quotes change; use the resulting local variance to compute short‑term (0‑5 day) implied volatility forecasts and incorporate them into a statistical trading signal (e.g., predict next‑day NQ range).

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: range-forecast miss 0.542% -> 0.542% (-0.0%), better in 4/9 unseen years
How: feature `z(h_spotvol + h_xi, 126)` added to the brain's range model
Touches: [[Brain]]

Part of [[Research engine]]