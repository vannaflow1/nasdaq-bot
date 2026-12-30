# Making the two finds fast (30 Dec 2026)
Entries frozen. Only the account side changes: close at the evaluation goal, cap on a funded day (so the best-day rule never blocks a payout), other targets when funded, bet size. Simulator `fast.py` equals the audited engine on plain rules in all 6 plans; goal and cap logic checked by hand (`check.py`). 2017-2019, half of the measured edge, settings chosen on half of the days and judged on the other half.
**Video strategy** (viewer trend, first stop): Builder 50K kept active, $1,000 a trade (half the loss limit). Evaluation: out at +$3,000 in the account, 5R or 15:55. Funded: out at 1.5R, +$1,300 on the day or 15:55.
**Candle**: Lucid Pro 50K, $1,000 a trade; funded out at 2R, $1,000 a day.
| | passed 1 month | paid 1 / 2 / 3 months | average 3 months | middle | bad (1 in 10) | accounts in 3 months | average year | middle year | bad year |
|---|---|---|---|---|---|---|---|---|---|
| video, before (plain rules) | 58% | 3 / 12 / 24% | -118 | -428 | -856 | 4.6 | | | |
| video, new | 76% | 23 / 48 / 65% | +335 | -262 | -856 | 5.6 | +3,037 | +2,635 | -1,701 |
| video + candle, two accounts | 97% | 43 / 74 / 88% | +449 | -423 | -1,892 | 13.8 | +4,960 | +4,242 | -2,671 |
| the same without any edge | | 68% in 2 months | -48 | -890 | -2,039 | 15 | +2,191 | +1,285 | -4,562 |
| video alone without any edge | | 17 / 38 / 54% | -24 | -472 | -963 | 6 | +1,058 | +336 | -2,402 |
Video stress, paid in 2 months: one minute later 47%, 3 points worse 44%, inactivity rule on 45%, only 2017 / 2018 / 2019 50 / 53 / 41%. Smaller bets are slower: $700 / $700 29%, $500 / $500 12%.
- What did it: the day cap, 7% to 38%. Goal exit alone raises passing (58 to 76%), not payouts. Immediate re-entry adds nothing: still 0.57 trades a day.
- The two-account settings were put together from both halves' choices, so a little too good.
- Unverified: $1,000 on one trade, replacing accounts this often (about 48 a year for the pair), several Lucid Pro rules, bots without a person watching at MFFU, a token trade against inactivity.

## Which plan? (`firms.py`, 30 Dec 2026)
Ten plans, video strategy, half edge, 2017-2019, settings chosen on one half of the days for the chance of a payout within 42 sessions and judged on the other. Rules and prices read on 30 Dec 2026, mostly review sites. "Spent" = fees until the first payout, up to 3 years.
| Plan (price used) | paid 2 months | average year | bad year | spent: typical / 90% / 95% / 99% |
|---|---|---|---|---|
| MFFU Builder 50K ($107) | 48% | +3,019 | -1,701 | 428 / 1,498 / 1,926 / 2,997 |
| Lucid Pro 50K ($127) | 46% | +3,167 | -2,320 | 635 / 1,905 / 2,413 / 3,684 |
| MFFU Builder 25K ($63, $500 a trade) | 44% | +1,094 | -1,132 | 315 / 945 / 1,197 / 1,827 |
| MFFU Rapid 50K ($125) | 42% | +4,521 | -2,560 | 750 / 2,250 / 2,875 / 4,375 |
| Tradeify Select Daily 50K ($122) | 40% | +1,601 | -2,438 | 610 / 1,952 / 2,562 / 3,904 |
| Tradeify Select Flex 50K ($122) | 38% | -708 | -2,100 | 488 / 1,464 / 1,952 / 3,050 |
| Lucid Pro 25K ($82) | 37% | +1,504 | -1,398 | 410 / 1,394 / 1,804 / 2,706 |
| MFFU Rapid EOD 50K ($165) | 31% | +2,594 | -3,135 | 990 / 2,970 / 3,795 / 5,775 |
| Lucid Flex 50K ($90) | 29% | +783 | -1,339 | 450 / 1,350 / 1,800 / 2,700 |
| MFFU Rapid EOD 25K ($97) | 24% | +1,120 | -1,804 | 582 / 2,037 / 2,619 / 3,977 |
Rapid 50K set for money instead of speed: +5,846 a year, 31% paid within 2 months. Not simulated: Topstep, Apex, Alpha Futures (monthly fees, activation or five winning days). Accounts are assumed to be kept active with a small trade every 7 days.

## Three accounts at once (`three.py`, 30 Dec 2026), half edge, 2017-2019
Three accounts always running, each in evaluation or funded. "Hole" = deepest cash minus within a year, looked at monthly.
| | paid 1 / 2 / 3 months | 3 months average / middle / bad | year average / middle / bad | hole typical / 1 in 10 | evaluations a year |
|---|---|---|---|---|---|
| 1 Builder | 23 / 48 / 64% | +337 / -262 / -856 | +2,965 / +2,479 / -1,749 | 738 / 2,022 | 19 |
| 3 Rapid, same trades | 21 / 42 / 57% | +2,154 / -1,342 / -3,375 | +13,129 / +9,764 / -7,890 | 3,218 / 8,625 | 74 |
| 3 Lucid Pro, same trades | 21 / 45 / 62% | +848 / -1,004 / -3,048 | +9,663 / +7,770 / -6,820 | 3,048 / 7,623 | 60 |
| Builder + Lucid Pro + Rapid, same trades | 36 / 66 / 83% | +1,338 / -558 / -2,747 | +10,562 / +8,646 / -3,828 | 1,919 / 5,723 | 63 |
| the same, trades dealt out in turn | 7 / 30 / 50% | -384 / -718 / -1,202 | +2,353 / +1,414 / -2,504 | 1,222 / 2,674 | 23 |
| video in Builder and Rapid, candle in Lucid Pro | 49 / 80 / 92% | +1,121 / +11 / -2,687 | +9,147 / +7,793 / -2,938 | 1,688 / 5,185 | 73 |
