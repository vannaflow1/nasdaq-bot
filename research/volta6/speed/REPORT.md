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
