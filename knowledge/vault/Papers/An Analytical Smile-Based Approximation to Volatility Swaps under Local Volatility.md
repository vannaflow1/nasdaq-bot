---
tags: [paper]
relevance: 4
read: 2026-12-20
---
# An Analytical Smile-Based Approximation to Volatility Swaps under Local Volatility
★★★★☆  ·  OpenAlex  ·  [source](https://arxiv.org/pdf/2612.21867)

## What Volta learned
The paper shows that for short‑dated volatility swaps under a local‑volatility model, the fair swap strike can be approximated by the zero‑vanna implied volatility plus a correction that depends only on the ATM implied volatility, its slope (skew) and curvature (convexity). The correction term is analytical and removes most of the error of the naïve zero‑vanna estimate.

## Why it matters (or not)
Provides a practical, observable‑inputs formula for short‑term volatility swap pricing, directly applicable to index options such as NQ/QQQ.

## Concepts
zero‑vanna implied volatility, atm implied volatility skew, volatility swap fair strike, local volatility approximation

## Idea
Use the formula Kvol ≈ I_ATM + T * [ -0.5 * I_ATM^2 * skew + 0.5 * I_ATM^2 * curvature + (5/6) * I_ATM * skew^2 ] to estimate the 30‑day volatility‑swap fair strike from the 30‑day ATM IV, the 25‑day put‑call skew (as proxy for ∂kI), and an estimated curvature (e.g., second‑difference of nearby strikes). Compare this estimate to the actual quoted vol‑swap rate to assess pricing error and possibly capture a trading edge.

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: range-forecast miss 0.531% -> 0.530% (+0.3%), better in 4/9 unseen years
How: feature `atm30 + (30/365)*((-0.5)*atm30**2*rr25 + 0.5*atm30**2*bf25 + (5/6)*atm30*rr25**2)` added to the brain's range model
Touches: [[Brain]]

Part of [[Research engine]]