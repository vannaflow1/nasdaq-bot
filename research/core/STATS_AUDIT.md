# Statistical audit of Volta's validation (25 Dec 2026)

Scope: families.py, sealed.py, power.py, review_prop.py, strategy_lab.py, prop_search.py, idea_lab.py, test_engine.py.
eta.py was only skimmed. Nothing in those files was changed. Simulations used random numbers, or pre-2022 rows for the idea lab.

## Confirmed defects, most important first

1. **There is no program-wide error budget.** The family alpha counts only the 15 rows of families_ledger.csv, and the budget
   restarts per epoch (`families.py:197-203`, `sealed.py:215-233`). v1 sums to 0.130 (0.05 x (1 + 1/2 + ... + 1/7)), v2 and
   "fast" add 0.05 each: 0.23 in total. Outside any correction: 755,617 classic and 42,837 recent prop-search rows, 612
   idea rows (169 of them failed translations), 192 strategy-log rows. The README admits the 0.13, not the rest.
2. **The validation years are reused.** F10 is F2 again: same grid, and the same sleeve except its name and an explicit
   `market: NQ`, which is the default (`families.json`). F2 had already been scored on 2022-23 and examined on 2024-now;
   F10 was then scored on 2022-now with a new alpha slot. F12 (gamma filter) and F13 (other targets) are the same mechanism on
   the same years. 11,836 distinct prop-search specs were scored on 2022-23 too. So F10's p = 0.00005 is not a
   clean out-of-sample p-value. Only forward days are. (README review 3 calls the evidence "partly post-hoc".)
3. **The weekly power scoreboard is measured at alpha 0.** `power.py:30` counts all v2 rows including the fast epoch, so it asks
   for slot 9, which is 0.0 (`families._alpha_for` excludes fast rows and would give slot 6 = 0.0023). `p < 0` is
   never true. research_out/power.csv has alpha 0.0 for all nine weekly runs from 25 Oct to 20 Dec, and status.json shows
   0% power at +0.05R, +0.10R and +0.20R. At alpha 0.05 the same run shows 37%, 84% and 100%.
4. **The prop-search luck bar is far too high, so "750k tested, no edge" is weak evidence.** `prop_search.py:201-214` pools placebo
   means of candidates with 30 to 500 trades and uses the pool maximum, 1.146R, for everybody. That maximum comes from the
   group with 32-64 trades (sd 0.217R; the group with 210+ trades has sd 0.082R). At the median 132 trades the bar is 8.4
   standard errors. Edge needed for 80% power: about 1.26R at 132 trades and 1.20R at 503. A bar in standard errors
   (z 4.45, Bonferroni over 11,836) needs 0.72R and 0.37R. The conclusion does not change: the best stored validation t is
   4.28, so nothing passes the fairer bar either. But edges of 0.05-0.10R could not have been seen by either.
5. **The forward test looks more often than its boundary allows.** `sealed.py:205-209` and `:272-276` compute z on ALL trades
   but use the boundary of the last completed look, and families.yml runs it daily. Simulated (40,000 worlds, 600 trades,
   one per day, normal): false confirmation 6.2% instead of 5.1% at the ten planned looks. Fix: compute z on exactly the
   first L trades, as the futility rule already does. Also, F10, F12 and F13 each have their own 0.05 with no joint budget.
6. **A void result is still marked as passed.** null_v3_rescore.json voids F11 (p 0.213), but families_ledger.csv still says
   passed = True, p = 0.00017. Any reader of the ledger gets the wrong answer.
7. **The ledger is not append-only.** `families.py:338` and `:359` overwrite verdicts in place, and `tools/ledger_check.py:28` hashes only
   frozen commit, p and alpha. A changed `verdict` or `passed` is not noticed.
8. **Mixed null (small).** For families whose side is known before the session, `families.py:125-136` puts direction draws and timing draws
   in one pool. The result is the average of two p-values, not an "exact" one. If timing is real and direction is
   not, a nominal 5% is 10% (simulated). F10, F12 and F13 decide intraday and are not affected.
9. **p can be exactly 0 with few draws (small).** `strategy_lab.py:601` (20 draws), `review_prop.py:114` (40), `idea_lab.py:120` (300) omit the
   +1 that `families.null_p` has.

## Checked, no problem found

- Null v3 itself: one shared draw per session, 20,000 draws, (1 + k) / (1 + n).
- O'Brien-Fleming constants: 5.1% at the ten planned looks.
- Idea-lab thresholds, on 100-200 pure-noise signals per cell with AR 0, 0.95 and 0.99 (pre-2022 rows): direction at most 2%, options 0%,
  range at most 3%, question 0%, power 0% (40 per cell). Strict enough one by one. The gap is that they are uncounted.

## Opinions, not defects

- The sign-flip null gives credit for market drift: a mostly-long rule in a rising market beats its mirrored twin. Report
  the edge against equal average exposure as well.
- Some "PROMISING" questions look mechanical (a gap up makes a close above yesterday's high likely). The base rate is too easy a
  benchmark there. Compare with the opening position instead.
- `review_prop.py:108` treats same-day trades as independent. Summing by day, as sealed.py does, is safer.
- Treat 2022 to Jan 2026 as spent for NQ price rules. New domains need their own untouched period, declared first.

## What the new core does and does not fix

ledger.py forces registration before a result and counts everything. stats.py corrects over that total. Legacy searches can
be added with `add_legacy`, which raises m for every later test. That is a policy choice: with m = 800,000 a single new test
needs z of about 5.3 to beat luck. Separate, pre-declared budgets per domain are the alternative. Whichever is chosen must be written
down before the first result. The ledger cannot know about a test somebody ran and never registered.
