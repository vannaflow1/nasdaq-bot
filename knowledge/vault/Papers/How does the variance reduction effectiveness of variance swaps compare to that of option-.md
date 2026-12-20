---
tags: [paper]
relevance: 4
read: 2026-12-20
---
# How does the variance reduction effectiveness of variance swaps compare to that of option-based hedging strategies across market regimes?
★★★★☆  ·  OpenAlex  ·  [source](https://publikationen.ub.uni-frankfurt.de/files/100999/OPUS_100999_Harms.pdf)

## What Volta learned
Across 2005‑2025 the study finds that variance swaps cut portfolio variance more than delta‑hedged straddles or protective puts at the same vega notional, especially at 1‑3 month tenors, and this edge persists in different volatility regimes for US equity but widens for the Euro‑Stoxx exposure.

## Why it matters (or not)
Shows a clear, empirically backed advantage of swaps over common option hedges, directly relevant to volatility‑scaled hedging decisions.

## Concepts
variance swap, delta‑hedged straddle, vega notional, [[volatility regimes]], [[variance reduction]]

## Idea
Compare the variance‑reduction performance of a 1‑month variance swap proxy (using the fair swap rate from the daily Heston fit) versus a delta‑hedged straddle (using l_impl) on the S&P 500 future, splitting days into low, medium, and high volatility regimes defined by a rolling Markov‑switching filter on l_iv30.

## Test
[[DOESN'T FIT]] - DOESN'T FIT MY DATA - The dataset lacks a direct daily fair variance‑swap rate or the necessary components (e.g., variance‑swap replication using a continuum of strikes). While we have Heston parameters and implied vol, we cannot accurately construct the 1‑month variance‑swap payoff needed to measure variance‑reduction performance versus a delta‑hedged straddle.

Part of [[Research engine]]