---
tags: [paper]
relevance: 3
read: 2026-12-20
---
# Empirical Audit of Intraday Signals and 0DTE Options on SPY: A Pre-Registered Validation Framework Against Friction, Noise, and Selection Bias
★★★☆☆  ·  OpenAlex  ·  [source](https://doi.org/10.5281/zenodo.25365798)

## What Volta learned
The authors rigorously pre‑registered and audited several intraday trading ideas, especially a 0‑DTE SPY option trend‑retracement signal, and found them unprofitable once realistic friction, mis‑estimated implied volatility, and multiple‑testing corrections are applied.

## Why it matters (or not)
The paper directly evaluates SPY 0‑DTE option strategies, which is core to our data set, but concludes they are not viable.

## Concepts
[[0DTE options]], intraday signal, pre‑registration, friction modeling, bias correction

## Idea
Test whether the convexity illusion described (apparent premium capture of +13‑20% at VIX1D×1.0 but negative at the observed multiplier ~1.45) can be replicated using the daily "VIX1D" proxy from the options_pack and the realized trade profit from l_bot (log next‑day move × gamma ratio). Compare profitability assuming a fixed premium capture versus the actual multiplier derived from implied‑move/IV ratio.

## Test
[[DOESN'T FIT]] - DOESN'T FIT MY DATA - The required daily VIX1D proxy from options_pack and the l_bot realized trade profit (log next‑day move × gamma ratio) are not among the available columns.

Part of [[Research engine]]