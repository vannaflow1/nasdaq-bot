---
tags: [paper]
relevance: 3
read: 2026-11-29
---
# Mean‐Variance Hedging Under Rough Volatility Model
★★★☆☆  ·  OpenAlex  ·  [source](https://onlinelibrary.wiley.com/doi/pdfdirect/10.1002/fut.70152)

## What Volta learned
The paper proposes a numerical method (a "willow tree") that can compute option prices and mean‑variance optimal hedging ratios directly under the rough Heston model by expanding the state space to three dimensions, avoiding the usual Markovian approximations.

## Why it matters (or not)
Provides a practical way to get MV‑optimal hedge ratios under a realistic rough‑vol model, which could improve index options hedging.

## Concepts
[[rough volatility]], mean‑variance hedging, willow tree algorithm, volterra affine system, optimal hedge ratio

## Idea
Compare the out‑of‑sample performance of the MV‑optimal hedge ratio derived from the rough Heston willow‑tree (using daily ATM IV, term structure and realized vol from the data) against a standard Black‑Scholes delta hedge on Nasdaq futures options, measuring the reduction in hedging error (e.g., variance of P&L).

## Test
[[DOESN'T FIT]] - DOESN'T FIT MY DATA - requires option‑level price and P&L data to compute hedge ratios and hedging errors, which are not available in the provided dataset

Part of [[Research engine]]