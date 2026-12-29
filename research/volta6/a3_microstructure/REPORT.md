# a3_microstructure: report

No edge found. 4 hypotheses, 33 variants (limit 40; with more than 20 the t limit is 3.5). No strategy was sent through the harness, because no raw effect reached t 1.

**Observed:** minute prices, volume traded at buy or sell initiative, order counts, sizes. **Inferred, never seen:** passive absorbers, inventory, spread, queue position, real stop fills. There is no depth in these data.
**Not done:** the project notes could not be searched (no Projects tool in this session); I relied on the charter's list of dead ideas.
**Order of work:** `p0_power.py` (counts and spreads only), `p1_register.py`, tests, corrections, `p9_verdicts.py`. t values use the day as the unit.

## H1 Absorption (FAILED)
Reason: aggressors who moved nothing are stuck and must get out. 60-minute blocks. Absorption: flow share at least 1 sd one-sided, price move in that direction at most 0.25 sd. Vacuum: move of at least 1 sd with flow in its direction at most 0.25 sd. All sd come from the 60 days before. Held to 15:59. "Exit" rows: price later closes outside the block's range, traded that way; control: same exits after ordinary blocks. bp before costs.

| variant | n | bp | t | control bp | t of difference |
|---|---|---|---|---|---|
| NQ_abs_fade | 92 | -1.8 | -0.35 | | |
| NQ_vac_fade | 88 | -2.2 | -0.23 | | |
| NQ_abs_exit_against | 46 | -1.4 | -0.23 | -0.9 | -0.06 |
| NQ_abs_exit_with | 39 | +8.7 | 0.97 | +4.3 | 0.47 |
| GC_abs_fade | 310 | +0.4 | 0.15 | | |
| GC_vac_fade | 204 | -1.5 | -0.46 | | |
| GC_abs_exit_against | 183 | -0.4 | -0.13 | +0.3 | -0.21 |
| GC_abs_exit_with | 112 | +2.3 | 0.73 | +0.8 | 0.45 |
| CL_abs_fade | 138 | -6.4 | -0.70 | | |
| CL_vac_fade | 68 | +1.8 | 0.12 | | |
| CL_abs_exit_against | 69 | -10.7 | -0.88 | +3.3 | -1.12 |
| CL_abs_exit_with | 64 | +0.4 | 0.03 | +4.5 | -0.30 |

Power: expected before the run at 80%: NQ 22, gold 6.5, oil 25 bp. The 95% range of abs_fade ends at +5 bp in gold, +9 in NQ, +12 in oil. Smaller effects are not excluded, above all in NQ and oil. Likely reason for the failure: flow and price of the same hour correlate only 0.5-0.7, so "flow without move" is mostly noise, not a hidden holder.

## H2 Residual morning flow (FAILED)
Reason: unusual inventory is worked off by the close, so the slope should be negative. Residual of flow on the move (beta from the 120 days before); outcome 12:01-15:59.

| variant | n | slope bp per 1 sd | t | seen at 80% |
|---|---|---|---|---|
| NQ_all | 397 | -0.1 | -0.02 | 8.9 |
| NQ_size1 | 397 | -0.2 | -0.07 | 9.7 |
| NQ_size10 | 397 | -3.3 | -0.83 | 10.9 |
| NQ_breadth (TICK5, 2017-2019) | 640 | +3.4 | 0.88 | 10.8 |
| GC_all | 639 | +0.1 | 0.10 | 3.6 |
| CL_all | 619 | +1.0 | 0.31 | 9.4 |

Holding the morning move fixed changes nothing. Size columns are shares, normalised by their last 60 days.

## H3 Limit entry against market entry (INCONCLUSIVE)
Decision every 5 minutes, 03:00-15:25. Limit d = 0.25 / 0.5 / 1.0 x the expected 10-minute sd away, live 10 minutes, filled only one tick THROUGH, otherwise market. `rand` = both sides at every time; `mom` = side of the last 30-minute move if above 1 sd. Three readings of the same result, in bp (t), by what a market order loses against the bar's open: nothing, half a tick, one tick (the charter's cost model).

| variant | n | filled | nothing | half a tick | one tick |
|---|---|---|---|---|---|
| NQ_rand_025 | 222,308 | 75% | -0.21 | -0.07 | +0.07 (5.5) |
| NQ_rand_050 | 222,308 | 56% | -0.12 | -0.02 | +0.09 (6.8) |
| NQ_rand_100 | 222,308 | 28% | -0.06 | -0.01 | +0.04 (4.4) |
| NQ_mom_050 | 31,995 | 60% | +0.01 | +0.12 (2.3) | +0.23 (4.4) |
| GC_rand_025 | 221,644 | 70% | -0.33 | -0.06 | +0.21 (22.5) |
| GC_rand_050 | 221,644 | 51% | -0.22 | -0.03 | +0.16 (18.2) |
| GC_rand_100 | 221,644 | 24% | -0.11 | -0.02 | +0.08 (10.9) |
| GC_mom_050 | 27,740 | 55% | -0.14 | +0.08 (1.8) | +0.29 (6.6) |
| CL_rand_025 | 215,698 | 71% | -0.73 | -0.11 | +0.52 (19.8) |
| CL_rand_050 | 215,698 | 51% | -0.49 | -0.04 | +0.42 (16.2) |
| CL_rand_100 | 215,698 | 25% | -0.27 | -0.05 | +0.17 (8.3) |
| CL_mom_050 | 27,843 | 55% | -0.37 | +0.11 (1.0) | +0.60 (4.9) |

By hour, `rand_050`, one tick (all variants in `h3_by_hour.csv`):

| | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ | .08 | .08 | .07 | .06 | -.01 | .06 | .09 | .12 | .09 | .13 | .17 | .09 | .18 |
| GC | .17 | .18 | .26 | .21 | .12 | .06 | .14 | .18 | .17 | .21 | .16 | .13 | .14 |
| CL | .72 | .24 | .28 | .36 | .47 | .66 | .32 | .15 | .34 | .67 | .39 | .44 | .30 |

- The large t values prove little: they mostly restate the assumed tick of slippage. Whether that tick is real can't be seen here. At half a tick random entries save nothing.
- Adverse selection is plain. NQ momentum entries, next 60 minutes: signals whose limit filled -3.8 bp, signals that ran away +7.2 bp. Dropping unfilled trades instead of going to market is worse than market in NQ (-0.13 bp).
- Best case (NQ momentum, +0.23 bp) is a third of the NQ round-trip cost, but only 0.008R at a 30 bp stop. It rescues no strategy.
- Ticks were larger in bp in 2017-2019 than at higher prices, so NQ and gold savings should be smaller today.

## H4 Stops (INCONCLUSIVE: a measurement)
Both sides every 5 minutes, stop at the charter minimum, bp beyond the first tradable price at the stop, in the minute that hits it.

| variant | stops hit | extreme: median / mean / 90% / 99% | close of the minute | open of the next |
|---|---|---|---|---|
| NQ_stop14 | 162,922 | 1.4 / 2.6 / 6.2 / 17 | +0.05 | +0.04 |
| GC_stop30 | 82,517 | 2.0 / 4.2 / 10.4 / 34 | -0.79 | -0.76 |
| CL_stop120 | 55,016 | 4.8 / 8.7 / 21 / 60 | -0.53 | -0.49 |

- Mean extreme, calm to wild third: NQ 1.8 to 3.5, GC 3.8 to 4.7, CL 7.2 to 10.4. Worst well-filled hours: NQ 09 (3.0), GC 08 (6.0), CL 10 (11.3). All hours in `h4_by_hour_vol.csv`.
- The extreme is the ceiling for slippage, not the slippage. On average price is back at the stop (NQ) or better (gold, oil) by the end of the minute, so nothing here contradicts one tick per side as an AVERAGE cost.
- The tail matters for account limits: 1 stop in 100 sits in a minute that runs 17 (NQ), 34 (gold) or 60 bp (oil) further. Drawdown simulations should include such fills.

## Harness finding (reported, not patched)
Stops are not rounded to the tick grid. `h4_demo_offgrid.py`: long at 5000, stop 7.10 points, low 4992.75: the harness fills at 4992.90, a price that cannot trade. On average this gives away half a tick per stopped trade: 0.19 bp NQ, 0.38 GC, 0.90 CL at 2017-2019 prices. Small, but always in the strategy's favour. Fix: round the stop price outward to the next tick. GC and CL prices are also float32 (1151.400024), so exact comparisons at a tick need rounding first.

## Corrections made
The first run of H3 and H4 had two errors: NQ used 2017-2018 instead of the registered 2017-2019, and float32 noise hid real fills in gold and oil. H4 also had off-grid stops. All were rerun; the book holds both sets, the later one is marked "correction". The rerun raised the savings in gold and oil and removed an apparent run beyond the stop in NQ. The scripts now give the corrected numbers only.

## Next
Measure real fills: log price at decision, order and fill for each paper or live order. That settles H3 and H4; more minute data can't. H1 deserves another try only with depth data. Until then: enter at market, and use a limit with market fallback only as a minor saving on momentum entries.
