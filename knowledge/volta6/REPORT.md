# Volta 6.0 status report (29 Dec 2026)

## Result
- **No new strategy.** 29 hypotheses, 213 counted variants, six research fields. None passes gate 1. 19 failed, 10 are inconclusive.
- **Most important finding: our test years are too short for the edges we are looking for.** An independent reviewer planted true edges into real prices and counted how often our own gate finds them:

| True edge before costs | NQ, 726 trades | NQ, 326 trades | ES, 477 trades |
|---|---|---|---|
| +0.08R | 22% (4%) | 7% (0%) | 4% (0%) |
| +0.12R | 66% (24%) | 25% (4%) | 20% (4%) |
| +0.20R | 100% (96%) | 72% (42%) | 86% (50%) |

Limit t 2.5; in brackets t 3.5, which applies after more than 20 variants. Without a planted edge: no false pass in 800 tries. So the gate is honest but nearly blind to edges of 0.05-0.10R, the size Volta hopes for. More ideas on 2017-2019 won't change that. More days will. The hourly job found the same independently: 19% for +0.08R.

## What was built
| Part | Where | State |
|---|---|---|
| Locked price door, only 2017-2019 (ES, YM, bonds 2017-2018) | `volta6/data.py` | tested |
| One common test for everybody: fills, costs, coin test, one minute later, gate 1, trades needed | `volta6/harness.py` | tested; matches Volta 5 on 731 opening-candle trades |
| No test without 17 fields written beforehand; one book per agent | `volta6/registry.py` | tested |
| Registry of old research, 155 entries, searchable, closed-year numbers hidden | `knowledge/volta6/legacy.jsonl`, `python -m volta6.search "gold overnight"` | tested |
| Leaderboard built from the books | `python -m volta6.board`, `knowledge/volta6/LEADERBOARD.md` | works |
| Charter for agents | `research/volta6/CHARTER.md` | used by all |

## Agents
They work when started in a chat. None runs by itself; the hourly job "Volta edge engine" is unchanged.

| Agent | Hypotheses / variants | Outcome |
|---|---|---|
| 1 Momentum | 4 / 28 | High-volume moves don't go on; one test too weak |
| 2 Reversion, spreads | 4 / 37 | Fast moves don't come back; index gaps don't close |
| 3 Order flow, execution | 4 / 33 | No direction. Limit entries save under 0.1 bp in NQ for random entries. Stops overshoot 2.6 bp on average within the minute in NQ, 4.2 in gold, 8.7 in oil |
| 4 Volatility | 4 / 39 | Size of the day is predictable, direction and exits are not improved by it |
| 5 Cross-market | 4 / 26 | Bonds, VIX futures, breadth and index splits don't confirm or warn |
| 6 Papers | 4 / 22 | 8 papers read, 4 tested, none tradable |
| Manager, rounds 2 and 3 | 5 / 28 | Followed the three best leads, see below |
| 8 Integrity | - | Rebuilt the key numbers with own code: same results. Found the faults below |
Agent 7 (portfolio) had no strategy to combine; the manager measured the overlap instead.

## The leads that were followed up
| Lead | Follow-up | Verdict |
|---|---|---|
| ES with the day's move at 11:30, +0.13R, t 2.8 | average of all times 10:30-13:30 +0.04R; Dow +0.03R | FAILED: best of many times |
| Overnight leader of NQ and Russell falls back, +5.4 bp | after both costs t 1.3; four sister pairs -1.0 bp | INCONCLUSIVE, weak |
| Fast moves go on when VIX is 20 or more | right sign in ES, Dow, NQ, not in gold; only 53-64 days | INCONCLUSIVE |
| Published noise band on ES, Dow, Russell (so far only followed in NQ) | +3.9, +3.1, +2.6 bp a trade after costs; mean t 1.35 to 1.69; 2018 carries it | INCONCLUSIVE, **best open lead** |
| Is it volatility that makes it pay? | inside each year: no (t 0.07) | FAILED |

## Overlap (daily results, Jul 2017 - 2018)
- Opening candle in NQ against the noise bands: 0.12 to 0.29. Truly different.
- The four noise bands among each other: 0.56 to 0.82. One bet, not four.
- The payout engine was not used: nothing reached the level at which it may judge.

## Ranked next research
| # | What | Why | Needs | Chance to learn something |
|---|---|---|---|---|
| 1 | Noise band, unchanged, on ES and Dow 2011-2016 | mechanism published, right sign in three markets; about 1,000 more trading days would give t of roughly 2.3 to 2.9 if the effect is real | owner's yes to use these older years as evidence. Data is on the PC | high |
| 2 | Real fills of the opening candle in the NinjaTrader simulation | costs decide more than any filter | owner starts it once | high |
| 3 | Hourly queue: London open (NQ from 14:00 was rejected on 29 Dec: +0.035R, t 0.7) | already registered | nothing | low: about 350 trades again |
| 4 | Fast moves with high VIX, unchanged, 2011-2016 | same mechanism in three indices | same yes as 1 | medium |
| 5 | Day-size forecast for position size on frozen strategies | even risk per trade, no edge by itself | paper test | medium |
| 6 | NQ buy and sell volume after 2018 | flow tests in NQ were too weak | conversion of tick files on the PC, only for open years | low |

## Data map
| Market | Open for research | Quality | Realistic use |
|---|---|---|---|
| NQ | 2017-2019 | good, contracts marked | most searched market; new ideas need a new mechanism |
| ES, YM | 2017-2018 (2019 closed) | good, rolls not marked | trend rules, best open lead |
| RTY | Jul 2017-2019 | good, rolls not marked | thinner, pairs and trend |
| Gold, oil | 2017-2019, with buy and sell volume | good | costs of 1.5 and 6 bp rule out short trades |
| 10-year bond | 2017-2018 | good, rolls not marked | as information only |
| VIX futures, NYSE breadth | 2017-2019, 5 minutes | clocks checked | as information only |
| NQ order flow | 2017-2018 | order-size columns change in mid-2017 | too short |
Sunday evenings are missing in all files. Private bars stay out of the repo.

## Faults found and repaired
1. Stops were not rounded to the price grid, which made results slightly too good. Fixed before round 2; round 1 ran on the old version, where nothing passed anyway.
2. Printed "smallest visible edge" was 1.3 to 1.7 times too small. Fixed.
3. Yesterday's close was one session too old after half days (20 days in NQ). Fixed; it moves the noise band from t 1.35 to 1.69. Its status went from FAILED to INCONCLUSIVE.
4. **The manager's overlap script and one harness check used Volta 5's loader, which opens NQ up to January 2026 and computes the already known opening candle on all of it; the cut to 2019 came afterwards.** Nothing after 2019 was printed or used. The script is replaced and a test now blocks this for all research scripts.
5. Agents had no access to the project notes; they used the charter's list of dead ideas.

## Efficiency
About 1.4 million tokens for the eight agents; the reviewer (0.3 million) was the most useful one. Paused until there are more days: new ideas on 2017-2019 in reversion, cross-market and order flow.

## Untouched
Frozen opening candle, noise band and F10/F12/F13 paper tests, the hourly job, all scheduled jobs. Confirmations used: 0 of 10. Exams: 1 of 5. No orders, no purchases.
