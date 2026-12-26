# Pentagon contracts: does a big award move the stock after the news? Design, written before any price was downloaded (25 Dec 2026)

Why it could exist: the list comes out around 5 p.m. ET as plain text, names subsidiaries and gives no context. Smaller suppliers get
little attention, so the price may need more than one night to react. Against it: the list is public, and many awards extend old contracts.

## Data
- `events.csv`: awards per listed company and release day, Jul 2014 - Dec 2021, built by `awards.py` from a CC0 list. Names are matched
  with dates of ownership (Sikorsky, Raytheon, L3, Orbital and others changed hands). Joint ventures are left out.
- Prices: Tiingo daily, adjusted for splits and dividends, with companies that disappeared. The request itself ends on 2021-12-31.
  Held in memory only, never saved, printed or uploaded (internal use only). Key only from the GitHub secret `TIINGO_KEY`.

## What counts as big
Award dollars divided by the stock's average traded dollars per day (60 days up to the release day). **Big = 1 or more.**
If that gives fewer than 300 events, the line is halved until it gives at least 300. This looks at counts only, never at returns.

## Returns
- Stock minus beta times SPY. Beta from the 250 days before, at least 120.
- Entry at the OPEN of the first trading day after the release. K1 is sold at that day's close, always. In K2 and K3 a new award while
  holding extends the position without new costs, so they also earn the reaction to that next award, as a real holder would.
- All open positions of a day count equally. The test uses the daily results of all days with a position, so events on the same day
  are one observation.
- Cost each way: 0.05% if the stock trades 100 million dollars a day or more, 0.10% from 20 million, otherwise 0.25%. Plus 0.01% for the hedge. Assumed.

## Step 1 - lab checks (no error budget)
| Id | Test | Passes if |
|---|---|---|
| L1 | big awards, close of the release day to the next close, before costs. Several papers report a positive reaction to awards | above 0, p < 0.05 |
| C1 | same test, each stock's event days moved by a random number of days | false alarms between 3% and 8% at a nominal 5% |
| C2 | the same with 0.3% added per event | the share found is reported |
If L1 or C1 fails, step 2 is not evidence. L1 cannot be traded: the price before the news is gone.

## Step 2 - after costs, all "above 0"
| Id | Hold |
|---|---|
| K1 | open to close of the first day |
| K2 | 5 trading days |
| K3 | 20 trading days |
Error budget: 1% of the lab's lifetime 5%, so p < 0.0033 per test **and** t of at least 3. After this, 4% is spent.
Strict result: HAC p times the number of all tests ever run.

## Limits known now
- The amount is the first dollar figure of the paragraph. It can be a maximum value, a yearly share or a shared contract, and only the
  first company named is counted.
- Extensions of old contracts are not separated from new ones. That weakens a real effect, it cannot create one.
- Big compared with traded dollars is not the same as big compared with sales.
- The company map was written from general knowledge. Tickers without prices are listed in the check, not replaced.

## Tried on made-up prices before the lock
No effect in the data: nothing passes, false alarms 5%. Planted jump overnight only: K1 stays at zero. Planted rise on day 1: found.
This found one mistake: with awards on two days in a row, K1 also earned the night in between. Fixed (`tests/test_contracts.py`).

## Rules
Larger p of HAC and block bootstrap. Order: register, check the data (no returns shown), run once. If more than 5% of all events have
no usable price, stop and fix the data first. Extra looks are labelled exploratory. If nothing passes: no trade, 2022 on stays closed.

## Added after the data check, before the run (26 Dec 2026, no returns seen)
Check: 0.8% of the events have no price (CUB and CSRA are missing in the source), 1,496 big events, line stays at 1. 11 days move more than
40%. The run stops before any result if one of them is mostly undone the next day or looks like a split that was not adjusted.
