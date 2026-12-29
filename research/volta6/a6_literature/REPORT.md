# a6_literature: report (2026-12-29)
Four papers turned into tests, 22 variants (20 registered before any price was looked at, 2 added to L3 afterwards). **Nothing passes gate 1. Three failed, one is inconclusive.**
Prices 2017-2019 only. Cost = harness base cost. bp = 1/10,000 of the price. Papers: PAPERS.md. Rerun: `l1_oil_inventories.py`, `l2_overnight_inventory.py`, `l3_index_reversal.py`, `l3_followup.py` (its `G.extend` line writes to the book again), `l4_crash_minute.py`; clock and data checks: `checks.py`; helpers: `common.py`; `register.py` and `verdicts.py` were run once.
Not done: the project notes (edge-engine-log, edge-engine-parts) could not be searched, because this agent has no Projects tool. Overlap was checked against the charter and the paper library only. L1 touches a topic that agent a1's registration file also mentions (seen by a text search, not read).

## L1: oil keeps going after the inventory report. FAILED
Reason: late-informed traders push the same way at the close (Xu et al. 2023, USO fund to July 2019). Our years lie almost wholly inside the paper's sample, so this is a check, not independent evidence.
Departures: CL future instead of the fund; the tradable version enters at 11:01 and holds to 15:59. Release days: Wednesdays without a Monday-Wednesday holiday that week, 130 in all; every one shows at least 3 times normal volume at 10:30 (median 13.7 times).

| Variant | n | Gross | Net R | t net | Years net R (2017, 18, 19) |
|---|---|---|---|---|---|
| raw_r3_r13 (slope) | 130 | -0.004 (paper +0.038) | | -0.2 (slope) | |
| rep_last30 | 130 | -0.5 bp | -0.054 | -4.5 | -0.03, -0.07, -0.07 |
| placebo_nonEIA_last30 | 589 | -0.3 bp | -0.052 | -11.0 | all negative |
| trade_from11 | 130 | +7.2 bp | +0.010 | 0.1 | +0.15, -0.19, +0.07 |
| trade_from11_big | 64 | -13.4 bp | -0.162 | -1.7 | all negative |

Why: the last half hour moves only 11 bp on average, so even the paper's own slope would give under 3 bp against 6 bp of cost. Big reactions should have carried on most and did worst. The from-11 test could only have seen 0.19R, so a small drift is not excluded; the mechanism has no support.

## L2: dealers unload closing inventory at the European open. FAILED
Reason: paid liquidity (Boyarchenko, Larsen, Whelan). 2017-2018 lies inside the paper's sample: not independent.
Departures: NQ volume by aggressor instead of ES order counts; one clock all year (no shift for the weeks when Europe and the US change their clocks apart); a 60 bp stop.

| Variant | n | Gross bp | Net R | t net | Years net R |
|---|---|---|---|---|---|
| raw_rsv, 02:00-03:00 per sd of closing flow | 492 | +0.3 (paper: negative) | | 0.7 (slope) | |
| rep_OD_all, NQ every night 02:00-03:00 | 492 | +0.9 | +0.003 | 0.3 | -0.01, +0.01 |
| dip_flow_NQ, 01:30-03:30 after net selling | 256 | -0.3 | -0.017 | -0.7 | -0.01, -0.03 |
| dip_flow_ES, same signal in ES | 256 | +0.3 | -0.013 | -0.6 | -0.01, -0.02 |
| dip_price_NQ, after a falling last hour | 318 | +1.2 | +0.009 | 0.4 | 0.00, +0.03, 0.00 |

Why: the paper itself expects about nothing at VIX 12, which was the median here. On the 30 nights after net selling with VIX above 20 the hour made +6.2 bp: the paper's direction, but 30 nights prove nothing. The NY Fed reports the drift at about zero for 2021-2025, so a better replication would still leave nothing to trade.

## L3: the index that ran ahead overnight falls back against its sibling. INCONCLUSIVE
Reason: overnight books are thin and one index overshoots (Della Corte, Kosowski, Wang; sample to 2014, so our years are independent of it). The dead list holds the single-market overnight reversal; this is the difference between two indices.
Test: relative overnight return (last regular minute to 09:30), then short the stronger and long the weaker at the 09:31 open, equal money, out at the 15:59 open. No stop. bp per unit in each leg; roll windows left out.

| Variant | n | Gross bp | Cost bp | Net bp | t gross | Years gross bp |
|---|---|---|---|---|---|---|
| raw_4idx (ES, YM, NQ, RTY, to 2018) | 316 | +2.1 | 2.2 | -0.1 | 0.8 | +0.5, +2.8 |
| rep_atopen_4idx (fill at 09:30, not tradable) | 316 | +2.5 | 2.2 | +0.4 | 0.9 | +0.3, +3.5 |
| pair_NQ_RTY | 536 | +4.4 | 2.3 | +2.1 | 1.7 | +2.2, +5.6, +4.1 |
| pair_to_1030 | 536 | +1.1 | 2.3 | -1.3 | 0.6 | -0.2, +1.7, +1.0 |
| pair_big_gap (above the 60-day median) | 254 | +3.2 | 2.3 | +0.8 | 0.8 | -5.9, +6.5, +2.8 |
| pair_sides_and_legs (added later) | 536 | RTY leg +8.7 (t 2.2), NQ leg -4.3 (t -1.0) | | | | |
| pair_hedged (added later, NQ leg sized by 60-day beta, mean 0.73) | 495 | +5.4 | about 2.1 | about +3.3 | 2.2 | |

What speaks for it: right sign in all three years, both sides positive (long NQ +6.4, long RTY +2.3), median +3.7, better once market direction is hedged out. The gain sits in RTY, the thinner contract, which fits the reason.
What speaks against it: not bigger after big gaps, little of it comes in the first hour, and without the best ten days +1.5 bp is left, less than the cost. "Always long NQ, short RTY" alone made +2.3 bp. The hedge was chosen after seeing the pair, at 22 variants (limit t 3.5).
The registered bar was 3 times the cost (7 bp), so there was no strategy stage and no R number. At +3.3 bp net and a daily spread of about 55 bp it takes about 1,750 days (7 years) to reach t 2.5; 536 days could reliably see only 6.3 bp.

## L4: a one-minute crash bounces. FAILED
Reason: forced selling into a thin book (Rif and Utz 2021, Nasdaq-100 shares to January 2019: about 31% comes back in the next minute). Departures: futures instead of shares; crashes at least 30 minutes apart; none in the first hour, because the yardstick needs 60 minutes. Entry two bars after the crash minute.

| Variant | n | Crash bp | Back in the next minute | 5 min after entry | 30 min after entry (t) |
|---|---|---|---|---|---|
| raw_NQ | 402 | -14.8 | 0.5% | -0.5 | +1.2 (1.0) |
| raw_RTY | 217 | -15.9 | 0.7% | -1.5 | +0.4 (0.3) |
| raw_CL | 526 | -31.7 | -1.2% | -3.3 (t -2.9) | -2.4 (-1.1) |
| raw_GC | 510 | -9.9 | 2.9% | -0.6 | -1.0 (-1.5) |

trade30_NQ: 402 trades, gross +0.021R, net +0.003R, t 0.1, coin p 0.18, one minute later +0.013R, years -0.02, +0.03, +0.01.
Why: the bounce does not exist in these futures even before costs; a 31% bounce in NQ would be 4.6 bp and we would have seen it easily (standard error 0.4 bp). My guess: in single shares much of it is the jump between bid and ask, or shares catching up with the future. Oil keeps falling a little instead, but 3.3 bp is about half its cost.

## What next
1. L3 hedged pair, unchanged, one registered look at 2020 and later (about 1,750 days, nearer 1,550 once roll windows are out: slightly short of what the test needs). Pass only if net after both legs has t of at least 2.5. Owner's or coordinator's decision; I opened nothing after 2019. Check first that the prop firm allows both legs at once.
2. A better version of the same reason: measure how thin RTY was overnight (volume against its usual), not how big the gap was.
3. Papers 7 and 8 are not worth a slot: too small for the cost, or far too slow for our data.

Harness and data: no fault found. Clock confirmed by the volume jumps at 09:30 and at the 10:30 oil report; the sign of the flow by its +0.37 correlation with the price move of the same hour.
