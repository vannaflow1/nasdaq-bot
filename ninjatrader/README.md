# SIM execution path (NinjaTrader 8)

**Status, 24 Dec 2026: compiles against NinjaTrader 8.1.9.3; not yet run through a live session.** Replayed over the
archive's own NQ bars (5 Nov to 23 Dec 2026) through a small stand-in for NinjaTrader's order handling, it made the same 29
trades as `strategy_lab.simulate_day` (F10 #43): same minute, same side, same result to the tick. That checks the rules, not
NinjaTrader's real order handling or data feed: the 20 sessions are for that.
**SIM account only. Never the funded account** (frozen eval rule: "never on the manually traded funded account"). The script
checks this itself: on any account other than Sim101 (or playback) it sends no orders.

## Why this exists

Volta's frozen eval rule (`knowledge/frozen/eval_rule.json`) says no evaluation may be started before
1. the automated order path ran in a SIM account for at least 20 sessions, with fills within 0.05R per trade of Volta's
   own simulation, and
2. there are at least 60 clean forward trades.

Until 15 Nov nothing existed for point 1. This folder is the first attempt: a NinjaTrader strategy that places the same
trades Volta's forward test simulates. It does not make the edge bigger. At the current belief (+0.03R per trade) an
account is worth roughly $30 a month, so this is about being ready and learning, not about income.

## What you need

- A Windows PC with NinjaTrader 8 (free for SIM) that is on and connected from 15:30 to 22:00 Luxembourg time on
  trading days (one hour earlier, 14:30 to 21:00, in the weeks the US and Europe clocks differ).
- A data connection that gives MNQ 1-minute bars (the SIM/demo feed is enough to start).
- Nothing paid. No card.

## Steps

1. Copy `VoltaBandBreakout.cs` to `Documents\NinjaTrader 8\bin\Custom\Strategies`, open `New > NinjaScript Editor` and
   press F5 to compile. If it shows errors, send them to Claude.
2. Open a chart: MNQ (current contract), 1 minute, **Days to load: 25 or more**.
3. Right-click the chart: `Strategies > VoltaBandBreakout`. Account: **Sim101**. Leave the settings at their
   defaults (that is F10's frozen variant #43). Enable it.
4. Every start and every hourly check is written to `Documents\NinjaTrader 8\volta_sim_log.txt` (and to the NinjaScript
   Output window), like `10:00 CT check: close 28412.25, band 28301.10 .. 28479.90 -> inside, no trade`.
5. NinjaTrader switches strategies off when it is closed. Enable it again each trading day before 15:30 Luxembourg.

Shortened exchange days are skipped, as in Volta. After a restart during the day it reads that day's trades back from its
CSV, so the daily limit holds. If Sim101 already holds a position in the same contract it stops and says so.

## How it gets its stop

The stop is 0.2 x the day's expected range. That expected range is Volta's own evening forecast, and the frozen rule says
a day without it does not trade. Every evening Volta now writes it to `knowledge/sim_inputs.json`
(`tools/sim_inputs.py`), and the script downloads that small public file at the first check of the day. If the file is
missing, old, or looks wrong, the script logs why, does not trade at that check, and tries again at the next one.

## Checking it against Volta (the actual point)

Every closed trade is appended to `Documents\NinjaTrader 8\volta_sim_trades.csv`
(entry/exit time in Chicago time, side, prices, stop size, result in R).
Volta's own simulated trades for the same days are in the forward-test numbers (`/scoreboard`, `families.json`).
For each session compare: same number of trades, same side, entry within a minute, result within 0.05R.
Twenty sessions that match = the first precondition of the eval rule is met. If they do not match, the difference is
the finding - send both logs to Claude before changing anything.

## Known differences to expect

- Volta's backtest is deliberately pessimistic (entry one tick worse, stop wins when stop and target are hit in the same
  bar, target needs one tick through). Real SIM fills will often be slightly better. That is fine within 0.05R.
- If the PC, NinjaTrader or the internet is off during a check, that trade is simply missed.
- F13 (the quick-target variant) is the same script with other settings; they are listed at the top of the `.cs` file.
  F10, F12 and F13 share their entries, so running two of them is not diversification.
