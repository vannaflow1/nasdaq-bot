---
tags: [paper]
relevance: 3
read: 2026-12-13
---
# Steretic Logic as a Risk Filter for Trend-Following Trading Systems: Gains over Classical Rules and Limits of the Theory
★★★☆☆  ·  OpenAlex  ·  [source](https://zenodo.org/records/24969584/files/sl_markets.pdf)

## What Volta learned
The paper reports that adding a "volatility‑dormancy" filter (a Steretic Logic rule that a dormant structure that awakens tends to move further) to classic Turtle‑breakout and time‑series‑momentum strategies cuts max drawdown ~40% and raises average profit per breakout trade (e.g., from 0.36R to 1.80R) on a basket including S&P 500 futures. Other Steretic Logic rules did not show robust benefit.

## Why it matters (or not)
Provides a concrete risk‑filter idea that could be applied to existing breakout or momentum systems for equity index futures.

## Concepts
volatility dormancy filter, turtle breakout, time‑series momentum, drawdown reduction, per‑trade r ratio

## Idea
Implement a volatility‑dormancy filter that only allows a Turtle‑style breakout trade (e.g., 20‑day high/low) on S&P 500 futures if the underlying 20‑day realized volatility has been below its 20‑day moving average for at least 5 days, then enter the breakout and hold until the standard Turtle exit; compare performance to the unfiltered Turtle system.

## Test
[[DOESN'T FIT]] - DOESN'T FIT MY DATA - The dataset provides only volatility, options, and macro variables; it lacks the price series or high/low levels for S&P 500 futures required to detect 20‑day breakout levels and Turtle exits.

Part of [[Research engine]]