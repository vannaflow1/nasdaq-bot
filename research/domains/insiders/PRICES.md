# Insider purchases: can the prices be had for free? (check of 25 Dec 2026, no returns looked at)

Needed: daily prices of small US companies, including those that later disappeared.

| Source | Cost | Dead companies | Verdict |
|---|---|---|---|
| SEC fails-to-deliver files (previous day's close, since 2004; all securities with open fails since 16 Sep 2008) | free, official | yes, while fails were reported | **best free candidate, coverage unknown**: a price exists only on days with an open fail; no split adjustment |
| Tiingo free plan | free | not confirmed for the free plan | 500 different symbols a month: too slow for thousands of companies |
| Massive, FinzData, MarketParquet free tiers | free | partly | only the last 1-2 years |
| MarketParquet archive | $79 once | yes, 8,500 | cheap, but seller and original vendor are not named, no refund, no delisting reason |
| Sharadar | $499 a year | yes | known product, too expensive before the lab has found anything |

**Not finished:** `coverage.py` would count how many purchases the SEC files can price. It has never run on real data: sec.gov answered
403 "Request Rate Threshold Exceeded" to GitHub's shared servers on the very first request. This block is not worked around.
A small test would need 9 files downloaded by hand from sec.gov: one quarter of insider data and the 8 half-month fails files from
that quarter's first month to one month after it.
