# Minimum a trade must earn for a purse of $600 (31 Dec 2026)
Pass mark, set before the run: a year ends with money lost in at most 1 of 10 cases, and a first payout within 42 sessions in at least 6 of 10. Builder 25K at $63 (review-site price), bets of $250, $350 or $500, the best one counts. Net R per trade, after costs. No closed year opened.

| | 1 trade every 2 days (0.57 a day) | 1 a day | 2 a day |
|---|---|---|---|
| Target 1R | +0.23R, 61% wins | +0.20R, 60% | +0.13R, 56% |
| Target 1.5R | +0.30R, 52% | +0.20R, 48% | +0.15R, 46% |
| Target 2R | +0.33R, 44% | +0.25R, 42% | +0.18R, 39% |
| Target 3R | +0.40R, 35% | +0.33R, 33% | +0.23R, 31% |

**The video strategy in its real shape** (few big winners, no target) needs about **+0.50R** (7% loss years, 66% paid in 42); at +0.25R it is 35% / 50% with $500 a trade, 31% / 28% with $350. Shifted copies of its real trades, `budget.py`.
Why more than the invented ones: its average rests on few very big winners, which an account with a goal and a day cap can't use, and its losses come in rows.
Putting a near target on it doesn't close the gap: 1.5R earns +0.077R, 2R +0.127R, 3R +0.193R (REPORT.md of viewer_trend, 2017-2019).

Limits: invented trades are independent and have a constant edge, so real strategies need more. Whole dollars, not whole micros, for the invented ones. Accounts kept active, no refused payouts beyond 5%. Yearly profits are the friendly case. Code: `minimum.py`, `budget.py`.
