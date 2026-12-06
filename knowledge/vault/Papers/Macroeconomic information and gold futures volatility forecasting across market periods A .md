---
tags: [paper]
relevance: 2
read: 2026-12-06
---
# Macroeconomic information and gold futures volatility forecasting across market periods: A heterogeneous autoregressive–machine learning comparison on COMEX
★★☆☆☆  ·  OpenAlex  ·  [source](https://businessperspectives.org/images/pdf/applications/publishing/templates/article/assets/25783/IMFI_2026_04_Wareesri.pdf)

## What Volta learned
A hybrid HAR-LSTM model beats standard HAR and GARCH models in forecasting gold futures volatility, while adding macro variables like VIX or oil provides no benefit.

## Why it matters (or not)
Focuses on gold futures volatility; methods could be adapted to Nasdaq/S&P futures but no direct market-specific results.

## Concepts
[[HAR model]], [[lstm neural network]], [[volatility forecasting]], machine learning vs econometric, macro variables

## Idea
Train a HAR-LSTM hybrid on the daily NQ range (l_rng) and related volatility columns (l_iv30, l_rv20) to forecast next‑day NQ range (y_rng) and compare its MSE to a plain HAR model.

## Test
not testable with my data yet

Part of [[Research engine]]