# Volta 6, Phase 2: revised plan for prop-firm futures (31 Dec 2026)

**Status: plan only. No experiment run, nothing registered.** Replaces sections 6 and 9 of claude/phase-2-0-audit-2026-12-31.md. The original `viewer-notrail v1` is unchanged.

## Short answer
1. **Your six markets are all allowed at MyFundedFutures and Lucid, each with a micro.**
2. **Treasury futures are out:** neither firm lists them. **Currencies are allowed,** but Lucid only has the full-size contracts.
3. **Gold is limited at MyFundedFutures:** 5 micros in a 50K account.
4. **Found on the way: Lucid's hedging rule may hit our two-account plan.** Two strategies on NQ in separate accounts, also at different firms, may not be long and short at the same time.
5. **Best three research lines:** better use of the original NQ strategy, the opening candle in Dow, S&P and Russell, and one trend rule in currencies.

## 1. Verified market universe
**Main targets:** MyFundedFutures (Builder 50K) and Lucid (Pro/Flex). **Reserves:** Tradeify, FundedNext, TradeDay. Read on the firms' own help pages; stored copies of 30 and 31 Dec 2026.

| Market | MyFundedFutures | Lucid | Tradeify | FundedNext | TradeDay | Decision |
|---|---|---|---|---|---|---|
| NQ / MNQ | yes / yes | yes / yes | yes / yes | yes / yes | yes / yes | **IN** |
| ES / MES | yes / yes | yes / yes | yes / yes | yes / yes | yes / yes | **IN** |
| YM / MYM | yes / yes | yes / yes | yes / yes | yes / yes | yes / yes | **IN** |
| RTY / M2K | yes / yes | yes / yes | yes / yes | yes / yes | yes / yes | **IN** |
| GC / MGC | yes / yes, **capped** | yes / yes | yes / yes | yes / yes | yes / yes, capped | **IN** |
| CL / MCL | yes / yes | yes / yes | yes / yes | yes / yes | yes / yes | **IN** |
| 6E, 6B, 6J, 6A | yes; micro only euro, Aussie | yes; **no micro** | yes; micro euro, Aussie | yes; micro Aussie | yes; micro euro | **IN, second line** |
| ZN, ZB, ZF, ZT | **no** | **no** | **no** | **no** | yes | **OUT** |
| Copper, gas, platinum | restricted now | yes, no micro | mostly | mostly | yes | OUT |
| Silver | micro only, capped | yes / yes | full size only | yes / yes | yes / yes | OUT for now |
| Nikkei | no | yes | yes | no | yes | OUT |
| Grains, livestock, stocks, options | | | | | | OUT (your decision) |

**Sources**
| Firm | Page |
|---|---|
| MyFundedFutures | help.myfundedfutures.com: 9735811 (instruments, metal caps), 9558251 (hours), 8444599 (fair play), 10244682 (cross instrument), 14290805 (Builder 50K) |
| Lucid | support.lucidtrading.com: 11508978 (products, 26 Aug 2026), 11404729 (hours), 11404734 (hedging), 11404728 (automation, news) |
| Tradeify | help.tradeify.co: 10468222 |
| FundedNext | helpfutures.fundednext.com: 17225740 |
| TradeDay | tradeday.freshdesk.com: 103000008862 |

Recheck before any purchase, lists change.

### Restrictions that change the research
| Rule | MyFundedFutures | Lucid | Effect |
|---|---|---|---|
| Flat by (New York) | 16:10 | 16:45 | No strategy may need a later exit. The original is out at 15:55 |
| Half days | must be closed before the early close, else the account is breached | same duty | The bot needs a holiday calendar |
| Size, 50K | 4 minis or 40 micros, all markets together | 40 micros (our notes) | Two strategies share the limit |
| Micro metals | 3 in 25K, **5 in 50K** | none stated | At a 0.3% stop about $535 risk at most, not $1,000 |
| Hedging | no opposite positions in the same underlying | none across accounts or firms in the same **or correlated** contracts; different contracts in one account are fine | See below |
| Bots | allowed if tailored to own settings and not exploiting simulated fills; unattended use not confirmed | allowed | Written answer still open |
| News | Builder: unrestricted; the general fair-play page restricts top-tier releases | allowed on Pro and Flex | Ask MyFundedFutures which page counts |

- **Hedging:** the plan "video at MyFundedFutures, opening candle at Lucid" can collide whenever the two are open in opposite directions. The same goes for S&P against NQ. Before any two-account plan is used, count how often that happens and add a block.
- **Tradeify:** its API works only on live accounts, not in evaluation or simulated funded accounts. Another bot route would be needed.

### Cost per micro round trip, today's prices
Listed fees plus two ticks:
| | MNQ | MES | MYM | M2K | MGC | MCL |
|---|---|---|---|---|---|---|
| MyFundedFutures, bp | 0.5 | 1.2 | 1.1 | 2.1 | 1.2 | 4.0 |
| Lucid, bp | 0.4 | 0.9 | 0.8 | 1.5 | 1.0 | 3.8 |
| Used in our tests | 0.71 | 1.0 | 1.0 | 1.6 | 1.5 | 6.0 |

NQ is the cheapest market by far. Our numbers are too kind for S&P, Dow and Russell at MyFundedFutures: use 1.2, 1.2 and 2.2. Euro: 1.2 bp full size at Lucid, about 2.7 bp as a micro.

## 2. Data for each market
| Market | On file | Where | Discovery | Later years |
|---|---|---|---|---|
| NQ | 2014 - Jan 2026 | repo | 2017-2019, heavily used | Seen by several strategies. Only new days are clean |
| Gold | 2011 - Jun 2026 | repo | 2017-2019 | Partly used by old searches |
| Oil | 2011 - Jun 2026 | repo | 2017-2019 | Partly used by old searches |
| ES | 2006 - May 2026 | other PC | 2017-2018 | 2019-2021 reserved for the frozen test; later partly used |
| YM | 2006 - May 2026 | other PC | 2017-2018 | 2019-2021 reserved; not opened |
| RTY | Jul 2017 - May 2026 | other PC | Jul 2017-2019 | 2020 on not opened |
| 6E, 6B, 6J, 6A | 2006 - May 2026 | other PC | 2017-2018 | **2019 on not opened** |

"Other PC" and "not opened" come from our notes. The computer linked to this chat doesn't show those files.

## 3. Tested and unexplored
| Family | Already tested | Open |
|---|---|---|
| Original's rule | NQ; unchanged on ES (+0.12R, t 1.0), YM (-0.03R), RTY (-0.02R) | Stop width: only 2 x ATR was ever used. Gold and oil only with the related noise band, which failed |
| Opening candle | NQ (tuned heavily, exam failed at t 0.99), gold and oil (failed), ES and YM 2006-2018 (t 1.1 and 2.1) | **ES and YM from 2019. RTY at all (no test found)** |
| Noise band | NQ, gold, oil, London, ES/YM/RTY 2017-2018 | ES and YM 2019-2021 (frozen, waiting). **Currencies** |
| Reversals, sweeps, failed breaks | NQ, gold, oil, RTY, weekly levels | Only with new information, such as order size |
| Volatility expansion | NQ, gold, oil, RTY | Nothing strong. Day size can be forecast, direction can't |
| Index spreads | four pairs, two methods | Nothing |
| News | NQ, oil stocks report | Gold: too few days for our gate |
| Time of day | all six markets, currencies | Effects smaller than costs |

## 4. Priorities
### 0. Checks without testing a strategy
- How often do video and opening candle hold opposite positions at the same time?
- Put metal caps, 16:10, half days and the shared size limit into the account simulator.
- Check and load the files from the other PC.

### 1. Improve the use of the original in NQ (most promising for payouts)
- **Stop width** as a separate version `viewer-dev-01`: 1.5, 2.5 and 3 x ATR, same entries. Reason: a wider stop may give calmer results and fewer dead accounts, even at the same profit. 3 variants.
- **Real fills** at the strategy's own signal minutes, from the tick recordings.
- Account rules with the original entries: bet size by account state, stop for the day.
- **Limit:** in NQ old data can give PROMISING at most. Proof needs new days.

### 2. Opening candle in Dow, S&P and Russell (best chance of a second strategy)
- **Why:** it is the most different trade we have; in NQ its daily results correlate only 0.29 to 0.43 with the video strategy. The Dow was positive in 2006-2018.
- **How:** the simple original rule (stop at the candle's far end, 10R), unchanged. All three markets averaged per day. 1 main version plus the version that skips small gaps. 2 variants.
- **Doubts:** the NQ version failed its exam. The stop may be too small for the cost, that is checked first. The three markets move together with NQ, whose years we know, so this is weaker proof than it looks.

### 3. One trend rule in four currencies (best diversification, lower odds)
- Published noise band, unchanged, 6E, 6B, 6J, 6A averaged per day, 1 main version and 2 neighbours. 3 variants.
- **Why:** moves independently of stock indices, and 2019 on is clean.
- **Doubts:** the same rule failed in gold and oil. **Our rules call it a duplicate, so it needs your exception.** At Lucid only full-size contracts: about $430 risk per contract at a 0.3% stop.

### 4. NQ pushes made by small orders turn back (parked)
Only if order-size data for 2019 can be built. 3 variants.

### Waiting separately
Noise band on ES and Dow 2019-2021: approved and frozen, needs the other PC. Low diversification, because it is nearly the same bet as the original. It opens the same years as line 2, so **line 2 must be frozen before it runs.**

### Not planned
Gold and oil get no line of their own for now: opening candle, noise band, sweeps, fades, flow and session effects all failed there. They stay in the universe for a new reason. SPX option flow is dropped as well: options are outside your universe, and as a pure signal it needs data we haven't found.

## 5. Validation and contamination
1. **At most 11 variants** in lines 1 to 4. Each is registered first and reported, also if it fails.
2. **Discovery:** today's gate 1 unchanged (300 trades, net at least +0.05R, t 2.5, most years positive, one minute later and harsh fills positive), plus median stop at least 20 times the cost. Line 1 is judged by calmer results at equal risk, compared per day with the original.
3. **Next steps:** one frozen confirmation, one exam with your yes, then new days.
4. **About 2,900 variants came before.** A nice NQ result on old data proves little.
5. **ES, YM and RTY are not blind after 2019.** They rise and fall with NQ, and NQ's results there are known.
6. **Two years are short.** One market with 485 days sees only edges of about +0.15R. Averaging correlated indices helps little; four currencies help more.
7. Unmarked contract changes in the other PC's files must be removed first.
8. **Portfolio step only for survivors:** overlap, correlation, results on the original's losing days, then the account simulation with the rules above. Judge: extra net payouts per year, not number of strategies.
9. **Stop rule:** if lines 1 to 3 fail, end the search on old data and rely on new days.

## 6. Decisions for the owner
1. Approve this universe and the order 0, 1, 2, 3?
2. Exception for the noise band in currencies?
3. Connect the other PC's folder `Documents\data\futures_1min` (read-only)? Lines 2 and 3 need it. Line 0 can partly start and the stop-width test can run without it.
