# DRAFT rule for bad price days in the forward tests

Status: **waiting for the owner's approval. Not applied anywhere.** Applies to F10, F12 and F13 alike.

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
- The forward designs are frozen. If approved, the rule is added as a dated note next to them, never by editing them.
