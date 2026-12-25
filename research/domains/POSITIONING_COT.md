# Futures positioning: CFTC Commitments of Traders

**Tag:** B. Minimum capital roughly $10,000-25,000 for 6-10 micro or small contracts (own estimate, unverified). Holds of days to weeks do not fit a flat-by-close account.

## Mechanism
Speculators often trade for short-term reasons, such as following trends, and hedgers take the other side. The impatient side pays for immediacy, so markets hedgers just bought tend to rise next. Separately, producers pay a lasting insurance premium.

## Lab check (published effect)
Kang, Rouwenhorst and Tang (conference version), 26 commodities, 1994 to June 2012: over 20 business days, markets hedgers bought most beat those they sold most by 0.667% (quintile sort, t = 4.02), or 0.431% in the two-portfolio sort (t = 4.16). About half came in days 1-4, before publication.
Replicate the 20-day sort, then the same sort entered only after publication. With fewer markets, expect a noisier result.

## Hypotheses
**H1, liquidity.** After release, long markets with the largest hedger net buying and short those with the largest net selling (scaled by open interest) earns a positive return over about 4 weeks.
- Expected size: 0.17-0.33% gross per 4 weeks (up to half the published spread, cut again for decay; assumption).
- Cost: 0.05-0.15% per round trip across both sides (unverified).

**H2, forced exit.** The effect is larger when speculator selling is extreme (bottom decile of its own past 3 years) and follows a loss-making move, because those sales look like forced exits.
- Expected size: about twice H1 (assumption), on far fewer events.

**Test:** weekly signal, non-overlapping or Newey-West errors, block bootstrap by week, placebo with signals shifted by a year.
**Holdout:** develop 2006-2014, validate 2015-2019, open 2020 to 2026-12-11 once. Semiweekly data is a separate forward test.
**Kill:** post-publication return net of costs zero or less in validation; or profit from one market only; or the placebo does as well.

## Power (one-sided 5%, 80%, 4-week portfolio returns)
| Years | Observations | Assumed sd | Detectable | Power at 0.33% |
|---|---|---|---|---|
| 8 | 104 | 3% | 0.73% | 0.30 |
| 14 | 182 | 3% | 0.55% | 0.44 |
| 20 | 260 | 3% | 0.46% | 0.55 |
| 20 | 260 | 4% | 0.62% | 0.38 |

Underpowered even with 20 years. A null result would not prove absence, and a lucky pass is a real risk.

## Data
- https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm (verified: legacy from 1986, disaggregated and financial from 2006, text and Excel zips).
- API at publicreporting.cftc.gov (unverified).
- Daily prices by contract for 15 or more commodities: not in the repo; free sources have roll problems (unverified).

## Look-ahead traps
- Older history: Tuesday positions, published Friday 15:30 ET. Enter no earlier than the next session's open.
- From 2026-12-16: Monday data on Wednesday, Wednesday data on Friday. A "one-report change" now covers a different span; do not splice the series.
- Holidays delay releases, and shutdowns can too (unverified): use actual release dates.
- Before 1992-09-30, only mid-month and month-end data exist.
- Trader categories can be revised, and history files may differ from what was first published (unverified).
- Continuous contracts must be rolled without using future volume.

## Red-team correction (2026-12-25)
The power figure used gross returns. Net of 0.10% costs, power is about 34%, not 55%.
