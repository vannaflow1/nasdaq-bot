# Industries: do some react later than others? Design, written before any data was downloaded (25 Dec 2026)

Why it could exist: news reaches linked industries slowly, because most investors follow only a few of them. Whoever trades late
pays. This is one of the best documented effects in stocks, so much of it may already be gone.

## Data
Kenneth French library, 30 US industries, value weighted, monthly and daily. **Raw data is never saved in the repo** (terms: results
may be shared, data not). It is downloaded, used and deleted inside one job. Everything from 2022 on is cut off before use.

## Three signals, each long the 6 strongest and short the 6 weakest of 30 industries, equal weights
- **Momentum (monthly):** last month's return.
- **Neighbours (monthly):** forecast from last month's returns of the OTHER 29 industries. Ridge regression on all data since 1960 up to
  that month, predictors standardized, penalty fixed at the number of months. No tuning.
- **Laggards (weekly):** each industry's return last week minus its beta times the average industry. Long those that lagged
  behind, short those that ran ahead: they should catch up. Beta from the 52 weeks before.

## Step 1 - lab checks (no error budget)
| Id | Test | Published | Passes if |
|---|---|---|---|
| L1 | momentum before costs, Jul 1963 - Jul 1995 | about 0.72% a month (8.6% a year, t 4.1; Ehsani and Linnainmaa, longer sample); first shown by Moskowitz and Grinblatt for these years | above 0, p < 0.05, at least 0.36% a month |
| C1 | random industries instead of the signal | - | false alarms between 3% and 8% at a nominal 5% |
| C2 | half the published size planted on random picks | - | the share found is reported |
If L1 or C1 fails, step 2 is not evidence.

## Step 2 - after publication: Sep 1999 - Dec 2021, AFTER costs
| Id | Test | Direction |
|---|---|---|
| I1 | momentum, net | above 0 |
| I2 | neighbours, net | above 0 |
| I3 | laggards, net | above 0 |
- Cost: 0.05% of every dollar traded (assumed for liquid sector ETFs). Interest and fees for selling short are NOT included.
- Error budget: 1% of the lab's lifetime 5%, so p < 0.0033 per test **and** t of at least 3. After this, 3% is spent.
- Strict result: HAC p times the number of all tests ever run.

## Known before the run
- More industries make the averages steadier, but the proof still depends on the number of YEARS. With 22 years a strategy needs a
  Sharpe ratio of about 0.75 to pass. Weekly trading does not change that.
- The industries are not ETFs. A pass here would still need a test with real ETF prices.
- A paper with a similar forecast (Rapach, Strauss, Tu, Zhou) reports about 7% a year for 1970-2016, so part of I2's window was
  already looked at by others.
- Positions are held for a week or a month: not for accounts that must be flat every day.

## Rules
Larger p of HAC and block bootstrap. One run. Extra looks are labelled exploratory. If nothing passes: no trade, 2022 on stays closed.
