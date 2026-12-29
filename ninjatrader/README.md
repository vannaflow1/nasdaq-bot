# SIM execution path (NinjaTrader 8)

This page is about F10 and F13. The opening candle has its own script and page: [OPENING_CANDLE.md](OPENING_CANDLE.md).

**Status, 25 Dec 2026 - honest version**

| | |
|---|---|
| Compiled against the real NinjaTrader 8.1.9 program files (outside NinjaTrader) | yes |
| Same trades as Volta's Python simulation on the archive bars (5 Nov - 23 Dec 2026) | yes: F10 29 of 29, F13 62 of 62 |
| Compiled with F5 inside NinjaTrader | **not yet** |
| Traded one single SIM day | **not yet** |

**Simulation account only.** The script refuses every account that is not `Sim101` (or `Sim102`...) or `Playback101`, and it always
trades exactly 1 MNQ. Never the funded account (frozen rule).

## Setup (German names as in NinjaTrader's German help, English in brackets)

1. Copy `VoltaBandBreakout.cs` into `Dokumente\NinjaTrader 8\bin\Custom\Strategies`.
2. NinjaTrader: **Neu > NinjaScript Editor** (New > NinjaScript Editor). Open `VoltaBandBreakout` in the list and press **F5**.
   If red lines appear at the bottom: stop, copy them all, send them to Claude.
3. Open a **MNQ** chart, the current contract (not NQ). Right-click it > **Datenreihe** (Data Series): **Typ** Minute, **Wert** 1,
   **Laden von Daten basierend auf** (Load data based on): days, **Tage zurück** (Days back) **40**.
4. Right-click the chart > **Strategien** (Strategies). Pick `VoltaBandBreakout`, press **Hinzufügen** (Add).
   **Konto** (Account): **Sim101**. Variant: F10. Leave the two "tests only" settings alone. **Aktiviert** (Enabled): on. OK.
5. Open **Neu > NinjaScript Ausgabe** (NinjaScript Output). It must say `Volta F10 is ready on Sim101, 1 MNQ, 14 past sessions loaded.`
   "Volta will NOT trade: ..." gives the reason in plain words.

Every trading day: PC on, NinjaTrader connected, strategy enabled **before 15:30 Luxembourg time, until 22:00** (14:30 to 21:00 while
only the US has changed its clocks: 14-27 March 2027). The script converts the time zones itself; do not change NinjaTrader's.
The PC clock must be set automatically (more than 20 seconds off = no trades).

F13 needs its **own** simulation account (`Sim102`); a second Volta strategy on the same account refuses to trade.
When the contract expires (the week of the third Friday of March, June, September, December) the script stops: open a chart of the
next contract and add the strategy there.

## When it does not trade, on purpose

No forecast for today, or one that is old, unreadable or outside 0.2%-6% of price; not a SIM account; US holiday or half day;
fewer than 14 full past sessions or a hole in them; 08:30 Chicago bar missing; bar older than 20 seconds (reconnect);
expiring contract; an unknown open position in the account; restart while a trade was open (that day is over).

**If you switch NinjaTrader off while a trade is open:** NinjaTrader cancels the stop but may keep the position. Close it by hand.

## Checking it against Volta

Every closed trade goes to `Dokumente\NinjaTrader 8\volta_sim_trades.csv`. `R_after_costs` uses Volta's own cost (0.25 points per
trade), so it can be compared directly with Volta's R. Target of the frozen rule: 20 sessions, within 0.05R per trade.
**The grader does this for you:** send `volta_sim_trades.csv` and `volta_sim_log_F10.txt` (same folder) to Claude, or run `python tools/sim_check.py volta_sim_trades.csv`
(with `--bars` and an export of NinjaTrader's 1-minute bars for the fair version). It lists every missing, extra or different trade.
Differences that are **not** execution errors, so check them first:

- **Stops on wild days.** Volta charges a stopped trade 1 to 8 ticks (more on news and fast days, partly known only after the close); a SIM stop usually
  pays about 1. One tick is 0.6% of R or less at the stops of Nov-Dec 2026, but about 1.1% at the stop published for 28 Dec (about 23
  points). On such a day the model alone can exceed 0.05R.
- **Bad price days.** Volta's forward test drops days with wrong prices (30 Oct and 14 Dec 2026) from its trades *and* from the 14-session
  band; NinjaTrader has correct prices and keeps them. That alone changes several of Volta's own trades on other days
  (for example 15 and 23 Dec). A fair comparison runs Volta's simulation on NinjaTrader's own bars
  (**Werkzeuge > Historische Daten**, Tools > Historical Data, can export them).
- **Different bars.** Volta uses Yahoo's NQ bars, NinjaTrader its own MNQ feed. A close right at the band can fall on either side.

## Rules, script against simulation

| Rule | Simulation (`strategy_lab.simulate_day`) | Script |
|---|---|---|
| Check | bar t, uses the close of bar t-1 | the same bar: NinjaTrader stamps it with its closing time |
| Clock | Chicago | chart time -> Chicago, summer time included |
| Band | open x (1 +- 1.2 x mean of abs(close/open - 1), same minute, last 14 sessions, today excluded) | same |
| A session counts with | 300+ cash minutes (and enough overnight bars) | 300+ cash minutes |
| Entry | next bar's open + 1 tick | market order right after the bar closes |
| Stop / target | from the entry price, rounded to the tick (half to even), at least 8 ticks | same, set in ticks from the real fill |
| Target fill | price must trade 1 tick through, never in the entry minute | as the platform fills it |
| Exit | open of the 14:59 bar | market order when the bar before it closes |
| Again after | F10: only a loss, max 3. F13: always, max 4 | same; a failed entry order counts as an attempt |
| Forecast | full precision | 6 digits (no measurable effect) |
| Forecast below 0.2% | trades | does not trade (8 of 2,907 past sessions) |
| Restart, disconnect | do not exist | see above |

## The test

    bash ninjatrader/test/run.sh

Compiles the script, replays the archive bars through it, compares every trade with Python and tries to break each guard.
It cannot show whether the stand-ins (`test/NinjaTraderStubs.cs`, uncertain signatures are marked "memory") match the real NinjaTrader.
