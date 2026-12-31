# Economics of the unchanged video strategy with $600 (31 Dec 2026)
Plan and code committed before the run (one amendment, see PLAN.md). Account side only; all days already used, so this describes and proves nothing. Simulator rewritten separately in plain Python: 800 of 800 years identical (`check.py`). Raw output: RESULT.txt.

## 1. Strategy and account are two different things
- **Strategy:** 1,869 trades 2014 - 11 Dec 2026, +0.24R, 65% of months up.
- **Account, official Builder 25K rules, $500 a trade, one account:** 47% of evaluations pass, **32% of funded accounts ever pay**, about 1.4 funded accounts a year are closed only because the strategy had no trade for 7 days.
| $600, one year | Year above zero | No payout | Middle | Average | $600 used up |
|---|---|---|---|---|---|
| Monte Carlo, edge as measured | 42% (95% range 28 to 58) | 27% | -534 | +513 (+35 to +1,129) | 56% |
| True order of days | 30% | 25% | -555 | +111 | 66% |
| A third of the edge | 26% | 38% | -567 | +4 | 71% |
| No edge | 19% | 43% | -567 | -178 | 79% |
The true order is worse than the random mix because good and bad stretches last longer than 20 days (blocks of 126 days: 37%).

## 2. Corrections to figures given earlier today
Earlier 25K figures assumed $63 for every evaluation and an account that never closes for inactivity. With the official 7-day rule and the advertised discounts (40% twice, then 30%) the picture is worse: year above zero 42% instead of 64%, both on the same Monte Carlo paths.

## 3. What helps and what doesn't (all else equal, measured / a third of the edge)
| Change | Year above zero | Verdict |
|---|---|---|
| Baseline: one account, $500, no limit | 42 / 26% | |
| **$4 token trade so the account stays open** | **58%; true order 59% instead of 30%** | **by far the biggest lever, needs the firm's yes** |
| At most 1 evaluation a month | 46 / 32%; **true order 47% instead of 30%** | helps: it keeps money back during losing stretches. First payout much later (94 instead of 53 sessions) |
| At most 2 a month | 43 / 27%; true order 35% | little |
| At most 3 a month | 42 / 26% | nothing |
| $350 a trade | 42 / 24% | no better, average year lower |
| $350 or $200 only once funded | 40 or 2% | worse: rounding to whole micros leaves too little size to reach the buffer |
| $600 in the evaluation | 42 / 27% | the same |
| Two accounts together ($350 and up) | 27 / 14% | higher average, far more years with a loss |
| Second account only when the first is funded ($500/$350) | 29 / 15% | the same problem |
| Keeping payouts instead of buying again ($500/$350) | 40 / 25% | about the same, smaller swings |
| $105 for every evaluation | 24% | the discount decides a lot |
| 10% of payouts refused | 39% | |

## 4. Three goals, chosen on one half of the days, judged on the other
| Goal | Policy | Year above zero | Average | Middle | Payout within 6 months | $600 used up |
|---|---|---|---|---|---|---|
| A highest average | two accounts together, $500-600 / $500 | 27 / 15% | **+779** / +10 | -567 / -567 | 52 / 42% | 77 / 87% |
| B most years above zero | one account, 1 evaluation a month, $500-600 / $500 | **46 / 32%** | +467 / +18 | -261 / -567 | 61 / 51% | 46 / 60% |
| C payout with limited loss | one account, 2-3 a month, $200 / $500 | 33 / 18% | +244 / -85 | -200 / -346 | 35 / 22% | **2 / 8%** |
| Baseline | one account, $500 / $500, no limit | 45 / 26% | +648 / +2 | -396 / -567 | **75 / 62%** | 53 / 71% |
(measured edge / a third.) With the token trade: A 39%, B 59%, C 44%, baseline 61% of years above zero at the measured edge; in the true order one evaluation a month 63%, no limit 59%.
- **Goal C as first asked (at most $300 used in 9 of 10 cases) can't be met by any of the 288 policies.** The least was about $494 at the cautious edge.
- B beats the baseline on its own goal by 1 to 6 points in the random mix and by 17 in the true order (about 13 independent years, so not certain). A beats it on the average only by taking far more risk. C trades speed for a smaller loss.

## 5. Big months
The best 15 of 156 months bring 52% of the strategy's profit. One account, 2 a month, $500 / $350:
| | Year above zero, Monte Carlo / true order | Average year |
|---|---|---|
| All months | 40 / 24% | +308 / -218 |
| Best 15 with half the winners | 31 / 13% | +37 / -393 |
| Best 15 missed | 17 / 7% | -278 / -472 |
| 15 random months missed | 29% | -16 |
- **The account depends on the big months as well.** Its caps on winning days don't protect it.
- Timing matters: with a big month in the first 63 sessions 34% of years end above zero, without one 19% (true order).
- Cutting big winners was not tested as a strategy change; near targets already failed earlier (1.5R +0.08R, 2R +0.13R).

## 6. Limits
One firm and one plan. The price of the 25K is not on an official page. Whether a token trade counts, and whether the evaluation has the 7-day rule too, is unconfirmed (only the funded stage is modelled). Live stage after the 5th payout is not counted. 21 sessions a month. The sizes are whole micros at today's price level. History was used many times, so the measured edge is probably kind.
