---
tags: [paper]
relevance: 4
read: 2026-12-06
---
# Momentum Crashes in China: Predicting Crash States with Financing Constraints, Retail Flows and Option-Implied Tail Risk
★★★★☆  ·  OpenAlex  ·  [source](https://system.wisacad-pub.com/index.php/ies/article/download/343/440)

## What Volta learned
In China, momentum crashes happen about 5% of months and can be forecasted using funding constraints, retail flow, and especially option‑implied left‑tail risk. Adding the option tail measures (IV skew or a crash‑index) to a baseline model raises the AUC from ~0.62 to ~0.72, and the full model reaches ~0.75‑0.77.

## Why it matters (or not)
The paper shows a clear, testable way to time momentum exposure using option‑implied skew, which is directly available in Volta's data.

## Concepts
momentum crash, option-implied tail risk, probabilistic overlay, auc performance, funding constraints

## Idea
Compute daily IV_skew (or CIX_proxy) from the options pack; when the 30‑day rolling average of IV_skew exceeds a threshold (e.g., top 20% of its distribution), reduce the next‑day NQ momentum exposure to cash (or halve it). Otherwise, hold the full momentum position.

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: 1732 signal days, hit 55.4% (always-long 55.4%), strategy +3.4 bps/day vs +5.1 for the same average exposure held constantly -> timing adds -1.7 bps/day, t=-1.25, positive in 1/10 years
How: long/flat on `where(rank(mean(skew,30),252) > 0.8, 0, 1)` (positive = signal on)
Touches: [[Options nerd]]

Part of [[Research engine]]