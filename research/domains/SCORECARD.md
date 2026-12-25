# Domain scorecard, 2026-12-25

Nothing here was tested on market data. Scores (1 poor, 5 good) are judgment, not measurement; the top three tie, and gaps of 1-2 points mean little.
Tags: A = futures on a prop account, B = small personal account, C = real but not for him.
Statements marked unverified come from background knowledge.

| Domain | Mechanism | Data | Independent obs. | Small-player edge | Tradability | Cost | Sum | Tag | Reason |
|---|---|---|---|---|---|---|---|---|---|
| 1 Company filings (insider clusters, text) | 4 | 4 | 4 | 4 | 3 | 3 | **22** | B | Insiders know more; small caps too small for funds. Free SEC data from 2006. |
| 4 Futures positioning (COT) | 4 | 5 | 3 | 3 | 3 | 4 | **22** | B | Hedgers pay for immediacy and insurance. Free official data; weekly holds. |
| 7 Rates and macro (auctions) | 5 | 4 | 3 | 2 | 4 | 4 | **22** | A | Dealers must absorb a known supply. Intraday window fits a prop account; effect has shrunk. |
| 3 Forced equity flows | 3 | 3 | 3 | 4 | 3 | 3 | **19** | B | Real forced buyers, but the S&P 500 effect was about zero in the 2010s. Spin-offs, lock-ups unverified. |
| 10 Prediction-market bias | 4 | 4 | 4 | 4 | 1 | 2 | **19** | C | Verified longshot bias, but the average maker lost too; legal access from Luxembourg unverified. |
| 2 Earnings / small-cap fundamentals | 3 | 3 | 4 | 3 | 3 | 2 | **18** | B | Slow reaction is plausible; point-in-time estimates usually cost money. Unverified. |
| 5 Commodity supply/demand | 3 | 4 | 3 | 2 | 3 | 3 | **18** | A/B | Releases are a speed game; slower inventory effects overlap with 4 and 6. Unverified. |
| 6 Carry and curve | 4 | 4 | 2 | 2 | 3 | 3 | **18** | B/C | Paid risk premium, but needs many markets and capital. Recent performance unverified. |
| 9 Crypto funding/basis | 4 | 4 | 3 | 2 | 2 | 3 | **18** | C | Leverage demand pays funding; crowded, venue risk, EU access. All unverified. |
| 8 Volatility and options | 5 | 3 | 3 | 2 | 2 | 2 | **17** | C | Real premium, tail risk, and already covered by Volta's options work. |
| 11 Cross-asset lead-lag | 3 | 2 | 3 | 3 | 2 | 3 | **16** | B | Point-in-time supplier/customer links are hard to get free. Unverified. |
| 12 Text and attention | 2 | 3 | 3 | 2 | 2 | 2 | **14** | C | Weak mechanism, crowded, changing data definitions. Unverified. |

## Verified findings that drove the ranking
- **Auctions:** average intraday yield pressure fell to 0.56 bp from 1.32 bp; 0.3-0.9 bp by maturity in 2015-2024. Control days show none.
- **COT:** publication went twice weekly on 2026-12-16 (Monday data on Wednesday, Wednesday data on Friday, 15:30 ET). The old "Tuesday data, Friday release" rule applies only to earlier history.
- **COT:** about half of the 20-day return spread on hedger trades came in days 1-4, before publication.
- **Insiders:** a preprint on $30M-$500M companies reports a 6.3% mean 30-day abnormal return in its best momentum bucket, about 3.3% after its assumed costs. That is one selected bucket, 2018-2024.
- **Index changes:** S&P 500 additions earned under 1% and deletions -0.6% in the 2010s, neither significant.
- **Kalshi, 2021 to April 2025:** post-fee averages were about -12% for makers and -31% for takers. Makers at 50c and above earned 1.9%.

## Constraints
- The repo records "flat by 16:45 ET" for Tradeify Select; overnight rules at his Lucid account were not checked. Multi-day ideas are therefore tagged B.
- Local bars cover NQ, ES, YM, RTY, GC and CL. There are none for Treasury futures.

## Top three and order
1. RATES_AUCTIONS.md: cheapest decisive check, and the only tag A idea. Likely outcome: real, but eaten by costs.
2. FILINGS_INSIDERS.md: best chance of clearing costs, if delisting-safe price data can be found.
3. POSITIONING_COT.md: strong mechanism and free data, but low power and capital-hungry.

## Not reached
- The CEPR column on Kalshi refused automated access. It was not retried; the authors' working paper, a separate search result, was used.
- For carry, only search results were seen, so no figures are given.

## Sources (read 2026-12-25)
Read through an extraction tool, not always in full; re-check a figure at the source before relying on it.
- Fleming, Liu, Nguyen, NY Fed Staff Report 1188 (first 100,000 of 172,083 characters read): https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1188.pdf
- Lou, Yan, Zhang, discussion paper 684: https://www.fmg.ac.uk/sites/default/files/publications/DP684.pdf
- Kang, Rouwenhorst, Tang, earlier conference version, not the 2020 journal version: https://conference.nber.org/conf_papers/f69870/f69870.pdf
- CFTC history files: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm
- CFTC release schedule: https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm
- CFTC release 9336-26: https://www.cftc.gov/PressRoom/PressReleases/9336-26
- SEC insider data sets: https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets
- Insider purchases in microcaps (arXiv preprint): https://arxiv.org/html/2602.06198v1
- Treasury auction data: https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/treasury-securities-auctions-data
- Kalshi, CESifo WP 12122: https://www.ifo.de/DocDL/cesifo1_wp12122.pdf
- Index effect (secondary summary of Greenwood and Sammon): https://alphaarchitect.com/2024/11/disappearing-index-effect/

## Owner decision (2026-12-25)
Treasury auctions only for now. Insider filings and COT are on hold. All data from 2022 on is reserved.

## Red-team correction (2026-12-25)
The 22/30 tie means little: with random weights and +/-1 noise on the scores, the same top three appears in only about 20% of draws. Treat the ranking as a starting order, not a result.
