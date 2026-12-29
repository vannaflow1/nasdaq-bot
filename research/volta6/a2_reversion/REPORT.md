# a2_reversion: temporary dislocations and relative value

**Result: no tradable reversion found.** 4 hypotheses, 37 variants, all raw effects. No strategy was run through `harness.run`, because no effect reached 3x its round-trip cost (charter step 3). So there are no R figures and no trades file.

Scripts, run in this order from this folder: `test_lib.py` (hand checks), `p0_power.py` (spread and counts, no outcomes), `p1_register.py`, `p2_raw.py`, `p3_idio.py`, `p4_vix.py`, `p5_verdicts.py`. A second full run in a scratch book (`VOLTA6_BOOK`) gave identical numbers for all 37. Registration is one-time, so repeat it only in a scratch book.

## Common rules
- Entry at the open one full minute after the signal. Betas, normal sizes and VIX come from earlier days only.
- "Fade" = return against the dislocation in bp, before cost. "Net" = fade minus the base cost of all legs. "Upper" = top of the 95% range of the fade.
- The two-leg simulator reproduced a hand example (A +100 bp, B +50 bp, beta 1.2: gross 40, cost 2.8, net 37.2). One pair day, 12 fast-move events and a sample of residual events were rebuilt from raw bars and matched.
- Data: RTY and ES line up in time (1-minute correlation 0.79 at lag 0, about -0.02 at lag 1).

## A2-H1 Index spreads: FAILED
Reason: a large order moves one index; arbitrageurs are paid to close the gap. Tested: residual of 09:30 to 10:30 or 11:30 against beta x the other index (40 days before), held to 15:59. n and fade are for days beyond 1 z; the slope uses all days.

| Variant | n | fade | t | cost | net | upper | slope per z (t) |
|---|---|---|---|---|---|---|---|
| RTY/ES 60 | 121 | -3.2 | -0.8 | 2.7 | -5.9 | 4.2 | +0.3 (0.1) |
| RTY/ES 120 | 102 | +0.9 | 0.3 | 2.7 | -1.8 | 7.0 | -0.9 (-0.6) |
| RTY/NQ 60 | 189 | -1.5 | -0.5 | 2.1 | -3.6 | 4.5 | +1.7 (0.9) |
| RTY/NQ 120 | 174 | -1.8 | -0.7 | 2.1 | -3.9 | 3.6 | -0.8 (-0.4) |
| YM/ES 60 | 153 | -0.3 | -0.3 | 1.9 | -2.2 | 2.2 | +0.4 (0.6) |
| YM/ES 120 | 156 | +1.2 | 1.1 | 1.9 | -0.7 | 3.3 | -0.7 (-1.2) |

Why: the gap neither closes nor widens; it behaves like lasting news about that index. A small true edge (up to about 4 bp net in RTY/ES 120) can't be ruled out, but it would be under 3x cost.

## A2-H2 Fast 5-minute moves without scheduled news: FAILED
Reason: whoever must trade at once pays the other side. Tested: move above 4x or 6x the normal 5-minute move of that half hour (20 days before), exit after 30 minutes. Day = 09:35-15:00. Thin = 18:05-02:55 and 05:00-08:00. t clustered by day.

| Variant | n | fade | t | cost | net | upper |
|---|---|---|---|---|---|---|
| NQ day 4x | 2224 | -0.57 | -1.1 | 0.7 | -1.3 | 0.5 |
| NQ day 6x | 905 | -0.17 | -0.2 | 0.7 | -0.9 | 1.8 |
| NQ thin 4x | 4631 | +0.08 | 0.4 | 0.7 | -0.6 | 0.5 |
| NQ thin 6x | 1944 | -0.11 | -0.3 | 0.7 | -0.8 | 0.6 |
| RTY day 4x | 1511 | -0.87 | -1.2 | 1.6 | -2.5 | 0.5 |
| RTY day 6x | 428 | -0.75 | -0.5 | 1.6 | -2.3 | 2.2 |
| RTY thin 4x | 2398 | +0.55 | 2.3 | 1.6 | -1.1 | 1.0 |
| RTY thin 6x | 960 | -0.08 | -0.1 | 1.6 | -1.7 | 1.0 |
| GC day 4x | 2080 | -0.05 | -0.2 | 1.5 | -1.6 | 0.6 |
| GC day 6x | 752 | -0.85 | -1.3 | 1.5 | -2.4 | 0.4 |
| GC thin 4x | 3399 | -0.17 | -1.0 | 1.5 | -1.7 | 0.2 |
| GC thin 6x | 1102 | -0.60 | -1.5 | 1.5 | -2.1 | 0.2 |
| CL day 4x | 2451 | -0.11 | -0.1 | 6.0 | -6.1 | 1.7 |
| CL day 6x | 969 | -2.27 | -1.5 | 6.0 | -8.3 | 0.7 |
| CL thin 4x | 3140 | -0.22 | -0.5 | 6.0 | -6.2 | 0.7 |
| CL thin 6x | 1145 | -0.16 | -0.2 | 6.0 | -6.2 | 1.5 |
| NQ day 4x, VIX>=20 | 349 | -1.11 | -0.5 | 0.7 | -1.8 | 3.4 |
| RTY day 4x, VIX>=20 | 275 | -4.27 | -2.0 | 1.6 | -5.9 | 0.0 |

Why: once a full minute has passed, prices have settled at the new level. Fades of 5, 15 and 60 minutes (time profile, in the book) show no hidden reversal either. The mean is negative in 16 of 18 looks, but the looks overlap and none is significant after counting.

## A2-H3 Asian evening move, back by 10:30: INCONCLUSIVE (ZN failed)
Reason: thin quoting between 18:00 and 02:00 lets price run too far. Entry 02:01, exit 10:30, Tuesday to Friday, no roll nights. "Sees" = effect beyond 1 z that is found 80% of the time.

| Variant | n beyond 1 z | fade | t | cost | net | sees | slope per z (t) |
|---|---|---|---|---|---|---|---|
| RTY | 90 | +0.3 | 0.0 | 1.6 | -1.3 | 20 | -3.8 (-0.7) |
| ES | 79 | +1.8 | 0.4 | 1.0 | +0.8 | 12.5 | -4.2 (-1.2) |
| CL | 157 | -5.2 | -0.4 | 6.0 | -11.2 | 31 | -2.7 (-0.4) |
| ZN | 78 | -1.2 | -0.6 | 2.0 | -3.2 | 4.5 | +0.9 (0.9) |

Why: the slope has the expected sign in three markets, but the noise of 8 hours is far larger than the effect.

## A2-H4 RTY's own fast move against NQ: FAILED
Why this one: H2 says plain fast moves are information. A move RTY makes alone is not index news, so it is the cleaner sign of one large order. Tested: residual against beta x NQ above 4x normal, two legs. A 5-minute move is held 30 minutes, a 30-minute move 60.

| Variant | n | fade | t | cost | net | upper |
|---|---|---|---|---|---|---|
| 5 min day | 1343 | -0.12 | -0.3 | 2.1 | -2.2 | 0.8 |
| 5 min thin | 1099 | +0.29 | 1.2 | 2.2 | -1.9 | 0.8 |
| 30 min day | 445 | +0.32 | 0.3 | 2.1 | -1.8 | 2.3 |
| 30 min thin | 809 | +0.73 | 2.3 | 2.2 | -1.4 | 1.3 |
| 5 min day, VIX>=20 | 211 | +2.90 | 2.2 | 2.1 | +0.8 | 5.5 |
| 30 min day, VIX>=20 | 61 | +0.92 | 0.3 | 2.1 | -1.2 | 6.2 |
| 5 min thin, VIX>=20 | 422 | +0.51 | 1.1 | 2.2 | -1.7 | 1.4 |
| 5 min day 6x, VIX>=20 | 36 | +1.38 | 0.6 | 2.1 | -0.7 | 6.0 |
| 5 min day, VIX<20 | 1132 | -0.68 | -1.4 | 2.1 | -2.8 | 0.2 |

The VIX>=20 cell has the right story but not the evidence. Net t is 0.6, five of its 64 days carry 70% of the sum, and none of the three VIX>=20 sister settings confirms it.

## What I would do next
1. Best next idea: the opposite side in wild markets. With VIX>=20, RTY's fast moves carried on by 4.3 bp after 30 minutes and 9.6 bp after 60. I noticed this afterwards; 2018 carries it and 2019 points the other way at 30 minutes. It deserves one fresh, pre-registered test in years not used here, not a rule.
2. One single look at the H4 VIX>=20 rule and at the ES/RTY Asia slope, if more years are ever opened.
3. Drop price-only fading of intraday moves. Telling forced from informed orders needs order-book data.

## Limits
- The project notes ("edge-engine-log", "edge-engine-parts") couldn't be searched: this agent has no Projects tool. I relied on the charter's list of dead ideas.
- 2017-2019 is mostly calm: only 64 event days with VIX>=20 in H4. The result says little about 2020 or 2022.
- The red calendar has no oil inventory or Fed-speaker times. 08:30, 10:00, 10:30 and 14:00 were blocked every day for 10 minutes; delayed oil reports are not caught.
- H1 results use exact beta sizes. Whole micro contracts would match worse.
- No harness or data fault found.
