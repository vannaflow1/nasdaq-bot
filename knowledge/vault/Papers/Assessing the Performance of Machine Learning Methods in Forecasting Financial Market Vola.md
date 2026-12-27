---
tags: [paper]
relevance: 4
read: 2026-12-27
---
# Assessing the Performance of Machine Learning Methods in Forecasting Financial Market Volatility
★★★★☆  ·  OpenAlex  ·  [source](https://www.erfin.org/journal/index.php/erfin/article/download/249/87)

## What Volta learned
The paper finds that machine‑learning models—especially hybrids that combine HAR, LSTM and GARCH—significantly outperform traditional GARCH models in forecasting volatility across stocks, indices, crypto and FX, cutting MAE by roughly 45‑56%.

## Why it matters (or not)
Directly informs better volatility forecasts for options trading, especially on Nasdaq/S&P futures.

## Concepts
[[neural networks]], harnet, garch hybrid, [[volatility forecasting]], [[diebold‑mariano test]]

## Idea
Train the three‑component hybrid HAR‑LSTM‑GARCH on our historical data (e.g., using l_rv20, l_iv30, term, gex_rank, etc.) to predict next‑day realized volatility and use it to size or price NQ/QQQ options, comparing performance to the current HAR‑CJ forecast.

## Test
queued for testing

Part of [[Research engine]]