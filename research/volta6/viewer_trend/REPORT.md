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

## Payout engine, CORRECTED on 30 Dec 2026 after the owner doubted the first answer (`prop.py`)
The first run gave about -$50 a year and was misleading: `payout.score --trades` only tries the plan of the best policy (MFFU Builder 50K). That account closes after 5 sessions without a trade; this rule trades on 384 of 732 sessions. The earlier reason "most accounts die before a big trend day" had not been measured.
| dollars a year after fees, first trade of the day | half edge | full edge | no edge | profitable years, half / full |
|---|---|---|---|---|
| Builder 50K, inactivity rule on, notrail | +51 | +657 | -362 | 27% / 43% |
| Builder 50K, kept active, notrail ($750 / $400) | +854 | +2,315 | -253 | 58% / 79% |
| Lucid Flex 50K, notrail ($400 / $400) | +838 | +2,030 | +62 | 45% / 64% |
| Lucid Pro 50K, notrail ($750 / $400) | +572 | +2,158 | -652 | 54% / 76% |
| Builder 50K, kept active, base | +607 | +1,813 | -373 | 53% / 73% |
| for comparison: opening candle, Builder 50K, same days | +1,553 | +2,454 | +621 | |
Only 23-31% of evaluations pass, 10-41% of funded accounts pay out once. Reason: 37-40% winners and falls of 14-23R against room for about 5 losses of $400. In the SAME account it still adds nothing to the opening candle (it shares the loss limit); a separate account would come on top.
Limits: plan and risk were chosen on the same 732 days (28 combinations x 49 risk pairs), so these numbers are rather too good. Several Lucid rules come from review sites only. Whether a tiny trade against the inactivity rule is allowed is not known.

## Checks
Signal rebuilt from raw minutes on 354 bars: 0 differences. Whole strategy written a second time as a plain loop: 429 of 430 trades identical, the other version misses one (4 Jan 2019). Stops filled at the open after a gap. 20 variants, all registered before the run.

## Verdict
VT-H1 PROMISING as an edge (gate 1). Gate 2 as written (same account as the best policy) still fails; alone it is clearly positive in a suitable account. VT-H2 INCONCLUSIVE. 2020-2021 can't confirm it because the author chose his settings there. Only new days can.

## Together with the opening candle, in separate accounts (`two_accounts.py`, 30 Dec 2026)
Only account settings were chosen, no signal changed. Chosen on one half of the days, judged on the other, both ways. Sessions from mid-2017 to 2019 (viewer notrail +0.33R there, more than its +0.25R over all days, so rather flattering). Dollars a year after fees.
| | half edge | full edge | no edge | middle year | years with profit | bad year (1 in 10) | cushion for fees | evaluations |
|---|---|---|---|---|---|---|---|---|
| opening candle, Builder 50K | +899 | +1,756 | +71 | +44 | 51% | -3,424 | 3,424 | 23 |
| viewer, Lucid Flex 50K ($400 / $400) | +1,197 | +2,980 | +80 | +34 | 51% | -719 | 719 | 5 |
| viewer, Lucid Pro 50K ($750 / $400) | +1,051 | +3,219 | -659 | +694 | 60% | -2,032 | 2,032 | 9 |
| candle Builder + viewer Flex | +2,096 | +4,736 | +151 | +1,256 | 61% | -3,250 | 3,818 | 28 |
| candle Builder + candle Flex | +1,220 | +2,574 | +36 | -371 | 47% | -4,216 | 4,329 | 30 |
Two different strategies in two accounts add up; the same strategy twice does not smooth anything. Daily correlation 0.29.
Weak spot of the opening candle: one minute later and without the gap filter it earned nothing in 2017-2019 (-0.014R), the viewer trend stays positive one and two minutes late.

## Why 753,404 searched strategies missed this (checked 30 Dec 2026, owner's question)
`prop_search.py`: every strategy had a target of 3R or less, none could hold a winner to the close; 56% used fixed stops of 10 to 60 points for 2014 (NQ about 3,700) as for 2021 (about 15,000); no noise band and no efficiency ratio in the grid. The viewer trend with a cap: 1.5R +0.077, 2R +0.127, 3R +0.193, none +0.250R. The noise band itself was found by the families (F2/F10), not by this search. So "755,617 patterns are dead" only holds for capped targets.

## Speed (`speed.py`, `need.py`, 30 Dec 2026)
Settings chosen for the chance of a payout within 42 sessions on one half of the days, judged on the other. Half edge.
- Fastest: opening candle, MFFU Builder 50K, $1,000 a trade in the evaluation, $700 funded. An evaluation passed within a month in 78% of cases (28% of single evaluations pass), first payout within 1 / 2 / 3 months 12% / 28% / 40%, middle case 94 sessions, first 3 months -$30 on average, 1 in 10 loses $1,391, 31 evaluations a year.
- Without any edge the same settings pay within two months in 27% of cases, with the full edge in 28%: this speed comes from the bet size, not from the strategy.
- Viewer trend: best 11% within two months. Both strategies in one account are slower, not faster. Builder candle plus a second account with the viewer trend: 32% within two months, 50% within three.
- What would be fast (invented strategies, best of 96 account settings each): 1 to 2 trades a day, 1-2R targets, +0.3R per trade after costs: 72-85% paid within two months. +0.2R: 47-63%. +0.1R: 22-38%.
