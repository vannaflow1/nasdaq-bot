# Volume-profile levels, Step 1 (11 Dec 2026): FAILED, stop

Script: `tools/vp_levels_study.py`. Raw tables: `vp_levels_step1_design_lux.md/.json` (default) and
`vp_levels_step1_design_rth.md/.json` (RTH daily-profile variant). 1-hour vs 1-minute profiles: `vp_levels_1h_vs_1m_lux.json`.

Question: do the owner's levels (daily 40% VAH/VAL of the last 5 days, LVN edges of a 25-day composite,
and their confluence) get more reactions after a touch than random levels? Design years 2014-2021
only (2,038 days). The holdout (2022 - Jan 2026) was NOT looked at, because the design years failed.

Result at the default 20/10 (reaction = 20 pt away before 10 pt through), real minus time-matched placebo:
- A, value-area lines: -0.7 pp (90% range -2.4 to +0.9), 6,480 touches. RTH version -0.6 pp.
- B, LVN edges: -0.7 pp (-4.6 to +3.3), 693 touches. RTH composite is the same: -1.7 pp (Lux) / -1.7 pp.
- C, confluence: -6.2 pp (-16.1 to +0.8), 408 touches. RTH version +3.0 pp (-4.3 to +8.6).
- At 30/15 every type is negative; B is significantly negative (-4.0 pp, range -7.4 to -0.6).
No type passes the gate in either version (20/10 lower bound > 0, other X/Y positive, most years positive).

Real levels ARE touched more often than placebo levels (A 36% vs 24%), because they sit near recent prices.
That is what makes them look like they "work" on a chart. Once touched, they hold no better than a random price.

Method notes
- Placebo matched on touch half-hour and approach side. Unmatched placebo gave a false +2.5 pp on a
  synthetic random walk (later touches have less time to react). Null-calibrated on 3 random walks.
- Prices back-adjusted at the 48 contract switches (contract names from `syms`).
- 1-hour-bar profiles are not materially different: median VA line difference 5 pt (one row), 76% of
  LVN edges matched within a row. 1-minute profiles used, as the spec says.
- Compared with F14 (owner's broader model, median -0.30R): this narrower test also finds nothing.
  Step 2 (family, alpha slot) is not warranted.
