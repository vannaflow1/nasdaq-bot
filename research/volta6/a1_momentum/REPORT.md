# a1_momentum: does an intraday move say something about the next hours?

**Result: no edge. 4 hypotheses, 28 variants, all four FAILED. No effect reached 3x cost with a believable t, so no stop/target strategy was built and there is no R figure.**
Data: 2017-2019 (ES, YM 2017-2018; RTY from Jul 2017), only through `volta6.data`. Entry one full minute after the signal. "Visible" = effect the test finds 80% of the time.
bp are gross, in the direction of the move; t is clustered by day. 3x cost: ES 3.0, RTY 4.8, gold 4.5, oil 18 bp.

## A1-H1 High volume with the move means large orders still at work: FAILED
Reason: large investors split orders over hours, so a move on unusual volume should go on. Test: every half hour, 30-minute move of at least usual size (20 days, same clock) with volume >= 1.3x usual. Baseline: same moves with volume < 1.0x.

| Variant | n | high-volume bp (t) | low-volume bp (t) | visible | upper 95% | years |
|---|---|---|---|---|---|---|
| ES-60m | 716 | -1.0 (-0.85) | -0.1 (-0.09) | 3.0 | 0.9 | -0.1, -1.7 |
| ES-end | 716 | +2.5 (0.95) | -0.6 (-0.39) | 6.7 | 6.9 | 1.7, 3.1 |
| RTY-60m | 805 | -0.3 (-0.20) | +2.3 (2.51) | 3.3 | 1.9 | -0.2, 0.1, -0.8 |
| RTY-end | 805 | +1.8 (0.69) | +4.9 (2.41) | 6.4 | 6.0 | 1.6, 2.8, 0.4 |
| GC-60m | 902 | +0.2 (0.18) | +0.3 (0.62) | 2.1 | 1.6 | -1.7, 0.9, 1.0 |
| GC-end | 902 | +1.0 (0.79) | +0.3 (0.30) | 3.1 | 3.1 | -0.5, 1.0, 2.2 |
| CL-60m | 817 | -0.2 (-0.09) | +2.6 (1.32) | 5.3 | 3.3 | 5.3, -5.2, -0.3 |
| CL-end | 817 | +1.0 (0.27) | +3.9 (1.02) | 9.4 | 7.3 | 13.2, -2.4, -7.3 |
| pooled-60m | 3240 | -0.010 sd (-0.40) | | 0.061 sd | | |

At 60 minutes this is a real "no": every upper bound is below 3x cost. To the session end, ES and RTY could still hide 6-7 bp.
Why: high volume and a large move come together (correlation 0.5-0.6); heavy volume marks the moment the news is priced, not the start.

Extension (added after seeing the table): RTY's *low*-volume moves went on. That is about 1 of 25 numbers looked at, so it was only repeated in two markets not looked at yet, no strategy:

| Variant | n | bp (t) | visible | years |
|---|---|---|---|---|
| quiet-NQ-60m | 1059 | +0.5 (0.61) | 2.2 | 0.4, 0.9, 0.4 |
| quiet-NQ-end | 1059 | +2.5 (1.45) | 4.2 | 2.1, 5.5, -0.3 |
| quiet-YM-60m | 695 | +0.4 (0.47) | 2.2 | -1.0, 1.8 |
| quiet-YM-end | 695 | -0.4 (-0.22) | 5.0 | -0.6, -0.3 |

Not repeated. In RTY itself 2019 gives +0.4 bp, and without the 10 best days +4.9 falls to +1.2 bp (less than the 1.6 cost).

## A1-H2 RTY's late morning is unfinished at 11:00: FAILED
Reason: thinner, less watched market, slower diffusion. Entry 11:01, n 593.

| Variant | bp (t) | visible | years |
|---|---|---|---|
| own-13:00 (own 09:30-11:00 move) | -0.5 (-0.24) | 4.9 | 3.6, -1.0, -1.5 |
| own-close | -0.5 (-0.16) | 7.3 | 5.6, -1.3, -2.0 |
| vsNQ-close (RTY's move minus NQ's) | -0.9 (-0.32) | 7.3 | -1.3, -5.7, 3.9 |

The bigger half of the moves is no better (+0.4, -0.1, +1.6 bp). RTY neither goes on nor catches up with NQ.

## A1-H3 A move on drying volume turns back: FAILED
Reason: liquidity givers unload when no new order follows. 60-minute move of usual size or more, second-half relative volume < 0.8 of the first half. Expected sign: minus. Horizon 60 minutes.

| Variant | n | bp (t) | baseline, volume not falling | visible | years |
|---|---|---|---|---|---|
| ES | 363 | +0.6 (0.40) | +0.6 (0.69) | 3.6 | 1.2, -0.1 |
| RTY | 459 | -2.3 (-1.71) | +0.5 (0.44) | 3.3 | 2.6, -2.2, -4.6 |
| GC | 510 | +0.8 (0.91) | -0.6 (-1.00) | 2.1 | 2.0, -1.4, 1.7 |
| CL | 549 | +1.3 (0.57) | +3.2 (1.68) | 5.8 | 2.5, -0.2, 1.8 |
| pooled | 1881 | +0.005 sd (0.23) | | 0.056 sd | |

Volume always falls into midday; measured against the same clock minutes, nothing is left.

## A1-H4 Night move confirmed by the first 30 minutes goes on: FAILED (weak test)
Reason: news from the night can only be acted on from the US open, and that takes hours. Night move >= 0.5x usual, first 30 minutes agree; entry minute 31, exit session end. NQ left out (its opening candle is frozen).

| Variant | n | bp (t) | nights that disagree (t) | visible | years |
|---|---|---|---|---|---|
| ES | 145 | -1.2 (-0.18) | -1.1 (-0.19) | 15.8 | 3.5, -4.7 |
| RTY | 174 | +0.2 (0.03) | -6.9 (-1.04) | 15.4 | -5.3, -6.9, 8.6 |
| GC | 220 | +0.4 (0.12) | -1.2 (-0.49) | 7.8 | -4.1, 7.7, -2.1 |
| CL | 219 | +9.8 (1.04) | -0.9 (-0.10) | 23.5 | 14.1, 33.9, -18.8 |
| pooled | 758 | +0.021 sd (0.51) | | 0.102 sd | |
| pooled-large-night (>= 1x) | 469 | +0.044 sd (0.79) | | 0.140 sd | |
| pooled-high-night-volume (>= 1.2x) | 222 | -0.046 sd (-0.55) | | 0.204 sd | |

It missed its registered limit (pooled t 2). High night volume, which should have helped, made it worse. But the test sees only large effects; a small one (about 5 bp in ES/RTY) is not excluded.

## Checks (`crosscheck.py`)
- H1 rebuilt with the harness's own fills: all eight numbers within 0.15 bp, no trades dropped.
- A planted +6 bp after RTY high-volume moves was found as +6.0 bp.
- Harness: no fault found. The full `harness.run` with stops, targets and coin test was not used, because no raw effect justified it.

## Limits
- Project notes could not be searched: the Projects tool does not exist in this session. The charter's list of dead ideas was used instead.
- Side columns (low volume, long/short, disagreeing nights) were seen too, so the real number of looks is higher than 28. That only strengthens the "no".
- RTY, ES and YM have no contract column; relative volume near rolls is distorted for a few days.
- ES, RTY, YM and NQ move together: four index markets are not four independent tests.

## Next
1. H4 on more years per market (the only test here that lacked observations), same rule, no new filters.
2. Stop looking for direction in a market's own price and volume at 30-60 minute scale: well tested here, empty.
3. Use volume where it can work, as a forecast of the *size* of the next hours (stops, position size), not direction.

Order to rerun: `check_data.py`, `register1.py`, `run1.py`, `register2.py`, `run2.py`, `crosscheck.py`, `verdicts.py` (registrations only work once; a rerun of `run*.py` adds duplicate result rows, counted once).
