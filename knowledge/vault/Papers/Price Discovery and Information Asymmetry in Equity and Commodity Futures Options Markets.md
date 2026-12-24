---
tags: [paper]
relevance: 4
read: 2026-12-24
---
# Price Discovery and Information Asymmetry in Equity and Commodity Futures Options Markets
★★★★☆  ·  Hunt: option implied skew as flow proxy equity futures  ·  [source](https://opus.lib.uts.edu.au/bitstream/10453/140245/2/02whole.pdf)

## What Volta learned
The dissertation finds that options markets often show abnormal IV spreads and skew days before known news events, and that in many commodity markets options lead futures in incorporating new information, especially when speculation dominates hedging.

## Why it matters (or not)
Provides concrete evidence that option‑based IV measures anticipate news impacts, which can be applied to NQ/QQQ trading.

## Concepts
iv skew as leakage, pre‑announcement iv spread, options lead futures, speculation vs hedging, [[price discovery]]

## Idea
When the 5‑day average implied volatility skew (skew) exceeds 1.2 σ above its 20‑day median, go long the next‑day NQ (or QQQ) delta‑neutral gamma‑scaled position, targeting the expected move indicated by the pre‑announcement IV spread.

## Test
NOT TESTABLE (fewer than 100 signal days)
How: long/flat on `(mean(skew,5) - median(skew,20)) / std(skew,20) - 1.2` (positive = signal on)
Touches: [[Options nerd]]

Part of [[Research engine]]