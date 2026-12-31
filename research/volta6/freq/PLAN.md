# Frequency expansion of the video strategy: phase 0 (31 Dec 2026)

**Status: audit and plan only. No new variant run, no parameter changed.**

## Baseline (frozen)
- `viewer-notrail v1`: research/volta6/viewer_trend/engine.py, trail=0, entry one minute late, cost 0.71 bp.
- Rules: 5-minute NQ, signals 09:40 to before 15:00 New York; close above rising EMA16, above the 8-bar high, efficiency ratio (20) > 0.40, outside the 14-day noise band (short mirrored); stop 2 x ATR14; out 15:55; one position; new signal only after a close back inside the band.
- Snapshot: snapshot/engine_baseline.py. Hashes: BASELINE.sha256. Check: `python research/volta6/freq/verify.py` (run before and after every experiment).
- Reproduced today: 2017-2019, 426 trades, +0.2497R, +106R, 11.8 trades a month.
- Brief's figures: Feb - 11 Dec 2026, 113 trades, +0.356R, +40.2R (brief says +40.68R), about 10.9 a month (brief says 10.3). That run used data on the PC and was not repeated.

## What limits frequency (2017-2019, counts only)
1,347 five-minute bars give a signal, 426 become trades. 905 are skipped because a trade is already open, 16 for other reasons (waiting for re-arm). Trades on 384 of about 732 sessions.

## Already tested before this brief (30 Dec 2026, knowledge/volta6/agents/m_viewer, TRAILED-STOP version)
| Change | Trades (base 430) | Net R (base +0.209) | Total R (base +90) | Deepest fall (base 13.7R) | Verdict |
|---|---|---|---|---|---|
| no 8-bar breakout | 487 | +0.215 | +105 | 20.2 | open |
| efficiency ratio 0.30 | 532 | +0.195 | +104 | 21.8 | open |
| no efficiency ratio | 666 | +0.140 | +93 | 24.6 | rejected: more risk for the same total |
| no noise band | 869 | +0.044 | +38 | 23.7 | rejected |
| no EMA | 430 | same | same | same | does nothing |
| ES / YM / RTY, same rules | 290-385 | -0.00 to +0.05 | -0 to +14 | 19-27 | nothing significant (RTY mid-2017 on, ES/YM 2017-18) |

These were registered as "for understanding only, never to pick a better version". Picking one now is selection on 2017-2019, so those years can't confirm it.

## Splits
| Years | Use |
|---|---|
| 2017-2019 | development |
| 2014-2016 | one frozen check per finalist, only with the owner's yes (baseline already seen there once) |
| 2020 - Jan 2026, Feb - Dec 2026 | closed |
| new days after registration | the only untouched validation |

**Limitation (brief, section 5): no untouched historical holdout exists.** Nothing can be VALIDATED or PRODUCTION CANDIDATE on old data. With trades spreading about 1.9R, 100 extra trades have a standard error of about 0.19R: a gain of +0.1R on added trades cannot be told from zero.

## Proposed experiments (not yet registered, not run)
| ID | Change, one at a time, on notrail | Note |
|---|---|---|
| B1 | no 8-bar breakout | seen on 2017-19 (trailed) |
| B2 | efficiency ratio 0.30 | seen on 2017-19 (trailed) |
| A1 | entries until 15:30 instead of 15:00 | new |
| A2 | London session | needs a new band anchor, so a separate strategy; define before any run |
| C1 | add a second position on a later signal | new; must beat simply sizing up the baseline |
Not planned: C2 re-arm (at most 16 signals), D (done above), E (noise band correlates 0.66-0.77, opening candle failed its exam).

## Acceptance (fixed before runs)
Total R per month up; total R divided by deepest fall not worse; added trades alone positive net; better in at least 2 of 3 years; survives one minute later and double cost; corrected for the number of variants (all counted). Passing on 2017-2019 means INTERESTING only. Each experiment is registered through volta6/registry.py (book m_freq) before it runs; failures are kept.
