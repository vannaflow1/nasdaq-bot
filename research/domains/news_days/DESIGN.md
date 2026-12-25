# News days: design, written before any return data was downloaded (25 Dec 2026)

Question: do US stocks earn more on days with a scheduled Fed decision or jobs report, and did that last after publication?
Why it could exist: holding stocks through scheduled news is a risk, and investors want to be paid for it. If true, this is
a **risk premium** (pay for risk), not a hidden edge.

## Data
- Stocks: daily US market return minus the risk-free rate, Kenneth French data library, close to close.
- 10-year yield: Federal Reserve smoothed curve, already stored for the auction study.
- Fed days: last day of every scheduled meeting, from the Fed's own yearly pages (2021: the repo calendar, 8 meetings).
  Conference calls and unscheduled meetings are left out of both groups.
- Jobs reports: repo calendar, only dates not marked as estimated.
- **CPI is left out:** the repo's dates before 2012 are estimates, not real release dates. Guessed dates are not used.
- **Nothing from 2022 on is stored or used.**

## Measure
Average on news days minus average on all other days of the same window (regression on a news-day flag).

## Step 1 - lab checks (no error budget)
| Id | Test | Published | Passes if |
|---|---|---|---|
| L1 | Fed days, Sep 1994 - Mar 2011 | +33 bp close to close, 132 days (Lucca, Moench) | above 0, p < 0.05, at least 16.5 bp |
| L2 | Fed and jobs days, 1994 - 2009 | +10.3 bp incl. inflation days, 1958-2009 (Savor, Wilson) | above 0, p < 0.05, at least 5.2 bp |
| C1 | random days instead of news days | - | false alarms between 3% and 8% at a nominal 5% |
| C2 | half the published effect planted on random days | - | the share found is reported |
If L1 or C1 fails, step 2 is not evidence. L2 differs from the paper (no inflation days, shorter), so it may miss.

## Step 2 - after publication
| Id | Test | Direction |
|---|---|---|
| N1 | Fed days, Apr 2011 - Dec 2021, stocks | above 0 |
| N2 | jobs days, Jan 2010 - Dec 2021, stocks | above 0 |
| N3 | Fed and jobs days, Apr 2011 - Dec 2021, change of the 10-year yield | below 0 |
- Error budget: 1% of the lab's lifetime 5%, so p < 0.0033 per test **and** t of at least 3. With the auctions, 2% is spent.
- Strict result: HAC p times the number of all tests ever run.
- Minimum size: 2 bp for stocks, 0.3 bp for the yield (assumed cost).

## Known before the run
- A paper reports that the pre-Fed rise largely disappeared after 2015 (Kurov, Wolfe, Gilbert), so N1 is expected to be weak.
- Volta already tried Fed and news days on NQ intraday (family F6 failed). This is a different, daily question.
- Step 2 can only confirm large effects; the smallest detectable size is reported. A miss means "not shown", not "gone".
- Holding from close to close does not fit accounts that must be flat every day.

## Rules
Larger p of HAC and block bootstrap. One run. Extra looks are labelled exploratory. If nothing passes: no trade, 2022 on stays closed.

## Disclosure before registering
In the dry run with made-up stock returns and made-up Fed days, N3 ran on the real yields and real jobs dates (result: +0.07 bp,
p 0.58). So N3 is partly seen. Nothing in the design was changed after that. N1, N2, L1 and L2 were not seen.

## Correction to the calendar, before any return was looked at
The first download missed three meetings with short headings ("Jan/Feb 31-1") and counted 15 Sep 2003, a separate meeting without a
statement on the day before the decision. Both fixed: every year now has 8 scheduled meetings (2020: 7, one was cancelled).

## Data terms (added after the run)
The Kenneth French library forbids redistribution of its data. The daily returns were stored in this repo for about 40 minutes by
mistake and were then removed. To rerun: `fetch.py` creates the file locally, it is ignored by git.
