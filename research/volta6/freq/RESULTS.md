# Frequency expansion, Phase 1 results (31 Dec 2026)

**Verdict: no modification passes the rules fixed beforehand. The original strategy stays as it is. None of the four is recommended for prospective forward testing.**

NQ 2017-2019, already used data: exploratory only, nothing here is validation. Costs 0.71 bp a round trip, entry one full minute late. Baseline `viewer-notrail v1`, files unchanged (hashes and reproduction checked before and after).

## 1. Comparison with the original
| | Original | No 8-bar breakout | Efficiency 0.30 | Cutoff 15:30 |
|---|---|---|---|---|
| Trades (per month) | 426 (11.8) | 478 (13.3) | 524 (14.6) | 442 (12.3) |
| Expectancy | +0.250R | +0.236R | +0.212R | +0.251R |
| Total R | +106.4 | +112.6 | +111.2 | +110.7 |
| Win rate / profit factor | 37% / 1.40 | 37% / 1.38 | 37% / 1.33 | 38% / 1.41 |
| Average win / loss | +2.35 / -1.00 | +2.30 / -1.00 | +2.32 / -1.01 | +2.30 / -0.98 |
| Deepest fall | 22.8R | 27.6R | 30.1R | 23.0R |
| Deepest fall, 1 in 20 (resampled days) | 32.9R | 43.9R | 38.5R | 32.8R |
| Losing streak | 11 | 12 | 12 | 11 |
| Worst day | -2.2R | -3.1R | -3.2R | -2.2R |
| Total R / deepest fall | 4.66 | 4.08 | 3.69 | 4.82 |
| Months positive / median / worst | 56% / +1.3 / -6.5 | 61% / +2.8 / -8.8 | 58% / +1.7 / -9.3 | 56% / +2.4 / -6.5 |
| 2017 / 2018 / 2019 | 13 / 79 / 15 | 32 / 68 / 13 | 13 / 90 / 8 | 12 / 86 / 13 |
| Calm / middle / wild days | 28 / 21 / 57 | 29 / 15 / 68 | 31 / 21 / 59 | 28 / 22 / 61 |
| Prior 20 days down / up | 53 / 55 | 64 / 52 | 57 / 58 | 56 / 57 |
| Total one minute later (entry 2 min) | +128.6 | +131.6 | +133.4 | +131.6 |
| Total at double cost | +91.2 | +95.4 | +92.5 | +94.9 |
| Change in total R, 95% range | | +6.2 (-25 to +41) | +4.8 (-28 to +37) | +4.4 (-3 to +14) |
| **Fixed rules failed** | | fall, new trades, years | fall, new trades, years | years |
| **Class** | benchmark | REJECTED | REJECTED | REJECTED |

Neighbours (not candidates): efficiency 0.35: 477 trades, +102.3R, fall 25.8R. Cutoff 15:15: 435 trades, +110.7R, fall 23.1R, so nearly all of the 15:30 gain comes from the first quarter hour.

Note: two minutes late beats one minute late for every version, the original included. This is why "one minute later" is not read as a robustness loss here.

## 2. Where the extra trades come from
| | Same entry as original | Same day and side, other time | Day and side the original never traded |
|---|---|---|---|
| No breakout | 340 trades, +92.7R | 105 trades, +45.2R (replace 86 with +13.7R) | 33 trades, **-25.3R** |
| Efficiency 0.30 | 319, +102.3R | 139, +64.0R (replace 107 with +4.1R) | 66, **-55.0R** |
| Cutoff 15:30 | 426, +106.4R | 6, -0.4R | 10, +4.8R |

- Looser filters do **not** find good new opportunities. Their genuinely new exposure loses.
- What they gain comes from getting into the same move earlier (about 70-74% of re-timed entries are earlier).
- That split uses hindsight: at entry time nobody knows whether the original would also trade that day. It is not a tradable rule.

## 3. Second position (at most one add-on, same side; no opposite signal ever appeared while a trade was open)
| | Add after re-arm | Add after 30 minutes |
|---|---|---|
| Add-ons | 69 (16% of trades) | 172 (40%) |
| Add-on alone: expectancy / total | -0.01R / -0.5R | +0.19R / +32.7R |
| Add-on alone without best 5% | -0.15R | 0.00R |
| Add-on 2017 / 2018 / 2019 | -5.6 / +2.3 / +2.8 | +3.1 / +36.3 / -6.7 |
| **Both at 1R** | +105.8R, fall 26.8R, streak 13 | +139.1R, fall 33.3R, streak 15 |
| **Original sized up to the same total risk** | 1.16x: +123.6R, fall 26.5R, streak 11 | 1.40x: +149.3R, fall 32.1R, streak 11 |
| Difference, 95% range | -17.8 (-39 to +3) | -10.2 (-39 to +20) |
| Total R / deepest fall (original 4.66) | 3.94 | 4.18 |
| Split 0.5 + 0.5 (open risk never above 1R) | +52.9R, fall 13.4R | +69.5R, fall 16.6R |
| Highest open risk (both at 1R) | 2R | 2R |
| Class | REJECTED | REJECTED |

**Are the overlapping signals independent? No.**
- The add-on lies entirely inside the first trade's holding time.
- Correlation with the first trade's result: 0.64 (re-arm) and 0.75 (30 minutes).
- When the first trade lost, the add-on never won (partly by construction: same exit time, later and worse entry). Average -1.03R. When the first won: +0.41R and +0.62R.
- The first trade was typically +0.8R (re-arm) and +1.3R (30 minutes) open when the add-on came.
- Adding at a random minute while a trade is open loses (about -0.18R). The 30-minute signal did better than that (+0.19R), so it carries some information, but less per unit of risk than the first entry. The control draws from all trades, not only days with a later signal, so read it as "signal against blind adding".

## 4. Marginal contribution, one at a time
| Change | Trades | Total R | Deepest fall | Reading |
|---|---|---|---|---|
| No breakout | +52 (+12%) | +6.2 (+6%) | +4.7R (+21%) | more risk than gain |
| Efficiency 0.30 | +98 (+23%) | +4.8 (+5%) | +7.3R (+32%) | much more risk, little gain |
| Cutoff 15:30 | +16 (+4%) | +4.4 (+4%) | +0.1R | harmless but tiny; better only in 2018 |
| Add after re-arm | +69 | -0.5 | +4.0R | nothing |
| Add after 30 min | +172 | +32.7 | +10.4R | sizing up does better |

Nothing was combined.

## 5. Against the 30 December work
30 Dec (trailing-stop version, base 430 trades, +90R, fall 13.7R): no breakout +105R, fall 20.2R; efficiency 0.30 +104R, fall 21.8R; no efficiency filter +93R; no noise band +38R; no EMA identical; ES/YM/RTY nothing significant. Not repeated. Today's runs use the version without a trailing stop: the gain from the two filters is smaller there (+5-6% instead of about +15%).

## 6. Prop-firm view
No account simulation was run: the research rules say strategy first, and nothing passed. What matters for later: looser filters and second positions raise the worst day from -2.2R to about -3.1R and the deepest fall by 17-46%, which is what ends prop accounts.

## 7. Forward testing
- **The four hypotheses: none.** Cutoff 15:30 is the closest, but it failed a rule fixed beforehand, and 10 new trades in 3 years would take many years to judge.
- The thing worth recording on new days is the unchanged original (paper test already built, not switched on, the owner's decision).

## Record
- Rules registered before the runs: `register.py`, book `knowledge/volta6/agents/m_freq` (4 experiments, 7 variants incl. 2 neighbours; 20 earlier variants in `m_viewer` on the same years).
- Scripts: `lib.py`, `run_filters.py`, `run_addon.py`, `verify.py`; numbers in `out_F-*.json`.
- `check.py`, a second version written as a plain loop, gives identical trade counts and totals for all runs. Its first run differed on one day because of a wrong full-session limit in the check itself; fixed.
- 2014-2016 and everything from 2020 on were not opened.

## Appendix: net R by month
| month | original | no breakout | eff. 0.30 | 15:30 | orig. 1.16x | re-arm add | orig. 1.40x | 30-min add |
|---|---|---|---|---|---|---|---|---|
| 2017-01 | -2.3 | -3.3 | -3.3 | -2.3 | -2.6 | -3.3 | -3.2 | -3.3 |
| 2017-02 | -6.5 | -5.8 | -3.8 | -6.5 | -7.6 | -9.7 | -9.2 | -11.7 |
| 2017-03 | -1.2 | -5.0 | -5.7 | -1.3 | -1.4 | -1.2 | -1.7 | -1.6 |
| 2017-04 | -6.3 | -8.8 | -7.6 | -6.3 | -7.4 | -5.1 | -8.9 | -8.1 |
| 2017-05 | +2.6 | +3.4 | -0.9 | +2.6 | +3.1 | +0.5 | +3.7 | +0.6 |
| 2017-06 | +13.8 | +23.9 | +21.3 | +13.8 | +16.0 | +12.7 | +19.4 | +24.1 |
| 2017-07 | -0.8 | +2.0 | -0.1 | -1.1 | -1.0 | -1.8 | -1.2 | -4.0 |
| 2017-08 | +10.5 | +11.0 | +11.6 | +9.9 | +12.2 | +10.0 | +14.8 | +17.0 |
| 2017-09 | -6.0 | -5.1 | -5.1 | -6.0 | -7.0 | -4.6 | -8.4 | -8.4 |
| 2017-10 | +4.6 | +4.6 | +1.4 | +4.6 | +5.3 | +7.5 | +6.4 | +6.1 |
| 2017-11 | +5.2 | +6.7 | +7.7 | +5.1 | +6.0 | +5.2 | +7.3 | +9.2 |
| 2017-12 | -0.3 | +8.8 | -2.7 | -0.3 | -0.3 | -2.6 | -0.4 | -3.6 |
| 2018-01 | +18.0 | +17.3 | +18.7 | +18.0 | +20.9 | +19.1 | +25.2 | +22.2 |
| 2018-02 | +0.3 | +0.7 | +2.2 | +2.8 | +0.4 | +0.9 | +0.5 | -0.1 |
| 2018-03 | +15.2 | +15.6 | +13.6 | +17.1 | +17.7 | +18.6 | +21.4 | +21.0 |
| 2018-04 | +6.0 | +4.9 | +8.4 | +7.5 | +7.0 | +7.0 | +8.4 | +7.4 |
| 2018-05 | -4.2 | -8.3 | -9.3 | -3.7 | -4.8 | -4.2 | -5.9 | -3.3 |
| 2018-06 | -3.2 | -8.7 | +1.8 | -3.2 | -3.7 | -6.0 | -4.5 | -4.4 |
| 2018-07 | +11.2 | +8.4 | +14.7 | +11.2 | +12.9 | +12.4 | +15.7 | +19.3 |
| 2018-08 | -0.1 | +2.8 | +3.8 | -0.1 | -0.1 | +0.7 | -0.2 | +2.0 |
| 2018-09 | -3.5 | -6.3 | -3.8 | -2.5 | -4.1 | -5.6 | -4.9 | -6.8 |
| 2018-10 | +20.9 | +21.1 | +19.4 | +20.9 | +24.3 | +19.9 | +29.3 | +31.9 |
| 2018-11 | +8.8 | +8.7 | +9.6 | +8.8 | +10.2 | +8.8 | +12.4 | +15.1 |
| 2018-12 | +9.3 | +11.7 | +10.8 | +9.3 | +10.8 | +9.3 | +13.0 | +10.8 |
| 2019-01 | -1.2 | -0.0 | +1.5 | -1.2 | -1.4 | -2.8 | -1.6 | -2.6 |
| 2019-02 | -4.3 | -4.0 | -5.6 | -4.5 | -5.0 | -4.1 | -6.0 | -4.5 |
| 2019-03 | +8.2 | +7.0 | +4.3 | +8.2 | +9.5 | +8.2 | +11.5 | +9.6 |
| 2019-04 | +0.3 | -1.3 | -5.6 | +0.3 | +0.4 | +0.3 | +0.5 | +0.1 |
| 2019-05 | -5.4 | -4.1 | -2.8 | -5.4 | -6.3 | -4.1 | -7.6 | -7.2 |
| 2019-06 | +10.6 | +10.6 | +12.7 | +10.5 | +12.3 | +13.7 | +14.9 | +11.6 |
| 2019-07 | -3.9 | -4.8 | -4.6 | -5.0 | -4.6 | -5.0 | -5.5 | -6.0 |
| 2019-08 | +2.2 | +1.9 | +0.7 | +2.2 | +2.5 | +1.1 | +3.1 | +1.8 |
| 2019-09 | +2.8 | +2.9 | +2.7 | +2.8 | +3.2 | +2.8 | +3.9 | +0.6 |
| 2019-10 | +3.3 | +4.0 | +4.8 | +2.8 | +3.9 | +5.6 | +4.7 | +3.8 |
| 2019-11 | -3.0 | -5.1 | -5.0 | -3.0 | -3.5 | -5.0 | -4.2 | -3.9 |
| 2019-12 | +4.9 | +5.5 | +5.4 | +4.9 | +5.7 | +6.6 | +6.8 | +4.5 |
