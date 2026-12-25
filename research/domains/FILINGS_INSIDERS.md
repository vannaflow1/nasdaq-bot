# Company filings: insider purchase clusters in small caps

**Tag:** B. Minimum capital roughly EUR 3,000-5,000 for 10-20 positions (own estimate, unverified; depends on broker fees). Not possible in a futures prop account.

## Mechanism
Officers and directors buying with their own money know the business better than the sellers, who are often leaving for liquidity or after bad news. The gap can last because these shares are too small for large funds and filings are tedious to clean.

## Lab check (published effect)
arXiv 2602.06198: purchases at $30M-$500M companies, 2018-2024, 17,237 transactions, 1,343 issuers. The top momentum bucket had a 6.3% mean abnormal return over days 1-30, about 3.3% after an assumed 2% spread and 1% impact.
Replicate that bucket's sign and rough size. It is a preprint, the bucket was picked after the fact, and survivorship bias is not discussed: treat 6.3% as an upper bound.

## Hypotheses
**H1, clusters.** When 3 or more different insiders report open-market purchases (code P) within 30 days, the 30-day return after the last filing beats that of matched single-insider purchases.
- Expected size: +1 to +3% gross over the single-buyer group (assumption).

**H2, buying into strength.** Purchases filed when the price is already above the insider's own price earn more than those filed below it. The preprint suggests this sign, so its years are not a clean test; 2006-2017 is.
- Expected size: +1 to +3% (assumption).

**Costs:** assume 3% per round trip as in the preprint; report 1.5% and 5% as well. A long-only trade must beat a small-cap index after costs, not just the comparison group.
**Test:** calendar-time portfolios, errors clustered by month and issuer; match on size, past return and sector.
**Holdout:** H1: develop 2006-2014, validate 2015-2019, open 2020 onward once. H2: develop 2006-2012, confirm 2013-2017.
**Kill:** return over the index net of 3% costs zero or less in validation; or the result vanishes without the best 1% of trades; or it exists only below $200,000 daily volume.

## Power (one-sided 5%, 80%, 30-day return sd 20%)
| Events | Overlap factor | Effective n | Detectable mean |
|---|---|---|---|
| 1,000 | 3 | 333 | 2.7% |
| 3,000 | 3 | 1,000 | 1.6% |
| 3,000 | 8 | 375 | 2.6% |

The sd, overlap factors and event counts are assumptions. The table is for one mean against a benchmark; comparing two groups needs a larger effect. Count clusters first, before looking at returns.

## Data
- https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets (verified: Forms 3, 4 and 5, 2006 to September 2026, quarterly zips of about 7-16 MB, as filed, accuracy not guaranteed).
- Exact filing times: EDGAR filing index (unverified).
- **Open problem:** daily prices including delisted shares, plus historical share counts. Free sources usually drop dead companies; delisting-safe data is usually paid (both unverified). Without it, do not run this test.

## Look-ahead traps
- Enter after the filing's acceptance time, not the transaction date. Filings after the close count for the next day.
- The third insider's filing creates the cluster; do not start at the first.
- Amended filings (4/A) appear later than the original.
- Use market cap and share count as known then, not today's.
- The 10b5-1 flag is in the data only for 2023 onward; do not treat blanks before that as "no".
- Exclude grants, option exercises, private placements and offerings coded as purchases.

## Red-team correction (2026-12-25)
The H1 holdout (2020 on) overlaps the preprint's own 2018-24 sample, so it is not clean. Choose a holdout after the preprint's sample before registering.
