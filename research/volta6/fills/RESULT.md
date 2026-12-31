# Real fills of the video strategy, measured on NQ ticks, 16 Mar - 12 Jun 2026 (31 Dec 2026)

**Result: the baseline's cost assumption holds.** Measured 1.4 points per round trip with fees (95% range 0.7 to 2.1); the baseline charges 1.94. Slow case 2.5. In R the difference is about 0.01 either way.

Baseline `viewer-notrail v1` unchanged. Fill prices only: no trade result was printed, nothing tuned, no variant counted. The owner agreed to opening this period for fills only (the strategy had been tested on it once on 30 Dec).

Data: NQM26 ticks with bid and ask (Sierra Chart file, 34 million trades from 17 Feb), checked against NinjaTrader minutes: open and close identical in 98.7%, high and low in 99.9%. Same bars and roll as the test of 30 Dec: 39 trades; April 11 and May 14 as in that test. 19 stopped, 20 closed at 15:55, median stop 81 points.

| Points | n | Average | Middle | Worst 5% | Worst |
|---|---|---|---|---|---|
| Entry 0.5 s after the minute starts, against its opening price | 39 | 0.24 (+-0.55) | 0.25 | 2.6 | 4.0 |
| Same, price of the next real trade on that side (check) | 39 | 0.13 | 0.25 | 2.8 | 3.25 |
| Entry 1 s after | 39 | 1.03 (+-0.69) | 1.0 | 4.8 | 6.25 |
| Stop: first trade beyond it | 19 | 0.09 | 0 | 0.3 | 0.75 |
| Stop: worse of that and the quote 0.1 s later | 19 | 0.95 (+-0.68) | 0.25 | 4.4 | 5.25 |
| Half the spread at 15:55 | 20 | 0.39 | 0.38 | 0.8 | 1.1 |
| **Whole round trip with 0.5 points of fees** | 39 | **1.40 (+-0.69)** | 1.25 | 4.6 | 8.75 |
| Slow case: entry 1 s, stop 0.5 s, full spread at the close | 39 | 2.51 (+-0.79) | 2.25 | 7.0 | 8.5 |

## The close at 15:55
The price jumps in the first second after 15:55:00: 8.5 points in the middle of 63 days, up to 29. At 15:54 and 15:56 it is 3.3 and 2.0. The exit therefore landed between 21 points better and 16.5 worse than the model (20 trades, average 0.9 better, +-4.3). That is luck in both directions, not a measured cost, so it is left out of the 1.40. Including it the average is 0.76 (+-2.3). Single results will differ from the paper test because of this.

## What it means
- The harsh case of 30 Dec (halfway to the minute's worst price plus 10% stop slip) was far too harsh for this strategy: about 5 extra points on the entry against 0.24 to 1.03 measured.
- Costs don't explain a gap between +0.25R and +0.075R. What stays open is whether the edge itself continues.

## Limits
One quarter, 39 trades, delays assumed, no real orders. Quote is the one attached to the last trade; 15% of trades lie outside it, hence the check with the next real trade. Fees 0.5 points assumed (about $1 per MNQ round trip). NQ quotes stand in for MNQ. No first run was hidden: a run with the June contract alone gave 30 trades and nearly the same numbers (entry 0.36, stop 0.95); the closing exit was separated from the cost after seeing its size.

Run: `measure.py` (needs the tick file and NinjaTrader minutes, both private, never in the repo), `close.py`.
