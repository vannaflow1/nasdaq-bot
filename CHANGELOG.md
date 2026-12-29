# Volta versions

How the numbers work: the first number changes when Volta's purpose changes (3 -> 4), the second when something useful is
added or repaired (4.0 -> 4.1). Daily data updates get no version. Versions before 4.0 were numbered afterwards, on
25 Dec 2026, from the project notes.

## 6.0 - Research operation with several agents (29 Dec 2026) - current
- **New: `volta6/`.** Locked price door (2017-2019), one common test, a book per agent, a searchable registry of all earlier research, a leaderboard built from the books.
- **First campaign: 29 hypotheses, 213 variants, no strategy found.** 19 failed, 10 inconclusive. Best open lead: the published noise band on ES, Dow and Russell, unchanged.
- **Main finding:** with 2017-2019 alone our gate finds a true edge of +0.08R in only 4 to 22% of cases. More days are needed, not more ideas.
- An independent reviewer rebuilt the key numbers and found five faults, all repaired or written down in `knowledge/volta6/REPORT.md`.
- Nothing was switched off or on. Frozen strategies, paper tests and the payout engine are unchanged. No proven edge.

## 5.1 - The engine is checked, the simulation is built (29 Dec 2026)
- **The no-edge profit is explained.** Every dollar is now booked. Without an edge trading makes about $0; the payouts are paid by losses the firm absorbs, because a lost account only costs its fee. No fee was missing and no loss was hidden.
- **The numbers were too high and are corrected.** The Builder evaluation costs $107 (the $92 coupon works twice), and funded accounts close after 7 days without a trade. Best policy: +$1,369 instead of +$1,862 a year in the planning case,
  $502 instead of $1,029 without an edge. At the list price of $153: +$240 and -$760.
- A second, separately written set of account rules agrees with the engine on every event. New: refused payouts, inactivity, budgets, limits on evaluations, many more numbers per policy.
- The frozen paper test keeps its rules and start (30 Dec); only the account facts (fee, inactivity) were corrected, before its first day.
- **New: NinjaTrader simulation of the opening candle**, four settings on four own simulation accounts, 1 MNQ, with a ledger and a cost grader. Not yet run inside NinjaTrader. Instructions: ninjatrader/OPENING_CANDLE.md.
- Opening candle in gold and oil: tested on 2017-2019, all eight versions lose after costs. Rejected.
- The sealed years are now locked in the code, not only in the instructions of the hourly research run.
- Nothing was switched off or on. No proven edge.

## 5.0 - Payout engine (29 Dec 2026)
- New purpose: Volta judges everything by the cash prop firms pay out per year, after all fees. Not by Sharpe, not by how often an
  evaluation is passed.
- New: the `payout/` engine. It lives whole accounts one after the other, for seven Lucid and MyFundedFutures plans, with rules read on the
  firms' own help pages where possible. It chose among 17,010 policies on 2017-21 and checked the winners on 2022 - Jan 2026.
- Best so far: MyFundedFutures Builder 50K with the opening-candle strategy, about +$1,862 a year in the planning case (half of the measured
  edge). About $1,029 of it would also be there with no edge at all, and in one year of ten it needs a cushion of about $2,754.
- New: one command judges a new idea next to the best policy, on its own days only.
- New: nightly paper test of three frozen policies from 30 Dec 2026. No orders.
- The weekly rule check now also reads six official Lucid and MyFundedFutures pages.
- Nothing was switched off. F10, F12, F13 and the older payout paper test run on unchanged.
- No proven edge: all days up to Jan 2026 have been seen before, and no real fill has been measured.

## 4.7 - Pentagon contracts (26 Dec 2026)
- New study: do suppliers' stocks keep rising after a contract that is big for them? 1,496 big awards, 54 companies, 2014-2021, with
  companies that were bought later. Result: no. Nothing is left after costs, and even the immediate reaction did not show.
- Both lab checks missed their mark, so the study is no proof of the opposite either.
- No proven edge.

## 4.6 - SIM script on the PC (25 Dec 2026)
- The NinjaTrader script compiles against the real NinjaTrader 8.1.9 files and now writes a log, so days without a trade can be
  counted by the grader as well. Still to do inside NinjaTrader: compile with F5 and add it to a chart.
- No proven edge.

## 4.5 - Grader (25 Dec 2026)
- New: `tools/sim_check.py` grades the NinjaTrader simulation trades against Volta and counts the 20 sessions the frozen rule asks for.
- Fixed: no second evening recap on US holidays; crashes in four evening steps are reported instead of hidden; one failed macro
  download no longer deletes that column's history.
- No proven edge.

## 4.4 - Ready to be checked (25 Dec 2026)
- New: second opinion on the size of the next day (`range2.py`). On 2022-25, years it had not seen, it missed by 4.5% less than the same
  model without its new block. Size only, not direction. It is graded next to the brain; the forward tests keep the old input.
- New: the NinjaTrader script for the simulation account was rebuilt. In a test outside NinjaTrader it makes the same trades as Volta
  (F10 29 of 29, F13 62 of 62). It refuses every account that is not a simulation account. Not yet run inside NinjaTrader.
- New: a second try for a missing evening forecast. It asks Cboe directly only, and Cboe currently refuses GitHub's servers, so it will
  rarely help for now.
- Fixed: jobs the forward tests need can no longer be cancelled by other waiting jobs (the cause of the missed 12 Nov). A failed macro
  download is now reported. Six frequent jobs load 52 MB instead of 723 MB.
- Checked: selling options on calm days looks good on old data, but there is no clean data left to confirm it. Paper only.
- No proven edge.

## 4.3 - Industries (25 Dec 2026)
- New: study of industries that react late. Industry momentum earned 13% a year in 1963-1995 (known effect, reproduced) and 1.6% after
  costs in 1999-2021, too little to tell from luck. Two related ideas failed as well. No trade.
- Fixed: raw data that its source does not allow to be shared was removed from the repo; a test now prevents it.
- No proven edge.

## 4.2 - News days (25 Dec 2026)
- New: study of Fed days and jobs reports. It reproduced the published Fed-day effect (+34 bp, published +33). After
  publication (2011-2021) only about a third is left, too little to tell from luck. No trade.
- New: official Fed meeting dates. Found: CPI dates before 2012 in the news calendar are estimates.
- No proven edge.

## 4.1 - First study and repairs (25 Dec 2026)
- New: Treasury auction lab. It reproduced the published 2-year effect. For 2008-2021 yields still tended to rise before
  auctions, but no test passed the limit set beforehand. No trade.
- New: rule for days with wrong prices in the forward tests (30 Oct and 14 Dec left out; both numbers always kept).
- Fixed: forward tests judged only at the planned looks; news slippage in forward tests; power scoreboard stuck at 0%;
  live job running outside market hours.
- Still open: a missed evening forecast is not repaired, so its next day has no forward trades.
- No proven edge.

## 4.0 - Research Lab (25 Dec 2026)
Purpose: find real, explained effects outside NQ price patterns. First area: US Treasury auctions.
- New: one record of every test, shared statistics tools and automatic data checks (`research/core`).
- New: audit of the whole system by separate agents, then checked by a red team (`research/LOG.md`).
- Off: NQ strategy search, option-chain snapshots, Gemini coding agent, automatic NQ idea tests and self-check, and all
  scheduled Claude sessions.
- Unchanged: F10, F12 and F13 forward tests, price archive, Discord briefings.
- Known faults at release: a contract roll inside the 14 Dec session, a suspect price on 30 Oct, two skipped forward
  days (12 and 23 Nov), no news slippage in forward tests, power scoreboard stuck at 0%.
- No proven edge.

## 3.2 - Reliability (15 Nov 2026)
Repaired a search that had saved nothing for three weeks. Added the watchdog, weekly scoreboard and automatic tests.
Paused the /bias direction call.

## 3.1 - Edge first (21-22 Oct 2026)
After outside reviews: ranks strategies by edge per trade, tests ideas as families, starts the first forward test (F10).
F12 and F13 followed.

## 3.0 - Prop mission (20 Oct 2026)
Purpose: find an automated strategy that passes prop-firm evaluations. Added the prop simulator, strategy search and
virtual account.

## 2.0 - Learning (19 Oct 2026)
Reads research papers and tests their ideas. Added the neural network for the day's range.

## 1.0 - Briefing bot (18 Oct 2026)
Daily Nasdaq briefing with option gamma, news and events, running in the cloud. Renamed Volta.
