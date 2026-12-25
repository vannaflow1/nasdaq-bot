# Pentagon contracts: feasibility check, 2026-12-25

Status: feasible. The design is now in `DESIGN.md`; it replaces the open points at the end of this note. Waiting for the price key.
Not registered, no returns looked at, no error budget spent.

**Idea.** The Pentagon publishes its larger contracts each business day around 5 p.m. ET, after the close.
Does the supplier's stock move from the next open on, when the contract is large for that company?

**Announcements: usable.** `pushbuild/us-defense-contract-awards` (CC0), 26,345 awards from 2014-07 to 2021-12.
Rows from 2022 on were cut off before counting. Only 4 exact duplicates.
103 of 1,959 weekdays have no release, holidays included. The release date is the news date.

**Enough events, on a rough count.** 38% of the awards match one of 68 listed groups by name.
Awards on the same day are added up per company. Yearly sales are rough figures from memory, one per company,
used for this count only.

| Award compared with yearly sales | Events | Companies |
|---|---|---|
| 1% or more | 1,455 | 65 |
| 2% or more | 796 | 63 |
| 5% or more | 333 | 55 |

About 31% of the events belong to companies that later merged or were bought, so a list of today's companies would be wrong.
Assuming a 2.2% daily move and independent events, a one-day effect of about 0.2% (1% group) would be detectable at our limit.
Awards cluster by day and company, so the true figure is higher.

**Prices: available, needs a free key.** Tiingo's public ticker list holds the companies that disappeared, with end dates
(RTN, LLL, COL, OA, CUB, AJRD, FLIR, MANT, EGL, KEYW, PAE, NAV and others). The free plan allows 500 symbols a month.
Its data is for internal use only: never commit prices, never upload them as an artifact, never print them in a job log.
Coverage was read from the list. No price was downloaded or checked.

**To settle in the design, before registering**
- Size measure known on the day. Real yearly sales by filing date, or average traded dollars as a stand-in.
- Dated company names and tickers. Tickers get reused (CUB, CSRA), units get sold, UTX and VEC sit under newer tickers.
- Changes to old contracts and maximum values are not fresh orders. The file keeps only the first dollar figure.
- The 7.5 million threshold was lower earlier: smallest awards are near 6.5 million until autumn 2015, then about 7 to 7.5. No effect on
  awards that are big for a listed company.
- Entry at the next open, never the close before the release. Costs per company. Errors grouped by day.
