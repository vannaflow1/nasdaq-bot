# Selling QQQ iron flies on high-gamma days: re-check of 25 Dec 2026 (no test registered)

Rule (Volta's paper trade since Oct 2026, `volflag.py`): gamma rank above 0.7 -> sell the nearest at-the-money QQQ straddle, buy wings
twice as far out, hold to expiry. End-of-day quotes 2017 - Dec 2025, sold at the bid, bought at the ask.

| | Trades | Average (bp of QQQ) | t | p |
|---|---|---|---|---|
| High-gamma days | 628 | +8.1 | 3.1 | 0.002 |
| of which 2022-2025 | 346 | +8.6 | 3.0 | 0.0045 |
| All other days | 1467 | -9.8 | -3.0 | - |
| High-gamma days with 3 bp more cost | 628 | +5.1 | 2.0 | 0.035 |

t and p use the stricter methods of `research/core/stats.py` (the original note said t 3.3).

**Why this is still not proof**
- The rule was found on these same years, after other thresholds and wing widths had been tried on them.
- It is pay for risk: many small wins, some large losses. Without the best 5% of trades the average is only +1.6 bp. Deepest fall: 1,029 bp.
- A clean check needs other funds or older years. The free 2008-2025 archive (`tools/options_daily.py`) answers "not found" since Nov 2026.
- The paper trade alone needs very long. For 80% power with about 87 trades a year:

| True average | at 5% error | at 1% error |
|---|---|---|
| +8 bp | about 4 years | about 7 years |
| +4 bp (half, the usual shrinkage) | about 17 years | about 27 years |

**Decision:** keep the free paper trade, spend no error budget, do not trade it. Look again only if clean SPY or IWM option history with
bid and ask turns up. Those funds move with QQQ, so only years before 2017 would be truly new.
