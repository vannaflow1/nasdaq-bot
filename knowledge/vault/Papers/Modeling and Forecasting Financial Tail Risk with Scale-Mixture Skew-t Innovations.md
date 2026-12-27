---
tags: [paper]
relevance: 2
read: 2026-12-27
---
# Modeling and Forecasting Financial Tail Risk with Scale-Mixture Skew-t Innovations
★★☆☆☆  ·  Frontier (arXiv, last 45 days)  ·  [source](https://arxiv.org/abs/2612.02999v2)

## What Volta learned
The paper builds a Bayesian EGARCH model with skew‑t innovations that lets you estimate VaR and ES jointly, separating the skewness parameter from the target quantile and using a penalized quantile score to evaluate tail‑risk forecasts.

## Why it matters (or not)
Provides a sophisticated tail‑risk model, but no direct link to Nasdaq/QQQ futures or options data we have.

## Concepts
skew‑t distribution, [[egarch volatility]], bayesian var/es forecasting, penalized quantile score

## Idea
Fit the Bayesian skew‑t EGARCH model to the daily QQQ return series (using our y_r) and compare its VaR/ES forecasts to a standard GARCH‑t benchmark using the penalized quantile score; if it outperforms, use its one‑day‑ahead VaR as a stop‑loss level for QQQ futures positions.

## Test
not testable with my data yet

Part of [[Research engine]]