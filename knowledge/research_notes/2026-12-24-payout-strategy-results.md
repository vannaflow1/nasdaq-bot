# Payout strategy: what the research program found (24 Dec 2026)

Rule under test: the published noise band on NQ (`tools/paper_replication.py`), unchanged. Same bet as F10/F12/F13, so no new family.

- **Unseen months (plan: `2026-12-24-payout-strategy-unseen-2026-plan.md`).** 30-minute bars match Volta's 1-minute results where both exist (286 sessions, correlation 0.99). 2 Feb to 15 Oct 2026, 152 sessions: +2.7 bp per session after costs, t 0.84, 90% range -1.6 to +7.0. Verdict by the pre-written rule: **still alive, not proven**.
- **Breaking it.** Survives doubled and tripled costs (2.4 bp: +2.2 bp a session 2014-21, +3.1 since 2022) and 5-minute late fills. Since June 2024 it earns +2.3 bp (t 0.7) and nearly nothing with fills 2 minutes late. Without its best 40 days about nothing is left in either period.
- **Other markets** (Oct 2024 to Dec 2026, own costs): ES -0.3, YM +0.3, RTY -0.3 bp a session. Gold and oil fail over 2014-21. No second independent bet, so trading more markets does not speed anything up.
- **Payout within a month** (`tools/payout_design.py`, 18 account types, rules chosen on 2014-21 at half edge). Best chance on 2022-26: LucidDaily 25K end-of-day 4% (net -$2 per evaluation at the measured edge), LucidDaily 50K end-of-day 5% (+$18, but -$86 at half edge). The only one not negative at half edge, LucidDaily 50K intraday: 3%, about +$6. **No account gets a payout within a month with a useful chance and a positive result.**
- **Fastest with a positive result:** LucidFlex 25K at $89: 12/9/6% of evaluations reach a payout at measured/half/no edge, median 38 sessions, net +$93/+$31/-$17. LucidFlex 50K "steady": 25/15/8%, 96 sessions, +$425/+$159/-$5 at $146 with real day sizes.
- **What a month would take:** in a best-case model with one independent result every session, a 50% chance needs roughly 0.3 to 0.4 R average profit per session. This rule makes under 0.1 R.

Limits: 21 sessions = one month; list prices from third-party pages; news-time bans, rejected payouts beyond 5% and future rule changes are not modelled. The best of about 300 rule sets per goal and account was picked on 2014-21, so 2022-26 is the fairer number, but that period had been looked at before for this rule.
