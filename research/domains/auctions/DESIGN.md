# Treasury auctions: design, written before any data was downloaded (25 Dec 2026)

Question: do Treasury yields rise into an auction and fall after it, and is that still true after the effect was published?
Why it could exist: dealers must take known supply with limited risk capacity, so they want a discount.

## Data
- Auction dates: US Treasury Fiscal Data, `auctions_query`. Nominal notes and bonds only (no TIPS, no floating rate).
- Yields: Federal Reserve smoothed daily curve (Gurkaynak-Sack-Wright), par yields 2, 10 and 30 years, closing values.
- **Nothing from 2022 on is stored or used.** The download script cuts it off. 2022 on stays reserved for one later test.
- Weak point: a smoothed curve of older bonds is not a tradable price and can hide small moves.

## Measures (basis points, trading days, auction day = 0, all at the close)
- before = y(0) - y(-5);  after = y(+5) - y(0);  V = before - after
- Each leg is corrected by the average 5-day change of the same maturity in the same calendar year, so that a falling-rate
  year does not look like an effect. V needs no correction, but gets the same treatment (it cancels).
- Same maturity twice within 5 days: the second one is dropped. Reopenings count as auctions.

## Step 1 - does the lab work? (costs no error budget)
Published (Lou, Yan, Zhang; 1980 to June 2008): 2-year +2.53 / -2.32, 10-year +1.57 / -2.00.
| Id | Test | Passes if |
|---|---|---|
| R1 | 2-year V, Jan 1980 - Jun 2008 | V > 0, p < 0.05, V at least 2.4 (half of 4.85) |
| R2 | 10-year V, same years | V > 0, p < 0.05, V at least 1.8 (half of 3.57) |
| C1 | shuffled dates (random days, same maturity and years) | false alarms between 3% and 8% at a nominal 5% |
| C2 | fake effect of half the published size planted on random dates | the share found is reported as it is |
If R1 or C1 fails, step 2 is reported as "lab not validated", not as evidence. R2 has few auctions and may fail on power.

## Step 2 - is it still there? (July 2008 - Dec 2021, after the paper's sample)
| Id | Test | Direction |
|---|---|---|
| H1 | 10-year before leg | above 0 |
| H2 | 10-year after leg | below 0 |
| H3 | 30-year before leg | above 0 |
| H4 | 30-year after leg | below 0 |
- Error budget for this domain: 1% of the lab's lifetime 5%, so p < 0.0025 per test, **and** t of at least 3.
- The strict result is always shown next to it: the HAC p-value times the number of all tests Volta ever ran (about 800,000).
- Trading cost assumed: 0.3 bp per leg (one tick plus fees, unverified). A leg smaller than that is not tradable, whatever its p.
- Multi-day holding does not fit accounts that must be flat every day.

## Rules
- p-values: the larger of the HAC and the block bootstrap result, events in time order.
- One run. No other windows, maturities or filters are tried and presented as results. Extra looks are labelled exploratory.
- If nothing passes: no trade, and 2022 on stays closed.

## Known before the run
Tried on made-up data: no effect in, none found; a planted effect was found. With half the published size, step 2 would be
found only about 2-4% of the time at this strict limit. So step 2 can confirm a LARGE effect only. A miss means "not shown",
not "gone".
