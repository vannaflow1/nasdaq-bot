---
tags: [paper]
relevance: 4
read: 2026-12-02
---
# 做市商伽马敞口、零日到期期权与波动率收割动力学:Delta 对冲反馈环、行权价钉死、铁鹰尾部破产与方差互换复制 | Dealer Gamma Exposure, Zero-Day Options and Volatility Harvesting Dynamics: Delta-Hedging Feedback Loops, Strike Pinning, Iron Condor Tail Ruin and Variance Swap Replication
★★★★☆  ·  Hunt: intraday dealer gamma exposure predictive power first 15 min  ·  [source](https://doi.org/10.5281/zenodo.24090159)

## What Volta learned
Dealer gamma from 0‑day options spikes near expiry and can cause feedback loops that dampen or amplify price moves, but the sign of gamma exposure is hard to infer from open interest, leading to weak correlation with next‑day moves. Selling daily 0‑DTE iron condors appears to win ~85% of days but has a narrow growth‑optimal leverage near the bust point.

## Why it matters (or not)
Directly studies 0‑DTE gamma dynamics and GEX, which are key for Nasdaq futures/options trading.

## Concepts
[[dealer gamma]], [[0DTE options]], delta‑hedging feedback, [[strike pinning]], variance swap replication

## Idea
Use the daily gex_rank (dealer gamma rank) column to predict the sign and magnitude of next_dow's next‑day NQ range (y_rng) and compare correlation with the paper's reported -0.238, checking if a properly signed GEX improves predictability.

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: range-forecast miss 0.557% -> 0.557% (-0.0%), better in 3/8 unseen years
How: feature `-rank(gex_rank, 252)` added to the brain's range model
Touches: [[Brain]]

Part of [[Research engine]]