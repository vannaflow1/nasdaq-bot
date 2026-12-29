# A5 cross-market: four ideas, all failed (26 variants of 40)

Data: NQ, RTY, ES, YM, ZN, GC, VX5, TICK5 through `volta6.data`; 2017-2019 (ES, YM, ZN 2017-2018; RTY from July 2017). 746 full NQ days, about 680-709 after the 60-day warm-up of the scales.

**Result in one line:** agreement, stubborn VIX futures, breadth ahead of price and index splits say nothing usable about the next 90 minutes to 5 hours. No effect reached |t| 1.7, and most main effects had the opposite sign to the one registered.

## Checks before the tests (`checks.py`)
- Clocks: 5-minute NQ and VX moves line up exactly (best at 0 minutes, corr -0.68). TICK bars line up 1 minute late (0.51 at -1), so there is no look-ahead. ES, YM, RTY, ZN and GC show no correlation with the NQ bar before or after.
- Known at the time: bars count only once ended; betas and scales use only the 60 days before; VX changes stay within one contract.
- What could be seen (80% power): NQ 10:30 to close has a spread of 77 bp a day, so half the days against the other half must differ by 16 bp (noon 12 bp).
- Control: with later returns shuffled, |t| > 1.96 in 7% of runs; 2 bp per spread planted in the 90-minute test is found in 77%, 5 bp in 100%.

## Effects (`effects.py`, `followup.py`)
bp per spread = change of the later return when the signal rises by one standard deviation, with the size of the index move held fixed. In H1, H4 and the extremes the return is counted in the direction of the move. Top/bottom third are raw average returns. The years are raw slopes.

| Variant | n / days | bp per spread | t | visible bp | top / bottom third bp | 2017 / 2018 / 2019 |
|---|---|---|---|---|---|---|
| H1 eff_1030_4a_NQ | 460 / 460 | -3.8 | -0.82 | 13.1 | -6.2 / -4.3 | +1.4 / -10.7 |
| H1 eff_1030_3a_NQ | 709 / 709 | -2.8 | -0.78 | 9.8 | -5.0 / -1.4 | +1.3 / -5.7 / -4.6 |
| H1 eff_1200_4a_NQ | 460 / 460 | -5.4 | -1.59 | 9.4 | +6.4 / +4.0 | -5.0 / -3.4 |
| H1 eff_1200_3a_NQ | 709 / 709 | -4.4 | -1.59 | 7.8 | -0.2 / +0.8 | -5.1 / -2.5 / -1.8 |
| H1 eff_1030_3a_RTY | 581 / 581 | -5.5 | -1.33 | 11.6 | -4.8 / +2.0 | -4.3 / -1.3 / -7.8 |
| H2 eff_blocks90_NQ | 2058 / 686 | +1.4 | +1.11 | 3.6 | +3.0 / -2.1 | +2.1 / +3.9 / -1.1 |
| H2 eff_blocks90_ES | 1311 / 437 | +1.6 | +1.33 | 3.5 | +1.9 / -0.8 | +1.5 / +1.7 |
| H2 eff_blocks90_RTY | 1674 / 558 | +0.2 | +0.15 | 3.4 | +0.4 / +1.6 | +7.8 / +0.2 / -1.9 |
| H2 eff_1030_close_NQ | 686 / 686 | +3.4 | +0.60 | 15.8 | +1.9 / -3.1 | +1.6 / +3.5 / +1.3 |
| H2 eff_overnight_NQ | 638 / 638 | +4.0 | +0.86 | 13.0 | +0.9 / -5.2 | +4.7 / +3.5 / +5.5 |
| H3 eff_lag_blocks90_NQ | 2037 / 679 | -0.8 | -0.61 | 3.5 | -1.2 / +1.4 | -0.0 / -1.3 / -0.6 |
| H3 eff_lag_blocks90_RTY | 1653 / 551 | +0.8 | +0.87 | 2.6 | -0.5 / +1.0 | +4.7 / +0.8 / -0.5 |
| H3 eff_lag_1200_close_NQ | 679 / 679 | -4.5 | -1.65 | 7.7 | -6.2 / +0.9 | -3.7 / -9.6 / -1.4 |
| H3 eff_extreme_1200_NQ | 306 / 306 | +4.1 | +1.00 | 11.4 | +14.2 / -1.4 | -0.8 / +12.8 / +2.2 |
| H4 eff_1030_2i | 588 / 588 | -2.3 | -0.60 | 10.9 | -7.5 / +4.8 | +6.5 / -7.9 / -1.5 |
| H4 eff_1200_2i | 588 / 588 | -0.1 | -0.03 | 6.8 | -1.7 / +6.4 | +4.5 / -5.1 / -3.1 |
| H4 eff_1030_4i | 339 / 339 | -5.2 | -0.63 | 23.3 | -10.0 / -8.5 | -3.8 / -3.4 |
| H4 eff_1200_4i | 339 / 339 | -4.1 | -0.91 | 12.7 | -1.0 / +6.6 | -0.7 / -5.4 |
| H2 eff_fear_blocks90_NQ | 2037 / 679 | +1.4 | +1.02 | 3.8 | +1.8 / -1.0 | +1.4 / +3.1 / -0.3 |
| H2 eff_overnight_RTY | 463 / 463 | -0.4 | -0.08 | 15.2 | -9.4 / -2.0 | -23.9 / -2.8 / +3.7 |
| H3 eff_extreme_multi_NQ | 933 / 539 | +2.4 | +1.16 | 5.8 | +7.0 / +0.5 | +0.7 / +4.1 / +0.5 |
| H3 eff_extreme_multi_RTY | 820 / 473 | -0.4 | -0.14 | 7.3 | +6.7 / +5.8 | +2.2 / +4.1 / -5.6 |

## Strategies (`strategies.py`, NQ, base variant only, no thresholds searched)
| Hypothesis | n | gross R | same trades reversed, gross R | net R | double cost R | t net | coin p |
|---|---|---|---|---|---|---|---|
| H1 with the 10:30 move if confirmed, against if not | 677 | +0.046 | +0.087 | +0.026 | +0.007 | 0.50 | 0.65 |
| H2 short when VX is rich, long when cheap, 90 min | 1140 | +0.002 | +0.047 | -0.030 | -0.061 | -0.85 | 0.77 |
| H3 session extreme: with it if breadth agrees, against if not | 539 | +0.046 | +0.092 | +0.023 | -0.000 | 0.38 | 0.68 |
| H4 with the noon move when NQ and RTY agree | 283 | -0.010 | +0.047 | -0.033 | -0.057 | -0.39 | 0.65 |

Stop 0.6 x the usual later move, at least 20 bp; exit 15:59 (H2: 90 minutes). None passes gate 1, so no trade file is handed in.

## Per hypothesis
**H1 agreement across asset classes: FAILED.** Reason: news moves everything and slow money follows; lone index moves are order flow. All five coefficients are negative. "Confirmed" moves, if anything, went on less. Likely why: all these markets reprice in the same minutes, so agreement shows that the news is already in the price.

**H2 VIX futures that refuse to follow: FAILED.** Reason: informed demand for protection should come before falls. Expected minus, measured plus in NQ and ES. The 95% range in the NQ blocks (-1.1 to +4.0 bp) rules out a useful effect in the registered direction. The opposite reading (fear is overpaid and unwinds) was found in this same data, so it was tested as a declared extension: +1.4 bp, t 1.02, below 3x cost (2.1 bp). The overnight version was positive in all three years in NQ (+4.0 bp, t 0.86) but not in RTY (-0.4 bp).

**H3 breadth: FAILED.** (i) Price does not catch up with one-sided TICK: -0.8 bp in NQ blocks, -4.5 bp (t -1.65) at noon, +0.8 bp in RTY. (ii) Extremes without breadth: right sign at noon in NQ, but with three times the observations it shrank from 4.1 to 2.4 bp (t 1.16) and it is absent in RTY. Part (ii) alone is inconclusive for effects under about 6 bp in NQ.

**H4 splits between indices: FAILED.** Agreement did not help index momentum: -2.3 bp at 10:30, -0.1 bp at noon, minus with four indices too. This is the weakest test: with two indices it sees 7-11 bp, with four 13-23 bp. A small effect stays possible.

## Limits and departures from the plan
- The project notes named in the charter were not searched: this agent has no Projects tool and there is no copy in the repo. Overlap with earlier work was checked only against the charter's list of dead ideas.
- The strategy details (which hour, 3-asset version for H1, part (ii) for H3) were fixed after the effects were known. That can only flatter them, and they still failed.
- VX front contracts near expiry react more strongly to the index; the 60-day beta follows this only slowly and adds noise to H2.
- Three calm to moderate years with rising prices. Results say nothing about a crisis.

## For the other agents
In all four tests the same trades with the side reversed also made +0.05 to +0.09R before costs. Positive gross R with stop and time exit is therefore **no** sign that the direction is right: read `coin_p` and `flip_gross_R`. Possible causes: moves running on after they pass the stop distance, or stops filled exactly at their price. I did not separate the two. No harness fault proven.

## What I would do next
1. Take apart the "both sides win" observation: at fixed times, enter only after price has moved the stop distance, with one tick of slippage on stops. It is close to the frozen noise band, so check first that it adds anything.
2. H3 part (ii) with more TICK years, not with more variants.
3. Leave same-window price agreement alone; use an outside news label instead if one becomes available.

Rerun: `PYTHONPATH=/home/claude/nasdaq-bot python <file>` in the order checks, register (once only), effects, followup, strategies, verdicts.
