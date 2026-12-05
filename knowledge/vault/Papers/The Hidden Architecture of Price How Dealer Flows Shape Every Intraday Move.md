---
tags: [paper]
relevance: 3
read: 2026-12-05
---
# The Hidden Architecture of Price: How Dealer Flows Shape Every Intraday Move
★★★☆☆  ·  Hunt: intraday dealer gamma exposure impact opening price  ·  [source](https://zenodo.org/records/17645060/files/SpotGamma_DealerFlow_Analysis_SINGLE_FINAL.pdf)

## What Volta learned
Dealer gamma exposure (as measured by SpotGamma TRACE/HIRO data) appears to drive SPX intraday moves, especially when the market is in a negative‑gamma regime.

## Why it matters (or not)
Only an abstract is available, but the idea that dealer gamma exposure moves the market is directly relevant to intraday trading models that use the gex_rank column.

## Concepts
[[dealer gamma]], negative‑gamma regime, intraday price impact, spot‑gamma data, hedge walls

## Idea
Test whether days with a high dealer gamma exposure rank (gex_rank > 0.8) combined with a steep term structure (term = 7d IV / 30d IV > 1) produce smaller next‑day NQ range (y_rng) than other days.

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: range-forecast miss 0.531% -> 0.531% (-0.0%), better in 5/9 unseen years
How: feature `where(gex_rank > 0.8 and term > 1, -1, 0)` added to the brain's range model
Touches: [[Brain]]

Part of [[Research engine]]