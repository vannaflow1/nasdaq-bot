# Rates: Treasury auction pressure

**Tag:** A for the same-day trade (H1), B for multi-day (H2; minimum capital roughly $5,000-10,000 per micro or small contract, own estimate, unverified).

## Mechanism
Primary dealers must bid at every auction and have limited risk capacity, so they hedge by selling beforehand. Yields rise into the auction and fall afterwards. The Treasury keeps paying because predictable supply matters more to it than a small concession.

## Lab check (published effect)
Lou, Yan and Zhang, 1980 to June 2008: 2-year yields rose about 2.53 bp in the 5 days before and fell 2.32 bp in the 5 days after; 10-year +1.57 and -2.00 bp.
Replicate with auction dates and free daily yields. Constant-maturity yields are not the on-the-run notes the paper used, so ask for the same sign and roughly half the size or more. If that fails, fix the pipeline before testing anything new.

## Hypotheses
**H1, same day.** After 10- and 30-year auctions, buying ZN or ZB shortly after results and closing by 16:00 ET earns a positive return, larger when yields rose from 10:00 to 13:00 ET.
- Expected size: 0.15-0.45 bp gross (half of the 0.3-0.9 bp total for 2015-2024; own inference).
- Cost: about 0.30 bp for ZN and 0.27 bp for ZB (one tick plus $4; assumes $65 and $130 per bp, all unverified).
- Expected net: about -0.15 to +0.18 bp. **The unconditional trade probably fails.**
- Test: mean net return, clustered by auction week, against same-weekday days without an auction.

**H2, multi-day.** Buying at the auction-day close and holding 5 days is positive for 10- and 30-year futures, and stronger when dealer balance sheets are tight (one measure, fixed in advance).
- Expected size: 0.5-1.5 bp (assumption). The Fed paper says the 10-day effect weakened markedly in 2015-2024.
- Cost: about 0.3 bp plus any roll.

**Holdout:** develop to 2018, validate 2019-2022, open 2023 onward once.
**Kill:** H1 if the validation mean net of costs is zero or less, or no better than control days. H2 if the sign is wrong in validation, or one year supplies more than half the profit. Correct for two tests.

## Power (one-sided 5%, 80%, independent events)
| Case | Events | Assumed sd | Detectable |
|---|---|---|---|
| H1 | 240 | 2.5 bp | 0.40 bp |
| H1 | 240 | 3.5 bp | 0.56 bp |
| H2 | 240 | 12 bp | 1.93 bp |

240 assumes about 24 auctions a year for 10 years (unverified). A 0.15 bp net edge would need about 1,700 events. Both tests can reject a large effect; neither can confirm a small one.

## Data
- Auctions: base https://api.fiscaldata.treasury.gov/services/api/fiscal_service/ and history from 1979-11-15 verified. Table path `v1/accounting/od/auctions_query`, key-free access and licence unverified.
- Daily yields: FRED series DGS2, DGS5, DGS10, DGS30 (unverified).
- Intraday ZN/ZB: not in the repo; probably paid, price unverified. The Fed paper used GovPX and BrokerTec, not known to be free.

## Look-ahead traps
- Results (high yield, bid-to-cover) exist only after the auction closes; never use them for an earlier entry.
- Use the announcement date to know that an auction is coming, and the actual closing time, which varies.
- 10- and 30-year auctions often share a week: not independent.
- Same-day CPI or FOMC news: decide the exclusion in advance.
- Futures track the cheapest-to-deliver bond, not the new issue.

## Red-team correction (2026-12-25)
Validation 2019-22 holds only about 96 events, so the smallest detectable effect there is about 0.63 bp, not 0.40 bp. H1 expects 0.15-0.45 bp gross: it cannot be confirmed in that window.
