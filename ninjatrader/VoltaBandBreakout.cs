// VoltaBandBreakout.cs - NinjaTrader 8 strategy: Volta's noise-band breakout (F10 forward variant 43, F13 forward variant 2).
//
// STATUS (25 Dec 2026): compiles against the real NinjaTrader 8.1.9 files and makes the same trades as Volta's Python
// simulation in a test harness (ninjatrader/test/). It has NOT run inside NinjaTrader yet.
// SIMULATION ACCOUNTS ONLY: it refuses every account that is not Sim101-style or Playback101. 1 MNQ, fixed.
//
// What it does (plain words) - at fixed check times between 09:00 and 14:30 Chicago, while flat:
//   1. band   = today's 08:30 open x (1 +- 1.2 x the average distance from the open at this minute over the last 14 full sessions)
//   2. if the last closed 1-minute bar closed ABOVE the band -> buy at market; BELOW -> sell at market
//   3. stop   = 0.2 x the day's expected range (Volta's evening forecast) x the open, rounded to the tick, at least 8 ticks.
//               No valid forecast for today = NO TRADE (frozen rule).
//   4. target = a multiple of the stop distance. Everything still open is closed at 14:59 Chicago.
//   5. F10: check every 60 minutes, target 5R, at most 3 trades a day, a new one only after a losing trade.
//      F13: check every 15 minutes, target 2R, at most 4 trades a day, always re-enter.
//
// Layout of this file: namespace VoltaExecution = every decision, plain C#, no NinjaTrader (tested trade by trade against
// strategy_lab.simulate_day); class VoltaBandBreakout below = the thin part that talks to NinjaTrader.

#region Using declarations
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.IO;
using System.Net;
using NinjaTrader.Cbi;
using NinjaTrader.Gui;
using NinjaTrader.Gui.Tools;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
using NinjaTrader.Core.FloatingPoint;
#endregion

// >>> PURE (no NinjaTrader below this line; ninjatrader/test/run.sh compiles this block on its own to prove it)
namespace VoltaExecution
{
    using System;
    using System.Collections.Generic;
    using System.Globalization;
    using System.Text.RegularExpressions;

    public enum VoltaVariant { F10, F13 }

    public enum VoltaAction { None, Enter, Flatten }

    public sealed class VoltaDecision
    {
        public VoltaAction Action = VoltaAction.None;
        public int Side;                 // +1 long, -1 short
        public int StopTicks;
        public int TargetTicks;
        public string Note = "";         // printed when not empty
    }

    public sealed class VoltaTrade
    {
        public DateTime EntryTime, ExitTime;   // Chicago
        public int Side, Contracts, StopTicks;
        public double Entry, Exit, GrossPoints, NetR;
    }

    /// <summary>One instance = one variant on one instrument. Feed every closed 1-minute bar in order.</summary>
    public sealed class VoltaEngine
    {
        public const int SessionMinutes = 390;      // 08:30-15:00 Chicago
        public const int Lookback = 14;             // sessions in the band average (frozen)
        public const int MinBarsForHistory = 300;   // Volta's own rule (tools/dukascopy.sessions): fewer bars = not a session
        public const int FirstCheck = 30;           // 09:00, minutes after 08:30
        public const int LastCheck = 360;           // 14:30
        public const int ExitMinute = 389;          // the bar that closes at 14:59 -> market exit at 14:59:00
        public const double BandMult = 1.2;
        public const double StopShare = 0.2;
        public const int MinStopTicks = 8;
        public const double CommissionPoints = 0.25;  // Volta's cost per round trip, used for R only
        public const double MinForecast = 0.002, MaxForecast = 0.06;   // brain forecasts 2014-2026 lie in 0.0008-0.0526

        public readonly VoltaVariant Variant;
        public readonly int EveryMinutes, MaxTrades;
        public readonly double TargetR, Tick;
        public readonly bool OnlyAfterLoss;

        private readonly List<double[]> history = new List<double[]>();   // |close/open - 1| for minutes 1..390
        private readonly List<DateTime> historyDates = new List<DateTime>();
        private double[] close;                     // close[m] = close of the bar that ends m minutes after 08:30
        private double firstOpen;                   // 0 = the 08:30 bar is missing
        private int bars;
        private bool anyDayBefore;
        private double forecast;

        private bool pending, stopForDay;
        private int entries, side, openQty, closedQty, stopTicks;
        private double entrySum, exitSum;
        private DateTime entryTime, entryDay;
        private string savedState;

        public VoltaEngine(VoltaVariant variant, double tick)
        {
            Variant = variant; Tick = tick; Day = DateTime.MinValue;
            if (variant == VoltaVariant.F10) { EveryMinutes = 60; TargetR = 5.0; MaxTrades = 3; OnlyAfterLoss = true; }
            else { EveryMinutes = 15; TargetR = 2.0; MaxTrades = 4; OnlyAfterLoss = false; }
        }

        public DateTime Day { get; private set; }
        public int EntriesToday { get { return entries; } }
        public int HistorySessions { get { return history.Count; } }
        public bool Busy { get { return pending || openQty > 0; } }
        public bool HasForecast { get { return forecast > 0; } }

        /// <summary>Minutes after 08:30 for a bar's CLOSE time in Chicago (the first cash bar closes at 08:31 = 1).</summary>
        public static int Minute(DateTime ct) { return ct.Hour * 60 + ct.Minute - 510; }

        public static bool IsCheck(int m, int every) { return m >= FirstCheck && m <= LastCheck && (m - FirstCheck) % every == 0; }

        /// <param name="ct">close time of the bar, Chicago</param>
        /// <param name="inPosition">does the strategy hold a position right now</param>
        /// <param name="live">false = this bar only feeds the band average</param>
        /// <param name="block">not empty = reason why no new trade may be opened now</param>
        public VoltaDecision OnBar(DateTime ct, double open, double closePrice, bool inPosition, bool live, string block)
        {
            VoltaDecision d = new VoltaDecision();
            int m = Minute(ct);
            // flat by 14:59, also when that very bar never arrived (disconnect) and the next one is much later
            if (inPosition && (m >= ExitMinute || ct.Date != entryDay)) { d.Action = VoltaAction.Flatten; d.Note = Stamp(ct) + " time exit"; }
            if (m < 1 || m > SessionMinutes || ct.DayOfWeek == DayOfWeek.Saturday || ct.DayOfWeek == DayOfWeek.Sunday) return d;

            if (ct.Date != Day) StartDay(ct.Date);
            if (!double.IsNaN(close[m])) return d;                      // the same bar twice: never act twice on it
            if (m == 1) firstOpen = open;
            close[m] = closePrice; bars++;

            if (d.Action != VoltaAction.None || !live || !IsCheck(m, EveryMinutes) || inPosition || openQty > 0) return d;
            if (stopForDay || entries >= MaxTrades) return d;
            string no = WhyNot(block);
            double sigma = 0;
            if (no == "")
            {
                foreach (double[] h in history) sigma += h[m];
                sigma /= history.Count;
                if (!(sigma > 0)) no = "band is zero";
            }
            if (no != "") { d.Note = Stamp(ct) + " check: NO TRADE - " + no; return d; }

            double up = firstOpen * (1 + BandMult * sigma), dn = firstOpen * (1 - BandMult * sigma);
            int s = closePrice > up ? 1 : (closePrice < dn ? -1 : 0);
            d.Note = string.Format(CultureInfo.InvariantCulture, "{0} check: close {1:F2}, band {2:F2} .. {3:F2} -> {4}",
                                   Stamp(ct), closePrice, dn, up, s == 1 ? "LONG" : s == -1 ? "SHORT" : "inside, no trade");
            if (s == 0) return d;
            d.Action = VoltaAction.Enter; d.Side = s;
            d.StopTicks = Math.Max((int)Math.Round(StopShare * forecast * firstOpen / Tick), MinStopTicks);   // half to even, like Python
            d.TargetTicks = (int)Math.Round(TargetR * d.StopTicks);
            d.Note += string.Format(CultureInfo.InvariantCulture, " | trade {0} of max {1}: stop {2} ticks ({3:F2} pts), target {4} ticks",
                                    entries + 1, MaxTrades, d.StopTicks, d.StopTicks * Tick, d.TargetTicks);
            return d;
        }

        private string WhyNot(string block)
        {
            if (!string.IsNullOrEmpty(block)) return block;
            if (pending) return "the last entry order is still unresolved";
            if (!IsFullSession(Day)) return "holiday or shortened session (Volta does not trade these)";
            if (firstOpen <= 0) return "the 08:30 bar is missing, so today's open is unknown";
            if (history.Count < Lookback) return "only " + history.Count + " full sessions loaded, need " + Lookback + " (load more days)";
            if ((Day - historyDates[historyDates.Count - 1]).TotalDays > 6 || (Day - historyDates[0]).TotalDays > 40)
                return "old gap in the chart data: the last 14 sessions are not the last 14 trading days";
            if (forecast <= 0) return "no valid range forecast for " + Iso(Day);
            return "";
        }

        private void StartDay(DateTime date)
        {
            // store the day that ended if it was a session; missing minutes carry the last close (as Volta does)
            if (close != null && bars >= MinBarsForHistory && (firstOpen > 0 || anyDayBefore))
            {
                double last = double.NaN;
                for (int k = 1; k <= SessionMinutes && double.IsNaN(last); k++) last = close[k];
                double o = firstOpen > 0 ? firstOpen : last;
                double[] dist = new double[SessionMinutes + 1];
                for (int k = 1; k <= SessionMinutes; k++) { if (!double.IsNaN(close[k])) last = close[k]; dist[k] = Math.Abs(last / o - 1.0); }
                history.Add(dist); historyDates.Add(Day);
                if (history.Count > Lookback) { history.RemoveAt(0); historyDates.RemoveAt(0); }
            }
            anyDayBefore = close != null;
            Day = date; close = new double[SessionMinutes + 1];
            for (int k = 0; k <= SessionMinutes; k++) close[k] = double.NaN;
            bars = 0; firstOpen = 0; entries = 0; stopForDay = false; forecast = 0;
            ApplySaved();
        }

        /// <summary>Accepts the forecast only for the current day and only if plausible. Returns "" or the reason for refusing.</summary>
        public string SetForecast(DateTime forDay, double value)
        {
            if (forDay.Date != Day) return "forecast is for " + Iso(forDay) + ", today is " + Iso(Day);
            if (double.IsNaN(value) || value < MinForecast || value > MaxForecast)
                return "forecast " + value.ToString(CultureInfo.InvariantCulture) + " is not plausible";
            forecast = value; return "";
        }

        /// <summary>Reads knowledge/sim_inputs.json. Returns "" or the reason for refusing.</summary>
        public string ReadForecast(string json)
        {
            Match s = Regex.Match(json ?? "", "\"session\"\\s*:\\s*\"(\\d{4}-\\d{2}-\\d{2})\"");
            Match f = Regex.Match(json ?? "", "\"fc_frac\"\\s*:\\s*([0-9.eE+-]+)\\s*[,}]");
            Match h = Regex.Match(json ?? "", "\"stop_share_of_range\"\\s*:\\s*([0-9.eE+-]+)\\s*[,}]");
            DateTime day; double v, share;
            if (!s.Success || !f.Success || !h.Success
                || !DateTime.TryParseExact(s.Groups[1].Value, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out day)
                || !double.TryParse(f.Groups[1].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out v)
                || !double.TryParse(h.Groups[1].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out share))
                return "forecast file not understood";
            if (Math.Abs(share - StopShare) > 1e-9) return "the file's stop share is not " + StopShare.ToString(CultureInfo.InvariantCulture);
            return SetForecast(day, v);
        }

        // ---- orders and fills ------------------------------------------------------------------------------------------

        /// <summary>Call BEFORE sending the entry order: from here on no second entry is possible until it is resolved.</summary>
        public void EntrySent(DateTime ct, VoltaDecision d)
        {
            pending = true; entries++; side = d.Side; stopTicks = d.StopTicks; entryDay = ct.Date;
            openQty = 0; closedQty = 0; entrySum = 0; exitSum = 0;
        }

        /// <summary>The entry order was rejected, cancelled or ignored without a fill. The attempt still counts for the day.</summary>
        public void EntryFailed() { if (openQty == 0) pending = false; }

        /// <summary>Returns the finished trade when this fill closes it, otherwise null.</summary>
        public VoltaTrade Fill(bool isEntry, double price, int qty, DateTime ct)
        {
            if (isEntry)
            {
                if (openQty == 0 && closedQty == 0) entryTime = ct;
                pending = false; openQty += qty; entrySum += price * qty; return null;
            }
            if (openQty == 0) return null;                              // not our trade
            openQty -= qty; closedQty += qty; exitSum += price * qty;
            if (openQty > 0) return null;
            VoltaTrade t = new VoltaTrade();
            t.EntryTime = entryTime; t.ExitTime = ct; t.Side = side; t.Contracts = closedQty; t.StopTicks = stopTicks;
            t.Entry = entrySum / closedQty; t.Exit = exitSum / closedQty;
            t.GrossPoints = (t.Exit - t.Entry) * side;
            t.NetR = (t.GrossPoints - CommissionPoints) / (stopTicks * Tick);
            openQty = 0; closedQty = 0; entrySum = 0; exitSum = 0;
            if (OnlyAfterLoss && t.GrossPoints - CommissionPoints > 0 && entryDay == Day) stopForDay = true;   // F10: a winner ends the day
            return t;
        }

        // ---- restart in the middle of the day --------------------------------------------------------------------------

        public string SaveState() { return Iso(Day) + ";" + entries + ";" + (stopForDay ? 1 : 0) + ";" + (Busy ? 1 : 0); }

        /// <summary>Text written by SaveState before a restart. Only counts if it is from the current day.</summary>
        public void RestoreState(string text) { savedState = text; ApplySaved(); }

        private void ApplySaved()
        {
            if (string.IsNullOrEmpty(savedState)) return;
            string[] p = savedState.Trim().Split(';'); int n;
            if (p.Length != 4 || p[0] != Iso(Day) || !int.TryParse(p[1], out n)) return;
            entries = Math.Max(entries, n);
            if (p[2] == "1" || p[3] == "1") stopForDay = true;          // a trade was open at the restart: its result is unknown
            savedState = null;
        }

        // ---- guards that need no market data ---------------------------------------------------------------------------

        /// <summary>Only NinjaTrader's own simulation accounts: Sim101 (Sim102 ...) and Playback101. Exact spelling.</summary>
        public static bool IsSimAccount(string name) { return name != null && Regex.IsMatch(name, "\\A(Sim[0-9]{3}|Playback101)\\z"); }

        public static bool IsPlayback(string name) { return name == "Playback101"; }

        /// <summary>From the Monday of the expiry week on, the old contract is not the market Volta follows.</summary>
        public static bool ContractTooOld(DateTime expiryMonth, DateTime day)
        {
            DateTime first = new DateTime(expiryMonth.Year, expiryMonth.Month, 1);
            DateTime thirdFriday = first.AddDays(((int)DayOfWeek.Friday - (int)first.DayOfWeek + 7) % 7 + 14);
            return day.Date >= thirdFriday.AddDays(-4);
        }

        /// <summary>False on weekends, US holidays and the half days on which index futures stop at noon Chicago.</summary>
        public static bool IsFullSession(DateTime day)
        {
            DateTime d = day.Date; int y = d.Year;
            if (d.DayOfWeek == DayOfWeek.Saturday || d.DayOfWeek == DayOfWeek.Sunday) return false;
            DateTime thanksgiving = Nth(y, 11, DayOfWeek.Thursday, 4), lastMay = new DateTime(y, 5, 31);
            while (lastMay.DayOfWeek != DayOfWeek.Monday) lastMay = lastMay.AddDays(-1);
            if (d == Nth(y, 1, DayOfWeek.Monday, 3) || d == Nth(y, 2, DayOfWeek.Monday, 3) || d == lastMay
                || d == Nth(y, 9, DayOfWeek.Monday, 1) || d == thanksgiving || d == thanksgiving.AddDays(1) || d == Easter(y).AddDays(-2)) return false;
            if (d == Observed(new DateTime(y, 6, 19)) || d == Observed(new DateTime(y, 7, 4)) || d == Observed(new DateTime(y, 12, 25))) return false;
            if (d.Month == 1 && (d.Day == 1 || (d.Day == 2 && d.DayOfWeek == DayOfWeek.Monday))) return false;
            if (d.Month == 7 && d.Day == 3) return false;               // half day before Independence Day
            if (d.Month == 12 && d.Day == 24) return false;             // half day before Christmas
            return true;
        }

        private static DateTime Nth(int y, int month, DayOfWeek w, int n)
        {
            DateTime f = new DateTime(y, month, 1); return f.AddDays(((int)w - (int)f.DayOfWeek + 7) % 7 + 7 * (n - 1));
        }

        private static DateTime Observed(DateTime d)
        {
            return d.DayOfWeek == DayOfWeek.Saturday ? d.AddDays(-1) : d.DayOfWeek == DayOfWeek.Sunday ? d.AddDays(1) : d;
        }

        private static DateTime Easter(int y)
        {
            int a = y % 19, b = y / 100, c = y % 100, d = b / 4, e = b % 4, f = (b + 8) / 25, g = (b - f + 1) / 3;
            int h = (19 * a + b - d - g + 15) % 30, i = c / 4, k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = (a + 11 * h + 22 * l) / 451;
            int q = h + l - 7 * m + 114; return new DateTime(y, q / 31, q % 31 + 1);
        }

        private static string Iso(DateTime d) { return d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture); }
        private static string Stamp(DateTime d) { return d.ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture) + " CT"; }
    }
}
// <<< PURE

namespace NinjaTrader.NinjaScript.Strategies
{
    public class VoltaBandBreakout : Strategy
    {
        private const int Contracts = 1;                 // hard cap: 1 MNQ
        private const int MaxBarAgeSeconds = 20;         // an entry signal older than this is not traded (reconnect, wrong PC clock)
        private const string InputsUrl = "https://raw.githubusercontent.com/vannaflow1/nasdaq-bot/main/knowledge/sim_inputs.json";
        private const string LongName = "VoltaLong", ShortName = "VoltaShort";

        private static readonly HashSet<string> Running = new HashSet<string>();   // one Volta strategy per account
        private string claimed;

        private VoltaExecution.VoltaEngine engine;
        private TimeZoneInfo chicago;
        private DateTime lastFetch = DateTime.MinValue;
        private DateTime fetchDay = DateTime.MinValue;
        private bool exitSent, orphanReported;

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Description = "Volta noise-band breakout (F10 / F13). Simulation accounts only.";
                Name = "VoltaBandBreakout";
                Calculate = Calculate.OnBarClose;
                EntriesPerDirection = 1;
                EntryHandling = EntryHandling.AllEntries;
                IsExitOnSessionCloseStrategy = true;
                ExitOnSessionCloseSeconds = 30;
                BarsRequiredToTrade = 20;
                StartBehavior = StartBehavior.WaitUntilFlat;
                StopTargetHandling = StopTargetHandling.PerEntryExecution;
                RealtimeErrorHandling = RealtimeErrorHandling.StopCancelClose;
                // The default (Recalculate) restarts the strategy after a longer disconnect: it would cancel the working stop and
                // forget the open trade. KeepRunning keeps both; late bars are refused by the age check below.
                ConnectionLossHandling = ConnectionLossHandling.KeepRunning;

                Variant = VoltaExecution.VoltaVariant.F10;
                ManualForecast = 0.0;
                TestOnHistory = false;
            }
            else if (State == State.DataLoaded)
            {
                chicago = FindChicago();
                engine = new VoltaExecution.VoltaEngine(Variant, TickSize);
            }
            else if (State == State.Realtime)
            {
                try { if (File.Exists(StatePath())) engine.RestoreState(File.ReadAllText(StatePath())); }
                catch (Exception e) { Say("Volta: saved day state not readable: " + e.Message); }
                string why = SetupProblem();
                Say(why == "" ? "Volta " + Variant + " is ready on " + Account.Name + ", 1 MNQ, " + engine.HistorySessions + " past sessions loaded."
                                : "Volta will NOT trade: " + why);
                if (why != "") Log("Volta will NOT trade: " + why, LogLevel.Alert);
            }
            else if (State == State.Terminated)
            {
                if (claimed != null) lock (Running) { Running.Remove(claimed); claimed = null; }
            }
        }

        private static TimeZoneInfo FindChicago()
        {
            try { return TimeZoneInfo.FindSystemTimeZoneById("Central Standard Time"); }      // Windows name, includes summer time
            catch (Exception) { return TimeZoneInfo.FindSystemTimeZoneById("America/Chicago"); }
        }

        // NinjaTrader stamps a bar with its CLOSE time in the time zone chosen in its own options, not in exchange time.
        private DateTime ToChicago(DateTime t)
        {
            return TimeZoneInfo.ConvertTime(DateTime.SpecifyKind(t, DateTimeKind.Unspecified), NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo, chicago);
        }

        private DateTime ToUtc(DateTime t)
        {
            return TimeZoneInfo.ConvertTimeToUtc(DateTime.SpecifyKind(t, DateTimeKind.Unspecified), NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo);
        }

        protected virtual DateTime UtcNow() { return DateTime.UtcNow; }

        protected override void OnBarUpdate()
        {
            if (BarsInProgress != 0 || engine == null) return;
            if (BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 1) return;   // reported at start

            DateTime ct = ToChicago(Time[0]);
            bool live = State == State.Realtime || TestOnHistory;
            bool inPosition = Position.MarketPosition != MarketPosition.Flat;
            int m = VoltaExecution.VoltaEngine.Minute(ct);
            string block = "";
            if (live && VoltaExecution.VoltaEngine.IsCheck(m, engine.EveryMinutes)) block = BlockReason();

            // the engine must know today's date before a forecast can be accepted: on the first bar of a day it is loaded one bar later
            if (live && ct.Date == engine.Day) LoadForecast(ct, m);
            VoltaExecution.VoltaDecision d = engine.OnBar(ct, Open[0], Close[0], inPosition, live, block);
            if (d.Note != "" && !(d.Action == VoltaExecution.VoltaAction.Flatten && exitSent)) Say("Volta " + d.Note);

            if (d.Action == VoltaExecution.VoltaAction.Flatten) SendTimeExit();
            else if (d.Action == VoltaExecution.VoltaAction.Enter) SendEntry(ct, d);
        }

        private void SendEntry(DateTime ct, VoltaExecution.VoltaDecision d)
        {
            string name = d.Side == 1 ? LongName : ShortName;
            engine.EntrySent(ct, d); exitSent = false;
            SaveDay();                                                   // before the order: a crash now can never double it
            SetStopLoss(name, CalculationMode.Ticks, d.StopTicks, false);
            SetProfitTarget(name, CalculationMode.Ticks, d.TargetTicks);
            Order o = d.Side == 1 ? EnterLong(Contracts, name) : EnterShort(Contracts, name);
            if (o == null) { engine.EntryFailed(); SaveDay(); Say("Volta: NinjaTrader ignored the entry order - trade missed."); }
        }

        private void SendTimeExit()
        {
            if (exitSent) return;                                        // one exit order only; a second one could open the other side
            exitSent = true;
            if (Position.MarketPosition == MarketPosition.Long) ExitLong("VoltaTimeExit", LongName);
            else if (Position.MarketPosition == MarketPosition.Short) ExitShort("VoltaTimeExit", ShortName);
        }

        // "" = fine. Problems that do not go away by themselves during the day.
        private string SetupProblem()
        {
            if (Account == null || !VoltaExecution.VoltaEngine.IsSimAccount(Account.Name))
                return "account '" + (Account == null ? "none" : Account.Name) + "' is not a NinjaTrader simulation account (Sim101 or Playback101)";
            if (TestOnHistory) return "'Test on history' is on - it is only for the Strategy Analyzer";
            if (ManualForecast > 0 && !VoltaExecution.VoltaEngine.IsPlayback(Account.Name)) return "a manual forecast is set - set it to 0 (it is only for playback tests)";
            if (Instrument.MasterInstrument.Name != "MNQ") return "the chart shows " + Instrument.MasterInstrument.Name + ", it must be MNQ";
            if (BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 1) return "the chart must be a 1-minute chart";
            if (engine.Day != DateTime.MinValue && VoltaExecution.VoltaEngine.ContractTooOld(Instrument.Expiry, engine.Day)) return "this contract expires this week - switch the chart to the next contract";
            return "";
        }

        private string BlockReason()
        {
            if (State != State.Realtime) return "";                      // TestOnHistory: orders exist only inside the Strategy Analyzer
            string why = SetupProblem();
            if (why != "") return why;
            if (claimed == null)
                lock (Running) { if (Running.Add(Account.Name)) claimed = Account.Name; }
            if (claimed == null) return "another Volta strategy is already running on " + Account.Name + " (use one simulation account per variant)";
            if (!VoltaExecution.VoltaEngine.IsPlayback(Account.Name))
            {
                double age = (UtcNow() - ToUtc(Time[0])).TotalSeconds;
                if (Math.Abs(age) > MaxBarAgeSeconds) return "this bar is " + age.ToString("F0", CultureInfo.InvariantCulture) + " seconds old (reconnect, or the PC clock is wrong)";
            }
            if (Position.MarketPosition == MarketPosition.Flat && !engine.Busy && PositionAccount.MarketPosition != MarketPosition.Flat)
            {
                if (!orphanReported) Log("Volta: " + Account.Name + " holds a position this strategy does not manage and that may have NO STOP. Close it by hand.", LogLevel.Alert);
                orphanReported = true;
                return "the account holds a position that is not from this run - close it by hand";
            }
            return "";
        }

        // ---- the day's forecast ----------------------------------------------------------------------------------------

        private void LoadForecast(DateTime ct, int m)
        {
            if (engine.HasForecast || m > VoltaExecution.VoltaEngine.LastCheck) return;
            if (ManualForecast > 0) { engine.SetForecast(ct.Date, ManualForecast); return; }   // playback / Strategy Analyzer only (SetupProblem)
            if (State != State.Realtime) return;
            bool first = fetchDay != ct.Date;
            // retry every 5 minutes, but not in a check minute (a slow answer would delay the order), unless it was never tried today
            if (!first && ((ct - lastFetch).TotalMinutes < 5 || VoltaExecution.VoltaEngine.IsCheck(m, engine.EveryMinutes))) return;
            fetchDay = ct.Date; lastFetch = ct;
            string why;
            try { why = engine.ReadForecast(DownloadInputs()); }
            catch (Exception e) { why = "download failed (" + e.Message + ")"; }
            Say(why == "" ? "Volta: forecast for today loaded." : "Volta: " + why + " - no trades until this is solved.");
        }

        protected virtual string DownloadInputs()
        {
            ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12;
            HttpWebRequest r = (HttpWebRequest)WebRequest.Create(InputsUrl + "?t=" + DateTime.UtcNow.Ticks);
            r.Timeout = 8000; r.ReadWriteTimeout = 8000;
            using (WebResponse a = r.GetResponse())
            using (StreamReader s = new StreamReader(a.GetResponseStream())) return s.ReadToEnd();
        }

        // ---- what really happened to the orders ------------------------------------------------------------------------

        protected override void OnOrderUpdate(Order order, double limitPrice, double stopPrice, int quantity, int filled, double averageFillPrice,
                                              OrderState orderState, DateTime time, ErrorCode error, string comment)
        {
            if (order == null || (orderState != OrderState.Rejected && orderState != OrderState.Cancelled)) return;
            if ((order.Name == LongName || order.Name == ShortName) && filled == 0) { engine.EntryFailed(); SaveDay(); Say("Volta: entry order " + orderState + " " + comment); }
            else if (order.Name == "VoltaTimeExit") exitSent = false;    // try again on the next bar
        }

        protected override void OnExecutionUpdate(Execution execution, string executionId, double price, int quantity,
                                                  MarketPosition marketPosition, string orderId, DateTime time)
        {
            // stop, target and session-close orders have names in NinjaTrader's language: everything that is not our entry is an exit
            bool isEntry = execution.Name == LongName || execution.Name == ShortName;
            VoltaExecution.VoltaTrade t = engine.Fill(isEntry, price, quantity, ToChicago(time));
            if (State == State.Realtime) SaveDay();
            if (t != null) LogTrade(t);
        }

        // ---- files in Documents\NinjaTrader 8 --------------------------------------------------------------------------

        // Output window and, in real time, a file: shows later that the script was running on days without a trade.
        private void Say(string text)
        {
            Print(text);
            if (State != State.Realtime) return;
            try { File.AppendAllText(Path.Combine(NinjaTrader.Core.Globals.UserDataDir, "volta_sim_log_" + Variant + ".txt"),
                                     DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture) + "  " + (Account == null ? "none" : Account.Name) + "  " + text + "\r\n"); }
            catch (Exception e) { Print("Volta: log file: " + e.Message); }
        }

        private string StatePath() { return Path.Combine(NinjaTrader.Core.Globals.UserDataDir, "volta_state_" + (Account == null ? "none" : Account.Name) + "_" + Variant + ".txt"); }

        private void SaveDay()
        {
            if (State != State.Realtime) return;
            try { File.WriteAllText(StatePath(), engine.SaveState()); }
            catch (Exception e) { Say("Volta: day state not saved: " + e.Message); }
        }

        private void LogTrade(VoltaExecution.VoltaTrade t)
        {
            string line = string.Format(CultureInfo.InvariantCulture, "{0:yyyy-MM-dd},{1},{2},{0:HH:mm:ss},{3:HH:mm:ss},{4},{5},{6:F2},{7:F2},{8},{9:F2},{10:F4}",
                t.EntryTime, State == State.Realtime ? Account.Name : "history", Variant, t.ExitTime, t.Side == 1 ? "LONG" : "SHORT", t.Contracts,
                t.Entry, t.Exit, t.StopTicks, t.GrossPoints, t.NetR);
            Say("Volta trade closed: " + line);
            try
            {
                string path = Path.Combine(NinjaTrader.Core.Globals.UserDataDir, "volta_sim_trades.csv");
                if (!File.Exists(path)) File.AppendAllText(path, "session,account,variant,entry_time_ct,exit_time_ct,side,contracts,entry,exit,stop_ticks,points_gross,R_after_costs\r\n");
                File.AppendAllText(path, line + "\r\n");
            }
            catch (Exception e) { Say("Volta: trade log failed: " + e.Message); }
        }

        #region Settings
        [NinjaScriptProperty]
        [Display(Name = "Variant", Description = "F10 or F13, exactly as frozen in Volta", Order = 1, GroupName = "Volta")]
        public VoltaExecution.VoltaVariant Variant { get; set; }

        [NinjaScriptProperty]
        [Range(0.0, 0.06)]
        [Display(Name = "Manual forecast (tests only)", Description = "Keep 0. Only accepted on Playback101 and in the Strategy Analyzer.", Order = 2, GroupName = "Volta")]
        public double ManualForecast { get; set; }

        [NinjaScriptProperty]
        [Display(Name = "Test on history (tests only)", Description = "Keep off. With this on it never trades in real time.", Order = 3, GroupName = "Volta")]
        public bool TestOnHistory { get; set; }
        #endregion
    }
}
