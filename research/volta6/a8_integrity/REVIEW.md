# a8_integrity: independent review of Volta 6 (29 Dec 2026)

**Short answer.** The arithmetic is right: every number I rebuilt with my own code came out the same. "None of 213 variants passes gate 1" is true. "There is no edge here" does not follow: gate 1 on these years is nearly blind below about +0.14R gross (NQ) and +0.19R (ES), and higher still where the limit is t 3.5, as it is for most of the programme.
Scripts: `c1_data.py`, `c2_book.py`, `c3_reproduce.py`, `c4_plant.py`, `c5_power.py`, `c6_harness_bias.py`; outputs `o_*.txt`.

## 1. What gate 1 can see (planted edges, real bars, untouched harness)
Coin signal per day known at 10:30, steady drift from 10:31 to 15:59, no target, 200 worlds per line. Stop 1.0 = the usual move of the rest of the day. "True gross" is the mean gross R of the trade. Neighbours were not tested, so real pass rates are a little lower.

| Market, stop | trades | true gross | mean net | mean t | passes at t 2.5 | passes at t 3.5 |
|---|---|---|---|---|---|---|
| NQ, 52 bp | 726 | 0.08 / 0.12 / 0.20 | .065 / .106 / .187 | 1.8 / 2.9 / 4.9 | 22% / 66% / 100% | 4% / 24% / 96% |
| NQ, 52 bp, 45% of days | 326 | 0.08 / 0.12 / 0.20 | .059 / .099 / .180 | 1.0 / 1.8 / 3.2 | 7% / 25% / 72% | 0% / 4% / 42% |
| ES, 34 bp | 477 | 0.08 / 0.12 / 0.20 | .050 / .089 / .169 | 1.0 / 1.8 / 3.4 | 4% / 20% / 86% | 0% / 4% / 50% |
| ES, 20 bp | 477 | 0.08 / 0.12 / 0.20 | .029 / .069 / .149 | 0.4 / 0.9 / 2.0 | 0% / 2% / 27% | 0% / 0% / 2% |
| no plant, all four | | 0 | | | 0% | 0% |

- **Could see (80%):** about 0.14R gross in NQ and 0.19R in ES with daily trades at t 2.5; about 0.175R and 0.24R at t 3.5 (computed from the standard errors above).
- **Could not see:** 0.08R anywhere; 0.12R in ES; 0.12R in NQ at t 3.5; anything under 0.20R in a rule that trades on fewer than half the days.
- The t limit does nearly all the blocking. The gate itself is not faulty: no false pass in 800 worlds without a plant.
- Trades needed for 80% at a daily spread of 1R: true 0.08R in NQ about 2,600 (10 years) at t 2.5; 0.12R about 1,000 at t 2.5 and 1,700 at t 3.5.
- Raw looks: of 174 looks with a bp figure, 54 could have found an effect of 3x cost with 80% power (t 2); 92 exclude it (one-sided 95%). My cost and sign mapping is approximate (`o_power.txt`).

## 2. Faults, by importance
1. **Printed "sees" sizes are too small.** `smallest_edge_seen_80pct` and most "visible" columns use 2.49 standard errors (disclosed): 80% power for t 1.645. The gate asks for 2.5 or 3.5, which needs 3.34 or 4.34. So they understate by 1.34x and 1.74x (ES 11:30: printed 0.112R, really 0.15R and 0.195R). a3 and a5 use 2.8, right for t 2.
2. **`round2/round3.py` line 21 breaks the data limit.** `S.load()` opens `knowledge/strat_bars.npz` and its session table (the loader says 2014 to Jan 2026) and cuts to 2017-2019 afterwards. The charter bans `strat_*.npz` by name. What is printed covers Jul 2017-2018 only and I found no later result used, but the lock was bypassed. The same line computes an opening-candle series and its overlap without registration. Fix: build it from `data.bars("NQ")`.
3. **Stale `prev_close`.** `days()` drops half days and holiday sessions, so the next day's `prev_close` is two or more sessions old: 20 days in NQ, 13 in ES and YM, 17 in RTY. It touches the band, overnight and pair tests. Leaving those days out: band ES t 1.36 to 1.61, YM 0.83 to 1.06, RTY 1.02 to 0.82, mean of three 1.35 to 1.44; hedged pair gross t 2.11 to 2.32. No verdict flips.
4. **Roll blanks by calendar** (days 6-15) remove 63 of 497 ES days, and three NQ contract changes fall after day 15 (17 Sep 2018, 17 Jun and 16 Sep 2019). Whether ES, YM and RTY rolled then too can't be proven from the bars. Without days 16-21 of roll months the hedged pair falls from t 2.11 to 1.66 gross.
5. **Early results use the old harness.** a1-a6 ran before stops were rounded to the tick. Effect where rerun: ES 11:30 +0.130R to +0.126R.
6. **The book has weak proof of order.** Registrations often stand seconds before the first result, in an untracked, editable file. The order is right in all seven books; the thinking time can't be verified.

**No leak found in:** entry delay (one full minute, tested); VIX (row of the day before; same-day correlation with NQ -0.74, so dates are right); a4's forecast, all betas and scales (past days only); 1-minute clocks of ES, YM, RTY, NQ_flow against NQ (best at 0 in every half year).
**Harmless:** `bfill` touches one day (NQ, 14 Nov 2018, 8 minutes). The day filter uses the whole day, but every dropped day I listed is a holiday, a half day or a thin RTY day in Jul 2017. NQ_flow picks the contract that was busier the day before (code read; source files are gone, so not rebuilt); closes match NQ in 99.5% of minutes.
**Is the harness generous?** With every minute's direction flipped by a coin, both sides together make 0.00R at normal stops in NQ and ES; at 0.6 and 0.3 of normal, NQ shows +0.010R and +0.022R, ES 0.00R and -0.02R. So a5's "both sides win" is mostly in the real bars (NQ +0.05R at stop 0.6, t 1.7), not a harness fault, and not proven either.
Sunday evenings: only a2-H3 loses signals by it (Monday nights).

## 3. Reproduced (own code)
| Test | mine | theirs |
|---|---|---|
| ES 11:30 | n 391, +0.126R net, t 2.80 | 391, +0.126R, 2.80 |
| Band NQ | 588, +6.29 bp, net t 2.72 | 588, +6.29, 2.72 |
| Band ES | 397, +3.84 bp, net t 1.36 | 397, +3.84, 1.36 |
| Band YM / RTY | 364, +2.78 / 490, +3.92 | 364, +2.79 / 490, +3.92 |
| Hedged NQ-RTY | 496, +5.26 bp, t 2.11; **net +3.14, t 1.26** | 495, +5.41, 2.17; net t not given |
| a1 RTY to the end, high / low volume | 805, +1.76, t 0.69 / 963, +4.92, t 2.42 | +1.8, 0.69 / +4.9, 2.41 |
| a2 RTY/ES 120 | 102, +0.91, t 0.29 | 102, +0.9, 0.3 |

ES by entry time (my diagnostic, 19 looks): 11:00 +.03, 11:10 +.06, 11:20 +.10, **11:30 +.13**, 11:40 +.09, 11:50 +.06, 12:00 +.04. All 19 times from 10:30 to 13:30 are positive; their mean is +0.043R, t 1.2. It is a smooth hump, not one lucky minute, but 11:30 is its top and was picked after a look.

## 4. Registration discipline
- 29 hypotheses and 213 variants confirmed. None ran unregistered through the book, none before its registration. Five registered strategies were never run (a4 H2, H3), as reported.
- No limit was moved. a4 and a3 reran looks; both sets are in the book and disclosed.
- **More was looked at than 213:** a2's 5, 15 and 60 minute columns, a3's hourly tables, a4's regime splits, control arms, and round 3's overlap. a5 fixed strategy details after seeing effects (disclosed). This makes a "pass" harder to believe, not a "no".
- Table figures in the six reports agree with the books, apart from derived columns ("visible", upper limits). Round 2 and 3 have no REPORT.md.
- a6 quotes the hedged pair by its gross t (2.2). The number that counts, net t, is about 1.3.

## 5. Verdicts I would change
The charter calls "right sign, but the test can't tell" INCONCLUSIVE. Several registered limits ("t < 2 = rejected") call the same thing FAILED. Changes below follow the charter's wording.

| Hypothesis | now | should be | what failed, can it be fixed |
|---|---|---|---|
| A1-H4 night move confirmed | FAILED | INCONCLUSIVE | right sign, pooled t 0.5; no market excludes 3x cost. More years, same rule |
| A4-H3 VX residual | FAILED | INCONCLUSIVE | right sign, t 0.3; test sees 0.105 sigma, expected 0.08. Weak hint only |
| A3-H1 absorption, A3-H2 flow | FAILED | FAILED in gold and oil (main looks exclude 3x cost); NQ INCONCLUSIVE | NQ has 40-90 events (H1) and sees 10-11 bp (H2) against 2 bp needed. More flow years |
| R2-H1 band in ES, YM, RTY | FAILED | FAILED by its limit, but **not disproved** | right sign in all three; found 2.9 bp net, sees 6. Best candidate for more years, unchanged |
| R2-H2 ES 11:30 | FAILED | FAILED stands; drop the words "lucky minute" | a general late-morning trend of about 0.04R is neither shown nor excluded |
| L3 hedged pair | INCONCLUSIVE | keep, but weaker than written | net t 1.3; its registered 7 bp bar was missed; sister pairs averaged -1.0 bp |

Rightly FAILED: A1-H1 at 60 minutes, A1-H2, A1-H3, A2-H1, A2-H2, A2-H4, A4-H1, A4-H2, A5-H1 to H4 (wrong sign or 3x cost excluded; A5-H4 is a weak test, and A5-H3's second part, breadth at extremes, stays open in NQ), L1, L2, L4, R2-H3, R3-H1.

## 6. What I would do
1. Replace 2.49 by 3.34 or 4.34 in the harness, and refuse a registration whose expected size the test can't see.
2. Carry `prev_close` over half days, and remove `S.load()` from round 3.
3. Stop adding variants on 2017-2019. The only cure for section 1 is more days: one registered look each at the unchanged ES/YM/RTY band and the hedged pair. Opening years is the owner's decision.
