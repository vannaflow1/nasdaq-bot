---
tags: [paper]
relevance: 4
read: 2026-12-20
---
# Forecasting Realized Volatility from Option Prices: A Structural Approach
★★★★☆  ·  OpenAlex  ·  [source](https://academic.oup.com/rof/advance-article-pdf/doi/10.1093/rof/rfag061/75124888/rfag061.pdf)

## What Volta learned
Incorporating risk‑preferences into option‑implied vol (e.g., adjusting the VIX for skew and risk‑aversion) yields a forecast of realized S&P 500 volatility that outperforms the raw VIX and many standard time‑series models, especially during recessions. The resulting variance risk premium reacts instantly to market shocks and predicts future excess returns, making it a potential signal for variance‑swap trades.

## Why it matters (or not)
The paper directly addresses forecasting realized volatility from options, a core task for volatility traders and variance‑swap positioning.

## Concepts
risk‑adjusted implied volatility, [[volatility risk premium]], [[realized volatility forecast]], skew correction, variance swap signal

## Idea
Compute a risk‑adjusted implied variance (e.g., VIX corrected for implied skew using the "skew" column) and use the difference between this adjusted variance and the raw VIX as a variance risk‑premium signal; go long variance swaps when the premium is high (expecting realized vol > implied) and short when low.

## Test
[[NOT CONFIRMED]] - NOT CONFIRMED on my data: 688 signal days, hit 58.6% (always-long 58.6%), strategy +4.2 bps/day vs +2.3 for the same average exposure held constantly -> timing adds +1.9 bps/day, t=1.16, positive in 6/9 years
How: long/flat on `rank(iv30 * (1 + skew_norm) - iv30, 252) - 0.7` (positive = signal on)
Touches: [[Options nerd]]

Part of [[Research engine]]