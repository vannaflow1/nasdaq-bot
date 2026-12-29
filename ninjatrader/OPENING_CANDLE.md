# Opening candle in simulation: how to use it

**Status, 29 Dec 2026**

| | |
|---|---|
| Written, compiled against the real NinjaTrader 8.1.9 core file (outside NinjaTrader) | yes |
| Same trades as Volta's Python model on 122 past sessions (Aug 2025 - Jan 2026), all four settings | yes, 326 of 326 |
| 40 safety and fault tests (wrong account, no stop, rejected orders, restart, late data ...) | passed, in a test bench |
| Compiled with F5 inside NinjaTrader | **not yet** |
| One simulated trade in NinjaTrader | **not yet** |

It trades 1 MNQ, once a day at most, only on NinjaTrader's own simulation accounts. The purpose is one number: what do real orders cost?

## Setup, once (about 15 minutes)
1. The file `VoltaOpeningCandle.cs` must be in `Dokumente\NinjaTrader 8\bin\Custom\Strategies`.
2. **Neu > NinjaScript Editor**, open `VoltaOpeningCandle` in the list, press **F5**. Red lines at the bottom: stop, copy them, send them to Claude.
3. Control Center, tab **Konten**, right-click, **Simulationskonto hinzufügen**. Create four accounts with exactly these names: `Sim111`, `Sim112`, `Sim113`, `Sim114`.
   Disconnect and reconnect once. If NinjaTrader refuses a name, tell Claude.
4. Open a 1-minute chart of **MNQ**, current contract, **40** days back. Right-click, **Strategien**, add `VoltaOpeningCandle` four times:

| Setting | Konto | Rule |
|---|---|---|
| Half15R | Sim111 | stop 50% of the candle, target 15R |
| Far5R | Sim112 | stop far end, target 5R |
| Far3R | Sim113 | stop far end, target 3R |
| Half5R | Sim114 | stop 50%, target 5R (the aggressive evaluation, for comparison) |

5. Switch **Aktiviert** on for each. **Neu > NinjaScript Ausgabe** must say four times `SIMULATION. Volta ... is ready on Sim11x (type Simulator)`. `will NOT trade` gives the reason.

## Every trading day
PC on, NinjaTrader connected, strategies on from **15:20 to 22:01 Luxembourg time** (14:20 to 21:01 from 15 to 27 March 2027). Nothing else to do.
Don't open the ledger in Excel while it runs; copy it first.

## After 40 trades (or any time)
Send the four `ledger_...csv` files from `Dokumente\NinjaTrader 8\volta_orb` to Claude, or run `python tools/orb_sim_check.py ledger_Far5R.csv ...`.
Average cost per trade up to 1.2 bp of the price (3.4 points at 28,000) = encouraging, up to 2.0 bp (5.6 points) = inconclusive, above = stop and rework.
Where the limits come from: with half the measured edge the best account still earns about $950 a year at 3.4 points and about $200 at 5.6.

## Switch it off
**Aktiviert** off. Is a trade open? Close it by hand first, because NinjaTrader cancels its stop. To remove everything: delete the file and press F5 once in the editor.

## What protects you
- Before every order the account's **type** must be `Simulator`. A broker or funded account is refused even if it is named Sim112. The name is only a second check.
- Each setting accepts only its own account, and never switches. A position on any other account is never touched.
- No working stop five seconds after the fill: the trade is closed and marked. A stop that disappears later: the same.
- A restart never opens a second trade that day. A position left over from a restart on the script's own simulation account is closed.
- Missing minutes, late data, wrong contract, old gap limit, holiday: no trade, and the reason goes into the ledger.

## Three things that are kept apart
| | What it is | Where |
|---|---|---|
| Historical backtest | model on old bars | `payout/strategies.py` |
| Paper test | model on new bars every night, **no orders** | `payout/forward.py` |
| NinjaTrader simulation | real order flow against simulated fills | this script, `volta_orb` folder |

## Known differences from the model
- On the first day of a new contract (4 days a year) the model knows no gap and trades; the script knows the gap and may skip.
- A simulation usually fills better than the market. A good result here is necessary, not proof.
- Files: `ledger_` (one line per day), `orders_` (every order event), `log_`, `state_` in the folder `volta_orb`.

Test it yourself: `bash ninjatrader/test/run_opening_candle.sh`
