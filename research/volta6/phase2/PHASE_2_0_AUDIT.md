# Volta 6, Phase 2.0: data and research audit (31 Dec 2026)

**Status: audit and plan only. No strategy was run, nothing was registered, no variant counted.** For NQ, gold and oil outside 2017-2019 only time stamps were read, no prices.

## Short answer
1. **NQ is used up for price-only ideas.** All six families in the brief have been tested there, mostly without success. More variants on 2017-2019 will mainly produce lucky finds.
2. **Clean validation data does exist, but not for NQ.** Currencies, bonds, silver, copper, gas, grains and the Dow have 2019 - May 2026 on file, never opened according to our notes. This is the most valuable asset for Phase 2.
3. **I did not find those files on the computer linked to this chat.** Our notes place them on the other PC. Without them only NQ, gold and oil can be researched.
4. **My expectation: most likely no new edge.** Three questions are worth asking, a fourth is parked. I would stop after them if they fail.

## 1. Architecture
| Part | State | Weakness |
|---|---|---|
| Control strategy `viewer-notrail v1` (`research/volta6/viewer_trend/engine.py`, trail=0, delay=1) | sha256 c7f98018...8e, unchanged; 426 trades, +0.2497R reproduced today | It is research code. No version trades live and its paper test is not in the repo |
| Price door `volta6/data.py` | shows 2017-2019 only | A convention, not a lock: files for 2020 on lie next to it |
| Test harness, registry (17 fields), search | work | Gate 0, harsh fills and verdicts are not enforced by code. The brief's "when should it fail" field is missing |
| Research memory | 155 old entries plus the agents' books | Today's weekly sweep and "Trader MNQ" tests are only in the project notes, so the search misses them. Counters in `ideas.json` are out of date |
| Payout judge | works | Compares with the opening candle, which failed its exam |

## 2. Data inventory
| Data | Period | Where | Checked today |
|---|---|---|---|
| NQ 1 minute, contracts marked | 2014 - 30 Jan 2026 | repo | yes |
| Gold, oil 1 minute, with buy/sell volume | full from 2011 to Jun 2026 | repo | yes |
| NQ, ES, YM, RTY, gold, oil 1 minute | since Oct 2026 | repo | file list only |
| US news with forecast and result | 1990 - Sep 2026 | repo | yes, 2017-2019 |
| QQQ and NDX option snapshots | since Nov 2026 | repo | file list only |
| ES, YM, RTY, currencies, bonds, metals, energy, grains, 1 minute | 2006 (some later) - May 2026 | other PC | no, from notes |
| NQ per minute with order sizes | Jun 2011 - 2018 | other PC | no, from notes |
| SPX options, every trade | 2019 - Feb 2026 | old PC / Google Drive | no, from notes. No "Parquet" folder seen on the linked computer |

Missing: order book history, ES ticks, NQ order sizes for 2019.

## 3. Data quality
2017-2019, counted today:
| | NQ | Gold | Oil |
|---|---|---|---|
| Weekdays with day-session bars / full / short | 772 / 744 / 28 | 773 / 749 / 24 | 773 / 750 / 23 |
| Broken candles, duplicates | 0 | 0 | 0 |
| Contract changes / during a day session | 12 / 0 | 15 / 0 | 36 / 0 |
| Largest 1-minute move | 1.20% | 0.80% | 2.03% |

- **Correction to our notes:** Sunday evenings are not missing in NQ. The file has about 18,000 Sunday minutes a year; the loader throws them away. Overnight ideas for Mondays are affected. The control strategy trades only the day session; whether its 5-minute indicators on Monday mornings shift was not tested.
- The files on the other PC have **no contract column**, so rolls are unmarked. Days around a roll must be dropped.
- NQ order-size columns jump in mid-2017 and can't be compared across that point.
- Survivorship: no issue within one futures market. Selection: these markets were kept because they are liquid today.
- The 2018 volatility year dominates everything: median NQ day range 66 / 132 / 94 bp in 2017 / 18 / 19.
- The origin and licence of several files are unknown.

**Costs per round trip (bp):** NQ 0.71, ES and YM 1.0, gold 1.5, RTY 1.6, bonds 2.0, oil 6.0. Currencies about 1.5, grains about 6. The control also shows one minute later and harsh fills. The cost has only been measured for NQ, on a few calm days.

## 4. What has been tested
About 2,900 counted variants, plus 796,241 in the old automatic search. Register: 77 failed, 45 inconclusive, 26 known facts, 7 in forward validation. Volta 6 agents: 29 hypotheses, none passed.

| Family in the brief | Already tested | Result |
|---|---|---|
| A. Mean reversion | fast moves, VWAP bands, high volume, midday, index spreads, crashes, overnight | failed; one-minute crashes give back 0.5% in NQ |
| B. Volatility expansion | quiet nights, volatility surprise, brackets, tail days | failed. Size can be forecast, direction cannot |
| C. Failed breaks, sweeps | yesterday, Asia, London, week, opening range, noise band | failed, up to 69% wins and still a loss |
| D. Continuation | last half hour, 11:30, 14:00, pullbacks, VWAP return, 50-day highs | only the noise-band / video family survives, in NQ |
| E. Opening range | candle, 15 minutes, retests, about 174 million combinations | opening candle failed its exam (t 0.99); only new days count |
| F. Time of day | London, Asia, European close, settlements, month end, home hours | real but smaller than costs |
| G. Other | order flow, bonds, VIX, breadth, gamma, news, neural net | no direction |

The word "sweep" or a new filter doesn't make any of these new.

## 5. Protected and usable years
| Market | Discovery | Confirmation | Final exam | How clean |
|---|---|---|---|---|
| NQ | 2017-2019, heavily used | 2020-2021 | 2022 - Jan 2026 | **Not clean for price ideas:** old search, opening candle and video strategy have seen it |
| Gold, oil | 2017-2019 | 2020-2021 | 2022 - Jun 2026 | Partly used by the old search (about 30,000 settings each) and flow tests |
| ES | 2017-2018 | 2019-2021 | 2022 - May 2026 | Partly used (Asia-high study to Jan 2026). 2019-2021 reserved for the frozen ES/Dow test |
| YM | 2017-2018 | 2019-2021, same reservation | 2022 - May 2026 | Not opened |
| RTY | Jul 2017-2019 | 2020-2021 | 2022 - May 2026 | Not opened |
| **Currencies, bonds, silver, copper, gas, grains** | **2017-2018** | **2019-2021** | **2022 - May 2026** | **Not opened, by our notes** |

NQ 2014-2016 and Feb - Dec 2026 stay closed. Used so far: 0 of 10 confirmations, 2 of 5 exams.

**Smallest net edge a test can see** (80% chance, one trade a day, wide stop; tight stops need about twice as much):
| Days | Limit t | Edge |
|---|---|---|
| NQ 2017-2019, about 726 | 2.5 / 3.5 | +0.12R / +0.16R |
| Other markets 2017-2018, about 485 | 2.5 | +0.15R |
| The same, three independent groups together | 2.5 | about +0.08R |
| Exam 2022 - May 2026, about 1,090 | 2.33 | +0.09R |

Two years in one market can't find a normal edge. **Only questions that apply to several unrelated markets, or several times a day, are worth asking.**

## 6. Research opportunities and priorities
Ranked by new information, a named payer, power and overlap with the original. No results were looked at.

| # | Question | Who pays, and why | Why it isn't a repeat | Main doubt |
|---|---|---|---|---|
| **1** | Do clean intraday trends go on in currencies, bonds, metals and grains, with one published rule, unchanged, all groups added up per day? | Large orders are split over the day | Other markets move independently of NQ, so it could truly diversify. One rule, no tuning | **Close to a repeat:** the noise band failed in gold and oil, and bonds and new highs failed in other forms. Our rules call this a duplicate, so it needs your exception |
| **2** | Does signed SPX option flow during the day push the index afterwards? | Dealers must hedge what customers buy and sell | Really new information; so far only daily option numbers were tested | Data must first be found and prepared. Only 2019-2020 for discovery. Same-day options have grown a lot since |
| **3** | Do NQ pushes made by small orders turn back more than equal pushes with big orders? | Stops and late buyers pay at once | Parked idea: price alone failed, order size is new | About 1.5 comparable years, 2019 must be converted. Validation in NQ only on new days |
| **4, parked** | Do bonds fall into Treasury auctions and recover afterwards, within the day? | The Treasury sells on fixed dates | Tested only with daily yields | Published size is about as large as the cost, and 2017-2018 has fewer than the 300 trades our gate needs, so it can't pass on those years |

**Not proposed:**
- More NQ price patterns, sweeps, ranges or hours.
- Bond, currency and gold moves after US numbers: 426 usable news days in 2017-2019, about 280 without 2019, below our 300 limit. In NQ almost the whole move is over within 5 minutes.
- Quiet-hour reversal in currencies: moves too small for the cost.
- Machine learning on the same prices.

**Already waiting:** noise band on ES and Dow 2019-2021 (approved, needs the other PC). It is useful, but it's the same kind of bet as the original.

## 7. Validation method
1. **Gate 0 before any run:** payer, duplicate check, power counted with coin directions, median stop at least 20 times the cost, and when it should fail.
2. **Budget:** 3 questions, one main version and at most 2 neighbours each, 9 variants in all. Every one is reported.
3. **Discovery:** today's gate 1, unchanged: 300 trades, net at least +0.05R, t 2.5 (3.5 above 20 variants), most years positive, neighbours positive, positive one minute later and with harsh fills. Groups are added up per day so related markets don't inflate the sample. Also without the best 5% of trades.
4. **Independence, only for survivors:** overlap, daily and monthly correlation, results on the original's losing days and in its drawdowns, added value next to it.
5. **Confirmation** once, rules and code frozen. **Exam** once, with your yes. Then new days.
6. **Payout simulation** only after confirmation. First check that the firm allows the market and a micro contract exists.
7. **Labels:** discovery gives at most PROMISING. VALIDATED needs confirmation and exam. PRODUCTION CANDIDATE also needs new days with realistic fills.

"Walk-forward" adds little here, because the rules have almost nothing to tune.

## 8. What could invalidate the research
- **Too much searching.** After about 2,900 variants a good-looking NQ result proves little.
- **"Never opened" rests on our notes.** I couldn't check it for the other PC's files.
- 2017-2018 is short, and 2018 dominates.
- Unmarked rolls can create false jumps.
- Costs outside NQ are assumptions, not measurements.
- Published rules were often designed on years that overlap our tests.
- A real edge can still be useless for payouts if it is too slow or too swingy, and neither firm has confirmed fully automated trading to us in writing.

## 9. Recommendation
- Do questions 1 and 2 first, 3 only if the data turns out to be good.
- **Stop rule:** if none of the three passes discovery, end the search on old data.
- At the same time let new days pile up for the unchanged original. Every day without the paper test is lost clean evidence.

## Decisions for the owner
1. Approve this plan, including the 9-variant limit and the stop rule?
2. Exception for question 1, although it is close to earlier failures?
3. Open this chat's folder access on the other PC (`Documents\data\futures_1min`), read-only?
