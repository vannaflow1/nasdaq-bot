# Data and backtest audit, 25 December 2026

Every number below was measured on the stored files. Nothing outside this folder and its test was changed.
Re-run the data checks: `python research/core/dataquality.py` (about 4 s; `--history` adds the 2014-2026 minute file).

## Confirmed defects

| # | What is wrong | Where | Evidence and size |
|---|---|---|---|
| 1 | The futures archive changes contract without a label, inside the cash session. NQ steps up about 1% in the 10:30 Chicago bar on 14 Dec 2026. | `tools/bar_archive.py:37` stores Yahoo's continuous series; `sealed.py:170` gives every bar one symbol; `tools/dukascopy.py:96` carries yesterday's levels over | NQ / QQQ spot is 41.09-41.14 up to 10:21 and 41.53 from 10:35 (+1.04%); the bar runs 26,480.75 to 26,770.50. Removing about 275 points from the later bars changes F13 from 58 to 56 trades and from +4.53R to +4.14R (6 Nov - 23 Dec). F10 / F12 change by less than 0.01R. |
| 2 | Suspect print in the archive: NQ 30 Oct 2026 14:03 opens at 29,562 after 28,234 and closes at 28,295, after 9 missing minutes. ES, YM and RTY show the same pattern. | no price check in `tools/bar_archive.py` or `sealed.py:169` | Day range 1,329 points instead of 628. With the wick capped, F10 / F12 go from -1.03R to +0.12R that day and stop slippage from 6 to 2 ticks. Approximation: 10-session band, because the proxy warm-up data cannot be fetched here. Not proven false: needs a second source. |
| 3 | Forward days without a stop forecast: 12 and 23 Nov 2026. | `sealed.py:80` (`nq_fc_frac`) | The evening rows of 11 and 20 Nov do not exist in `brain_memory.csv`, `brain_preds.csv`, `qqq_closes.csv`, `gex_history.csv`. 20 Nov: CBOE answered 403 all day (chain log). 11 Nov: cause not recorded; chain downloads worked that day and git history here starts on 1 Dec. Nothing backfills a missed evening. The archive's 16 and 19 Oct also have no forecast, before the forward tests began. |
| 4 | Chain days 20 Nov - 2 Dec missing (8 trading days, both symbols). | `tools/chain_snap.py:19` (fixed) | 20 Nov: HTTP 403. 23 Nov - 2 Dec: `No module named 'cboe'`; fixed by commit 82f48bc8 on 3 Dec. The quotes are lost. |
| 5 | Dead or old chains are saved as good data. | `tools/chain_snap.py:31` (no holiday / half-day rule), `:116` (no quote check) | QQQ 9 Dec: not only 09:36 but 22 snapshots, 09:36-14:51, all with quote time 12:33 UTC and every bid and ask zero. NDX is stale in the same 22. 25 Dec (closed): 7 per symbol. 24 Dec: 12 per symbol after the 13:00 close. |
| 6 | News and FOMC slippage is zero in forward tests. | `strategy_lab.py:115-126` | `knowledge/session_table.csv` ends 15 Dec 2025; missing sessions become 0 extra ticks. In the history 1,651 of 2,994 sessions carry 1-3 extra ticks, so forward fills are slightly kinder than the backtest. |
| 7 | "Yesterday" is the previous row, not the previous session. | `test_engine.py:28`, `:39` | 33 of 2,993 rows follow a gap, so `r1` / `p_*` are stale there. Example: `r1` for 12 Nov is the 11 Nov return. Stale, not look-ahead. |

Chain timing: until 17 Nov there were 3-8 snapshots a day and 10 days end more than 15 minutes before the close
(GitHub skipped scheduled runs; on 17 Nov the last is 12:20). Since 3 Dec there are 25-27 on a full day.
CBOE's `quote_ts` is the time the file was made. The newest trade in it is never younger than 15.0 minutes (all 545 QQQ
files), and NQ matches the QQQ spot best with a 15-minute lag (4.1 bp scatter, 20.9 bp without lag). Using `quote_ts` is
not look-ahead, but prices at that time are 15 minutes old: the 15:51 file holds 15:36, the 09:36 file holds 09:21.

## Checked, no problem found

- NQ history: 4,174,598 bars, no duplicates, right order, no impossible bar, all prices on the tick.
- The lab's 390-minute sessions equal the raw file on every one of 1,167,531 bars (open, high, low, close, volume).
- Daylight saving: the 08:30 volume jump is present in every month (weakest 3.3x).
- History rolls: 48, none inside the cash session. Yesterday's levels are blank after each roll and otherwise correct.
- Stop before target in the same bar, no target on the entry bar, one tick through for limits: the code does this.
- Bars that open beyond the stop would be filled too kindly (`strategy_lab.py:366`), but it does not happen in practice:
  0 of 1,994 full-stop exits in F10; 0.1% of F4 trades change, by at most 0.1 point.
- Look-ahead: outcomes (`y_*`) and negative lags are refused; memory dates are always before the session; the 20-day
  range uses past days only (median error 0.00003 points of a percent). Highest link between a `k_*` column and the same
  day's return: 0.135 (payrolls surprise). The other columns were screened this way, not rebuilt from source.
- Stored archive bars are rewritten nightly, typically by about 1 bp in December: small vendor revisions.

## Known limits and opinions

- 18 sessions with 300+ minutes are not in the lab, including 16 and 18 March 2020. Extreme days are under-represented.
- Half days are never traded in the lab or the archive tests.
- `ewma_sd` (`strategy_lab.py:103`) includes the price step on the 48 roll days.
- Opinion: 0.25 point ($0.50) per micro round trip looks low; compare it with the real account statement.
- Not checked: gold and oil minute files (no parquet reader here), the Dukascopy proxy (host blocked), options prices.
