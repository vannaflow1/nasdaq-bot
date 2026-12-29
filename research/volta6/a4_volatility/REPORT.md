# a4_volatility: report (29 Dec 2026)

**Result: no idea passes gate 1.** The size forecast works (correlation of log forecast and log outcome: NQ 0.81, ES 0.89, RTY 0.77, CL 0.66, GC 0.47 for 09:30-10:30), but it does not tell direction, persistence or a better exit. 4 hypotheses, 39 variants (limit 40), so every strategy needed t >= 3.5.

Forecast (common.py): walk-forward regression of log realised volatility on past 1, 5 and 22 day volatility, yesterday's fall, VIX of the evening before; at least 60 past days. z = surprise in units of past surprises. Hot: z > 0.43. Cool: z < -0.43. All t clustered by day. "Sees" = true size found with 80% probability (one-sided 5%).

## A4-H1 Hot day continues, cool day reverts: FAILED
Reason: positions and hedges are sized in the morning for the forecast day; a hotter day forces them out with the move.
Expected slope of continuation on z: +0.08 day-sigma. Primary test (pool, 10:30) sees 0.055.

| variant | n | slope | t | hot, with move bp | cool, with move bp | hot-with + cool-against bp (t) |
|---|---|---|---|---|---|---|
| effect_1030_NQ | 644 | -0.023 | -0.5 | +0.5 | -2.3 | +1.3 (0.4) |
| effect_1030_ES | 391 | +0.009 | 0.2 | -5.2 | -8.8 | +2.1 (0.4) |
| effect_1030_GC | 634 | -0.049 | -1.3 | -2.2 | +1.8 | -2.0 (-1.0) |
| effect_1030_CL | 635 | +0.045 | 1.2 | +12.7 | -11.0 | +11.9 (2.1) |
| effect_1030_RTY | 507 | -0.034 | -0.8 | -3.1 | -1.7 | -0.7 (-0.2) |
| **effect_1030_pool (primary)** | 2811 | -0.011 | -0.5 | +1.4 | -4.0 | +2.7 (1.2) |
| effect_1130_pool | 2822 | +0.023 | 1.1 | +5.8 | -1.9 | +3.8 (1.9) |
| effect_1300_pool | 2824 | +0.016 | 1.0 | +6.5 | -1.2 | +3.8 (2.3) |

One strategy (11:30, hot with / cool against, stop 1 day-sigma, out 15:59). 11:30 was picked after the effect table, so it is flattered:

| variant | n | gross R | net R | t | coin p | sees R |
|---|---|---|---|---|---|---|
| strat_NQ | 433 | +0.029 | +0.019 | 0.5 | 0.14 | 0.087 |
| strat_RTY | 306 | +0.034 | +0.013 | 0.3 | 0.20 | 0.097 |
| strat_GC | 417 | -0.019 | -0.056 | -1.7 | 0.71 | 0.080 |
| strat_CL | 406 | +0.057 | +0.007 | 0.2 | 0.09 | 0.085 |

Why: heat raises the size of what follows, not its persistence. The primary interaction has the wrong sign, and its 95% range ends near +0.03, below the 0.08 expected. Oil at 10:30 (12 bp) is 2x its cost, not 3x, and the best of five looks.

## A4-H2 Quiet night, then the first break in New York: FAILED
Reason: after a dead night, range traders hold tight stops and large size; the first break forces them out.
First 1-minute close outside the midnight-to-open range, open to 12:00, held to 15:59. Expected slope 0.10 sigma per z; the pool sees about 0.085.

| variant | n | slope on quietness | t | quiet nights bp (t) | normal bp | loud bp |
|---|---|---|---|---|---|---|
| effect_GC | 547 | +0.036 | 0.7 | -1.3 (-0.3) | +0.1 | -4.0 |
| effect_CL | 586 | -0.007 | -0.1 | -5.7 (-0.8) | +1.8 | -2.2 |
| effect_RTY | 485 | -0.027 | -0.6 | -4.0 (-0.7) | +3.9 | +0.7 |
| **effect_pool (primary)** | 1618 | -0.001 | -0.0 | -3.8 (-1.1) | +1.8 | -2.0 |
| effect_pool_rangewidth (range width instead of volatility) | 1618 | -0.006 | -0.2 | -1.4 (-0.4) | -0.4 | -3.0 |

Why: the break does not continue after any kind of night (all breaks: -1.5 bp, t -0.6). No strategy was run: before costs there is nothing to protect with a stop.

## A4-H3 VX move the index does not explain: FAILED
Reason: big investors buy volatility first; dealers then hedge in the index. Signal = minus the VX5 move left over after a regression on the index move (past 120 days). Expected 0.08 sigma; the primary sees only about 0.105, so a small effect is not excluded.
Checks: VX bars carry the start time (correlation with NQ -0.67 in the same bar, 0.00 one bar either side); one contract per session.

| variant | n | slope | t | trade bp (t) |
|---|---|---|---|---|
| effect_1030_NQ | 664 | -0.010 | -0.2 | -1.2 (-0.3) |
| effect_1030_ES | 415 | +0.027 | 0.4 | +8.2 (1.6) |
| effect_1030_RTY | 531 | +0.033 | 0.7 | +2.5 (0.6) |
| **effect_1030_pool (primary)** | 1610 | +0.014 | 0.3 | +2.4 (0.7) |
| effect_1130_pool | 1610 | -0.037 | -0.9 | -4.5 (-1.5) |
| effect_1300_pool | 1610 | +0.002 | 0.1 | -1.3 (-0.6) |
| effect_1130_pool_premium (momentum when VIX is low against past realised) | 1610 | +0.032 | 1.3 | +1.6 (0.6) |

Why: the sign changes with the hour. No strategy was run.

## A4-H4 Do volatility-scaled exits add money? No: FAILED as an edge
Entry 11:30 with the move since 09:30. Fixed = expanding median of the forecast; vol = 1 forecast sigma of the rest of the day. Neutral = mean of each trade and its mirror (a coin without coin noise).

| variant | stop bp | gross R | net R | t | sd day R | max DD R | neutral net R | net minus fixed (t) |
|---|---|---|---|---|---|---|---|---|
| fixed_NQ | 40 | +0.106 | +0.087 | 1.7 | 1.32 | 19 | -0.002 | |
| vol_NQ | 45 | +0.104 | +0.088 | 2.2 | 1.02 | 18 | -0.006 | +0.001 (0.0) |
| vol_tight_NQ (half) | 22 | +0.161 | +0.129 | 1.8 | 1.79 | 36 | -0.022 | +0.041 (1.0) |
| vol_target_NQ (1 sigma) | 45 | +0.091 | +0.075 | 2.4 | 0.78 | 12 | -0.016 | -0.012 (-0.3) |
| vol_time_NQ (13:30) | 45 | +0.050 | +0.033 | 1.2 | 0.73 | 17 | -0.012 | -0.054 (-1.3) |
| fixed_GC | 28 | +0.038 | -0.017 | -0.4 | 0.98 | 42 | -0.050 | |
| vol_GC | 28 | +0.031 | -0.021 | -0.6 | 0.89 | 40 | -0.049 | -0.004 (-0.4) |
| vol_tight_GC | 14 | +0.005 | -0.099 | -1.6 | 1.53 | 78 | -0.121 | -0.083 (-2.4) |
| vol_target_GC | 28 | +0.020 | -0.032 | -1.1 | 0.73 | 38 | -0.052 | -0.016 (-0.7) |
| vol_time_GC | 28 | +0.041 | -0.012 | -0.5 | 0.65 | 30 | -0.051 | +0.005 (0.2) |

- For a neutral entry every exit loses about its cost: gross is within 0.02R of zero, no |t| above 0.7 (with a symmetric target it is zero by construction). The gold stops are below the charter's 30 bp minimum, which is why gold pays so much cost per R.
- Scaling changed the shape only. In NQ the spread fell 23% at the same net R; in gold it fell 9%. Paired tests see 0.02-0.10R, so a smaller gain could hide.

**By-product, INCONCLUSIVE: the base entry itself.** NQ paid at 11:30, so the same rule was checked elsewhere (registered extension):

| variant | n | gross R | net R | t | coin p | one min later | years (net R) |
|---|---|---|---|---|---|---|---|
| vol_NQ (above) | 643 | +0.104 | +0.088 | 2.2 | 0.004 | +0.088 | +0.17, +0.12, +0.01 |
| vol_ES (2017-18 only) | 391 | +0.159 | +0.130 | 2.9 | 0.001 | +0.118 | +0.05, +0.18 |
| vol_RTY | 508 | +0.024 | -0.006 | -0.1 | 0.18 | -0.008 | +0.30 (15 trades), +0.03, -0.06 |
| vol_CL | 642 | +0.049 | -0.025 | -0.7 | 0.15 | -0.024 | -0.08, +0.01, -0.03 |
| vol_NQ_1100 | 643 | +0.051 | +0.036 | 0.9 | 0.16 | +0.046 | +0.13, +0.04, -0.03 |
| vol_NQ_1200 | 644 | +0.046 | +0.028 | 0.7 | 0.22 | +0.038 | +0.12, +0.07, -0.07 |

Against it: below the t of 3.5; 30 minutes earlier or later more than half is gone; 2019 is flat in NQ and closed in ES; ES and NQ are nearly one bet; 72% of the NQ profit comes from 10 days; it overlaps the taken 14:00 trade and the dead "trend day by 11:00". For it: longs and shorts both pay, coin and one-minute-later tests hold.
The regime does not help: net R is cool 0.00, middle +0.22, hot +0.04. A peak in the middle fits no reason here, so read it as noise.

## Limits of this work
- The project notes could not be searched before registering: this agent has no Projects tool. The charter's list of dead ideas was used instead.
- `h1_effect.py` was run twice. The first run averaged hot/cool t by day; the second clusters by trade. Slopes did not change; both sets are in the book, and the table shows the second.
- Splits by regime, size and side inside vol_NQ are descriptions and not counted as variants.
- No harness or data fault found.

## Next
1. Use the forecast for position size, not for signals: equal risk per trade is the only use with any support here. Test it on the frozen strategies' own trades (spread, drawdown, payout chance), not as an edge.
2. ES at 11:30 with the day's move, rule frozen as in `h4_momentum_check.py` (vol_ES): one single look at ES 2019 when that year is opened, together with its overlap with the taken 14:00 trade. No tuning before.
3. Drop hot/cool regimes, quiet-night breaks and VX residuals at these horizons.

Reproduce from the repo root: `h1_effect.py`, `h1_strategy.py`, `h2_effect.py`, `h3_effect.py`, `h4_exits.py`, `h4_momentum_check.py`.
