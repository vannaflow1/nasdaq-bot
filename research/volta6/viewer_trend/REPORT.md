# Viewer trend (VT): 5-minute intraday trend with efficiency ratio and noise band, 30 Dec 2026

**Source:** strategy a viewer sent to the YouTube channel Algovibes ("A Viewer Built a Day Trading Strategy I Couldn't Break"). Author's years 2020-2025, video 2020-2026. 2017-2019 is outside both.
**Rule:** see `register.py` (written before the run). Settings missing in the video come from two public rebuilds (EMA 16 rising over 3 bars, efficiency ratio over 20 bars, simple ATR 14). None of their code was used.

## Result in NQ, 2017-2019, after costs (0.71 bp a round trip = 2 points at today's price), in one full minute late
| | trades | net R | total | t | win | deepest fall | 2017 / 2018 / 2019 |
|---|---|---|---|---|---|---|---|
| base (trailed stop) | 430 | +0.209 | +90R | 2.62 | 40% | 14R | +0.08 / +0.40 / +0.15 |
| notrail (first stop, out 15:55) | 426 | +0.250 | +106R | 2.57 | 37% | 23R | +0.09 / +0.56 / +0.11 |
- **Gate 1: both pass.** Coin direction: p 0.001, median coin +19R before costs, strategy +105R. All 8 neighbouring settings and timings positive (+0.16 to +0.28R). At the point costs of those years (0.72 points): +0.189 / +0.230R.
- **Parts:** the noise band does the work (without it +0.04R). The efficiency ratio helps some (without it +0.14R, 666 trades). The moving average changes nothing at all: same 430 trades. The 8-bar breakout is not needed (without it +0.215R, 487 trades).
- **Weak sides:** without the best 5% of trades -0.04R. 2018 brings 63% of the profit. Longest wait for a new high 150 days, 11 losses in a row. Shorts +0.15R, longs +0.26R.
- **ES, YM (2017-2018), RTY (Jul 2017-2019):** base +0.047, +0.045, -0.001R; none near significance. The order fits the video.

## Is it new?
Mostly not. Daily results correlate 0.66 (base) and 0.77 (notrail) with the published noise band that is already in the paper test, 0.36 / 0.43 with the opening candle. 335 of 384 trading days are noise-band days too, 97% on the same side. What is left after the noise band: +1.45 bp a day, t 1.5 (notrail +0.95, t 0.9): not proven.

## Payout engine (first trade of each day, 384 days; half of the measured edge)
Alone: -$54 a year (base), -$51 (notrail). Edge money $401 and $180, needed $500. Next to the best policy (opening candle, +$1,553 on the same days) it adds $0, needed $250. **Gate 2: failed.** With the full measured edge alone +$582 and +$282.

## Checks
Signal rebuilt from raw minutes on 354 bars: 0 differences. Whole strategy written a second time as a plain loop: 429 of 430 trades identical, the other version misses one (4 Jan 2019). Stops filled at the open after a gap. 20 variants, all registered before the run.

## Verdict
VT-H1 PROMISING as an edge (gate 1), not useful for prop payouts so far (gate 2). VT-H2 INCONCLUSIVE. 2020-2021 can't confirm it because the author chose his settings there. Only new days can.
