# Research log

## Round 1, 2026-12-25: audit of Volta
| Task | Result | Evidence | Status |
|---|---|---|---|
| Statistics audit | Family error limits add up to 0.23; F10/F12/F13 reuse seen years; power scoreboard runs at alpha 0; daily forward checks give 6.2% instead of 5.1% false confirmations | core/STATS_AUDIT.md, confirmed by red team | Defects open |
| Data audit | Contract roll inside the 14 Dec session; almost certainly false print 30 Oct 14:03 CT; forward days 12 and 23 Nov skipped; no news slippage in forward tests | core/DATA_AUDIT.md, confirmed by red team except the 58 to 56 trade effect | Defects open |
| Operations audit | Old search exhausted (111 December commits, 0 new); nightly session's option series unused; session loop runs outside market hours | ops/OPS_AUDIT.md, confirmed by red team | Needs owner decision |
| Domains | Auctions, insider filings, COT first; all have weak power or missing data | domains/ | No hypothesis tested |
| New tools | ledger, stats, dataquality | tests/test_research_*.py | Red team found 5 serious faults; fixed and covered by tests |

Not checked: official forward reruns (proxy feed blocked), run times and billing, a second source for the 30 Oct print.

## Decisions after round 1, 2026-12-25 (released as v4.0)
New tools merged. Off: NQ strategy search, option snapshots, Gemini agent, NQ idea tests with self-check, scheduled Claude sessions.
Bad-price rule drafted (approved the same day, see v4.1). First research area: Treasury auctions.

## Round 2, 2026-12-25 (v4.1): Treasury auctions, first study
Six tests registered before the data was downloaded, run once. Design: `domains/auctions/DESIGN.md`, numbers: `domains/auctions/results.json`.

| Test | Auctions | Result (bp) | t | p | Verdict |
|---|---|---|---|---|---|
| R1 lab check, 2-year, 1980-2008 | 335 | +3.79 (published 4.85) | 2.2 | 0.022 | passes: known effect reproduced |
| R2 lab check, 10-year, 1980-2008 | 135 | +2.42 (published 3.57) | 1.3 | 0.11 | not shown, too few auctions |
| H1 10-year, 5 days before, 2008-2021 | 162 | +1.75 | 3.1 | 0.0050 | **not passed** (limit 0.0025) |
| H2 10-year, 5 days after | 162 | -0.59 | -0.5 | 0.32 | not passed |
| H3 30-year, 5 days before | 154 | +2.63 | 3.3 | 0.0045 | **not passed** (limit 0.0025) |
| H4 30-year, 5 days after | 154 | -1.34 | -1.8 | 0.049 | not passed |

- Shuffled dates: 2-5% false alarms at a nominal 5%, so the lab does not invent effects.
- H1 and H3 point the published way and are larger than the assumed cost, but miss the limit set beforehand. The limit stays.
  They are not independent: both are the same weeks and the same rate moves.
- Strict result (all ~800,000 tests ever run): nothing passes.
- 2022 on stays closed, as the design says.
- Limits: smoothed yields, not tradable prices; costs are assumed; holding for days does not fit flat-by-close accounts.

## Round 3, 2026-12-25 (v4.2): news days
Five tests registered before the return data was downloaded, run once. Design: `domains/news_days/DESIGN.md`.

| Test | News days | News days earn more by (bp) | t | p | Smallest detectable | Verdict |
|---|---|---|---|---|---|---|
| L1 lab check, Fed days 1994-2011 | 133 | +34.2 (published 33) | 3.2 | 0.001 | 27 | passes: known effect reproduced |
| L2 lab check, Fed and jobs days 1994-2009 | 312 | +25.2 (published 10.3, other years) | 3.2 | 0.0009 | 20 | passes |
| N1 Fed days 2011-2021 | 85 | +12.6 | 1.1 | 0.14 | 42 | not passed (limit 0.0033) |
| N2 jobs days 2010-2021 | 140 | +7.2 | 0.8 | 0.24 | 34 | not passed |
| N3 10-year yield, Fed and jobs days 2011-2021 | 214 | +0.02 | 0.0 | 0.52 | 1.5 | not passed |

- Random days: 5-6% false alarms at a nominal 5%.
- After publication the stock effect is about a third of its old size and cannot be told apart from zero. N1 and N2 could only
  have confirmed a large effect, so this is "not shown", not "gone".
- CPI days are missing: the calendar's dates before 2012 are estimates.
- Both domains so far have the same limit: a few hundred events are too few for effects this small. The next domain should be
  chosen for the number of independent observations.
- Error budget spent: 2% of 5%. 2022 on stays closed.

## Round 4, 2026-12-25 (v4.3): industries
Four tests registered before the data was downloaded, run once. Design: `domains/industries/DESIGN.md`.

| Test | Periods | A year, before costs | After costs | t | p | Verdict |
|---|---|---|---|---|---|---|
| L1 lab check, momentum 1963-1995 | 385 months | +13.2% | - | 7.0 | 0.0005 | passes: known effect reproduced |
| I1 momentum 1999-2021 | 268 months | +3.5% | +1.6% | 0.7 | 0.26 | not passed (limit 0.0033) |
| I2 neighbours 1999-2021 | 268 months | +3.4% | +1.6% | 0.6 | 0.29 | not passed |
| I3 laggards 1999-2021 | 1166 weeks | +3.0% | -5.1% | -1.8 | 0.96 | not passed: costs eat more than it earns |

- Random picks: 4-5% false alarms at a nominal 5%. Smallest detectable effect in step 2: 9-10% a year.
- Momentum earned about a quarter of its old size after publication, before costs.
- Error budget spent: 3% of 5%. 2022 on stays closed.
- Across three domains: 4 of 5 lab checks reproduced the published effect, 0 of 10 tests after publication passed.

**Data mistake, corrected:** in v4.2 a file with daily returns from the Kenneth French library was committed, although its terms forbid
passing the data on. Removed in v4.3; a test now blocks it. The same evening it was also removed from the git history (only the last 17 commits got new ids; no content changed).

## Check, 2026-12-25: prices for insider purchases (no version, no test registered)
One promising free source found (SEC fails-to-deliver files), but its coverage could not be measured: the SEC blocks GitHub's shared
servers. Details and paid options: `domains/insiders/PRICES.md`. Domain stays on hold.

## Round 5, 2026-12-25 (v4.4): making the parts that work usable
No new hypothesis tested, no error budget spent.
- RV1 range forecast (passed its frozen test on 14 Dec) is live as `range2.py`. First comparison with the live brain on 23 past days: closer on 11,
  so nothing to conclude yet. Only forecasts written before the open count from now on.
- SIM script rebuilt and compared trade by trade with `simulate_day` on 5 Nov - 23 Dec: `bash ninjatrader/test/run.sh`.
- Short-vol re-check: `domains/short_vol/NOTE.md`.
- Open: the frozen eval rule wants every SIM trade within 0.05R. Volta charges stops 1-8 ticks of slippage, so on quiet days a correct
  script can miss that without any fault. Compare on NinjaTrader's own bars before judging. The rule itself is not changed.
- Open: Cboe refuses GitHub's servers; the evening download works only through Volta's relay. A licensed source or Cboe's consent is needed.
- 2026-12-25: **Pentagon contracts, feasibility only.** Announcements (free, CC0) and prices of companies that disappeared (free key needed) are both available. About 1,455 events of 1% of yearly sales or more, 2014-2021, on a rough count. Not registered, no returns seen, nothing spent. See `domains/contracts/NOTE.md`.
- 2026-12-25: **Pentagon contracts, study written and locked** (`domains/contracts/DESIGN.md`, 7,018 events, 58 companies) and tried on made-up prices only. Waits for a free price key; TradingView does not carry the companies that disappeared (Raytheon and L3 checked). Not registered, nothing spent.

## Round 6, 2026-12-26 (v4.7): Pentagon contracts
Four tests registered before the first price was downloaded, run once. 1,496 big awards, 54 companies, Jul 2014 - Dec 2021.

| Test | Before costs, a day | After costs, a day | t | p | Verdict |
|---|---|---|---|---|---|
| L1 lab check: close to close over the news | +0.035% | - | 0.56 | 0.29 | Not reproduced |
| K1 first day, open to close | -0.021% | -0.302% | -4.7 | 1.00 | Not passed |
| K2 5 days | +0.025% | -0.026% | -0.7 | 0.75 | Not passed |
| K3 20 days | +0.012% | +0.001% | 0.0 | 0.48 | Not passed |

- C1: false alarms 2.8%, just under the 3-8% band (slightly too strict, not too lenient). C2: a planted 0.3% was found in 99% of cases even at our limit.
- By the rules, step 2 is not evidence, because L1 and C1 missed. A reaction of 0.3% or more on average would very probably have shown.
- Possible reasons, not tested: extensions of known contracts, news known before 5 p.m., the first dollar figure is often a maximum value.
- Error budget spent: 4% of 5%. 2022 on stays closed. No trade.
- Across four domains: 4 of 6 lab checks reproduced the published effect, 0 of 13 tests for something tradeable passed.
