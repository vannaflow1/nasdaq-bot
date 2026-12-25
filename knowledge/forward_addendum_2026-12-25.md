# Addendum to the forward tests F10, F12 and F13: bad price days

Status: **approved by the owner on 25 Dec 2026, in force since v4.1.** Applies to F10, F12 and F13 alike. Code: `tools/bad_days.py`.

1. **Contract roll:** if the archive switches contract between 08:30 and 15:00 CT, the whole session is excluded.
   Sign: NQ moves more than 0.5% against ES, YM and RTY within one minute and does not come back within 30 minutes.
2. **False price:** if a cash-session price comes right after 5 or more missing minutes, is more than 1.5% away from the
   last price before the gap, and is back within 0.5% of it within 2 minutes, the whole session is excluded. A second data
   source that confirms the price cancels the exclusion.
3. **Excluded means:** no trades counted, and the session is left out of the 14-day averages that set later signals.
4. **Skipped days** (no forecast the evening before) stay skipped. They are never filled in afterwards.
5. **Always show both numbers:** with and without the excluded days. Decisions use the number without them. If the two
   lead to different decisions, the test continues and no evaluation is started.
6. **The rule covers all forward days,** past and future, and is not changed after approval.

Honest limits
- The limits above were written after 30 Oct and 14 Dec were found, and a first estimate of their effect was already
  known: leaving out 30 Oct probably helps F10 and F12, leaving out 14 Dec probably hurts F13. So this rule is not blind.
  Point 5 is there for that reason.
- The forward designs are frozen. This note stands next to them; they were not edited.

## Two repairs in the same release
- **Looks:** the design plans 10 looks, one every 60 trades. The code compared the running result with the limit every day,
  which raises false confirmations from 5.1% to about 6.2%. Now each look is judged once, on exactly its first 60, 120, ...
  trades. This only makes a confirmation harder. No family had reached a limit.
- **News slippage:** the backtest charges extra slippage on news and Fed days, but the forward tests did not, because the
  news table ended on 15 Dec 2025. Days since 19 Oct 2026 are now in `knowledge/data/red_days.csv` and are added weekly.
