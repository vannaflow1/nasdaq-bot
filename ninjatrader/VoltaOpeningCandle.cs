// VoltaOpeningCandle.cs - NinjaTrader 8 strategy: Volta's opening candle, SIMULATION ONLY, 1 MNQ, to measure real order costs.
//
// What it does: first 5 minutes in New York (09:30-09:35) up = buy, down = sell, at market at 09:35. The stop sits inside or at the far end of
// that candle, the target is a multiple of the REAL distance between fill and stop, everything else is closed at 16:00 New York. At most one
// trade a day. Days with a small overnight gap are skipped (the limit comes once a day from knowledge/payout/sim_inputs.json).
//
// Four settings, each with its own simulation account, so that none can touch another:
//   Half15R -> Sim111 (stop 50% of the candle, 15R)   Far5R -> Sim112 (far end, 5R)   Far3R -> Sim113 (far end, 3R)
//   Half5R  -> Sim114 (stop 50%, 5R: the aggressive evaluation, for comparison)
//
// Why it cannot trade real money: before every order the account must (1) be of NinjaTrader's own provider type "Simulator", (2) have exactly the
// name that belongs to the setting, (3) be the account the strategy was started on. The type is what counts, the name alone proves nothing.
// Layout: namespace VoltaOrb = every decision, plain C#, tested against payout/strategies.py. VoltaOpeningCandle = the part that talks to NinjaTrader.

#region Using declarations
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
#endregion

// >>> PURE (no NinjaTrader below this line)
namespace VoltaOrb
{
    using System;
    using System.Collections.Generic;
    using System.Globalization;
    using System.Text.RegularExpressions;

    public enum Setting { Half15R, Far5R, Far3R, Half5R }

    public sealed class Decision
    {
        public bool Enter, Flatten; public int Side; public double Stop, FirstTarget, Reference;
        public string Note = "", Reason = "";              // Reason: filled at the 09:35 decision when there is no trade
    }

    public sealed class Trade
    {
        public int Side, Contracts; public DateTime EntryTime, ExitTime; public double Entry, Exit, Stop, Target, Risk, GrossPoints, Mae, Mfe;
    }

    public sealed class Engine
    {
        public const int Minutes = 390, SignalMinute = 5, Lookback = 14, MinBars = 380, MaxInputAgeDays = 6, MinStopTicks = 4;
        public readonly Setting Setting; public readonly double StopShare, TargetR, Tick;
        private readonly List<double> ranges = new List<double>(); private readonly List<DateTime> dates = new List<DateTime>();
        private double lastClose, hi, lo, close; private int bars, lastMinute; private bool decided;
        private double skipBelow = double.NaN; private DateTime inputDay = DateTime.MinValue;
        private readonly HashSet<string> fillIds = new HashSet<string>(); private double entrySum, exitSum; private int openQty, closedQty; private Trade t;

        public DateTime Day { get; private set; }
        public double DayOpen { get; private set; }
        public double CandleHigh { get; private set; }
        public double CandleLow { get; private set; }
        public double CandleClose { get; private set; }
        public double Gap { get; private set; }            // |open - last close| / mean range of 14 sessions
        public double SkipBelow { get { return skipBelow; } }
        public double PreviousClose { get { return lastClose; } }
        public double LastClose { get { return close; } }
        public bool Traded { get; private set; }           // one attempt a day, whatever happens to it
        public int OpenQty { get { return openQty; } }
        public int Sessions { get { return ranges.Count; } }
        public Trade Current { get { return t; } }

        public Engine(Setting s, double tick)
        {
            Setting = s; Tick = tick; Day = DateTime.MinValue; Gap = double.NaN;
            StopShare = s == Setting.Half15R || s == Setting.Half5R ? 0.5 : 1.0; TargetR = s == Setting.Half15R ? 15 : s == Setting.Far3R ? 3 : 5;
        }

        public static string AccountFor(Setting s) { return s == Setting.Half15R ? "Sim111" : s == Setting.Far5R ? "Sim112" : s == Setting.Far3R ? "Sim113" : "Sim114"; }

        /// <summary>"" = this account may be used. The provider type decides; the name only keeps the four settings apart.</summary>
        public static string AccountProblem(Setting s, string name, string provider, string startedOn)
        {
            if (string.IsNullOrEmpty(name)) return "no account";
            if (provider != "Simulator") return "account '" + name + "' is not a NinjaTrader simulation account (its type is " + (string.IsNullOrEmpty(provider) ? "unknown" : provider) + ")";
            if (name != AccountFor(s)) return "setting " + s + " belongs on simulation account " + AccountFor(s) + ", not on " + name;
            if (startedOn != null && startedOn != name) return "the account changed from " + startedOn + " to " + name;
            return "";
        }

        public static int Minute(DateTime ny) { return ny.Hour * 60 + ny.Minute - 570; }     // minutes after 09:30

        public double Round(double p) { return Math.Round(p / Tick, MidpointRounding.AwayFromZero) * Tick; }

        /// <summary>One closed 1-minute bar in order. ny = its CLOSE time in New York.</summary>
        public Decision OnBar(DateTime ny, double o, double h, double l, double c, bool inPosition, bool live, string block)
        {
            Decision d = new Decision(); int m = Minute(ny);
            if (inPosition && (m >= Minutes || ny.Date != Day)) { d.Flatten = true; d.Note = Stamp(ny) + " time exit"; }
            if (m < 1 || m > Minutes || ny.DayOfWeek == DayOfWeek.Saturday || ny.DayOfWeek == DayOfWeek.Sunday) return d;
            if (ny.Date != Day) StartDay(ny.Date);
            if (m <= lastMinute) return d;                                                    // the same or an older bar again: never act on it
            if (m == 1) DayOpen = o;
            lastMinute = m; bars++; hi = Math.Max(hi, h); lo = Math.Min(lo, l); close = c;
            if (m < SignalMinute || decided) return d;
            decided = true; bool late = m != SignalMinute || bars != SignalMinute; CandleHigh = hi; CandleLow = lo; CandleClose = c;
            double mean = 0; foreach (double r in ranges) mean += r / Math.Max(ranges.Count, 1);
            Gap = ranges.Count == Lookback && mean > 0 && DayOpen > 0 ? Math.Abs(DayOpen - lastClose) / mean : double.NaN;
            if (!live) return d;
            string no = WhyNot(block, late);
            if (no == "" && Gap < skipBelow) no = "small gap (" + F(Gap, "F3") + " is below " + F(skipBelow, "F3") + ")";
            int side = Math.Sign(c - DayOpen); double stop = Round(side > 0 ? hi - StopShare * (hi - lo) : lo + StopShare * (hi - lo)), dist = side * (c - stop);
            if (no == "" && side == 0) no = "the candle closed where it opened";
            if (no == "" && dist < MinStopTicks * Tick - 1e-9) no = "the stop would be closer than " + MinStopTicks + " ticks";
            if (no != "") { d.Reason = no; d.Note = Stamp(ny) + " no trade: " + no; return d; }
            d.Enter = true; d.Side = side; d.Stop = stop; d.Reference = c; d.FirstTarget = Round(c + side * TargetR * dist);
            d.Note = Stamp(ny) + " candle " + F(DayOpen, "F2") + " -> " + F(c, "F2") + ", " + (side > 0 ? "BUY" : "SELL") + ", stop " + F(stop, "F2");
            return d;
        }

        private string WhyNot(string block, bool late)
        {
            if (!string.IsNullOrEmpty(block)) return block;
            if (Traded) return "today's one trade was already used";
            if (late || DayOpen <= 0) return "the first five minutes are not complete in the chart";
            if (!IsFullSession(Day)) return "holiday or shortened session";
            if (ranges.Count < Lookback) return "only " + ranges.Count + " full sessions loaded, need " + Lookback;
            if ((Day - dates[dates.Count - 1]).TotalDays > 6 || (Day - dates[0]).TotalDays > 40) return "hole in the chart data: the last 14 sessions are not the last 14 trading days";
            if (double.IsNaN(skipBelow)) return "no gap limit loaded";
            if (inputDay >= Day || (Day - inputDay).TotalDays > MaxInputAgeDays) return "the gap limit is from " + Iso(inputDay) + ", not from the last sessions";
            return "";
        }

        private void StartDay(DateTime date)
        {
            if (Day != DateTime.MinValue && bars >= MinBars && lastMinute == Minutes && IsFullSession(Day))
            {
                ranges.Add(hi - lo); dates.Add(Day);
                if (ranges.Count > Lookback) { ranges.RemoveAt(0); dates.RemoveAt(0); }
            }
            if (bars >= 30) lastClose = close;                                                // also after a half day, like the nightly paper test
            Day = date; DayOpen = 0; hi = double.MinValue; lo = double.MaxValue; close = 0; bars = 0; lastMinute = 0; decided = false; Traded = false; Gap = double.NaN; CandleHigh = CandleLow = CandleClose = 0;
        }

        /// <summary>Reads knowledge/payout/sim_inputs.json. Returns "" or the reason for refusing.</summary>
        public string ReadInputs(string json)
        {
            Match a = Regex.Match(json ?? "", "\"after_session\"\\s*:\\s*\"(\\d{4}-\\d{2}-\\d{2})\""), b = Regex.Match(json ?? "", "\"skip_gap_below\"\\s*:\\s*([0-9.]+)\\s*[,}]"); DateTime day; double v;
            if (!a.Success || !b.Success || !DateTime.TryParseExact(a.Groups[1].Value, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out day)
                || !double.TryParse(b.Groups[1].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out v)) return "gap limit file not understood";
            if (!(v > 0.005 && v < 1)) return "gap limit " + F(v, "F4") + " is not plausible";
            skipBelow = v; inputDay = day; return "";
        }

        // ---- orders and fills
        public void EntrySent(Decision d) { Traded = true; openQty = closedQty = 0; entrySum = exitSum = 0; fillIds.Clear(); t = new Trade { Side = d.Side, Stop = d.Stop, Target = d.FirstTarget }; }

        public bool KnownFill(string id) { return fillIds.Contains(id); }

        public void MarkTraded() { Traded = true; }

        /// <summary>Entry fill. Returns the target that fits the real average fill, or 0 if this fill was seen before.</summary>
        public double EntryFill(string id, double price, int qty, DateTime ny)
        {
            if (t == null || !fillIds.Add(id)) return 0;
            if (openQty == 0) t.EntryTime = ny;
            openQty += qty; entrySum += price * qty; t.Contracts = openQty; t.Entry = entrySum / openQty; t.Risk = t.Side * (t.Entry - t.Stop); t.Target = Round(t.Entry + t.Side * TargetR * t.Risk); return t.Target;
        }

        /// <summary>Exit fill. Returns the finished trade when nothing is open any more, otherwise null.</summary>
        public Trade ExitFill(string id, double price, int qty, DateTime ny)
        {
            if (t == null || openQty == 0 || !fillIds.Add(id)) return null;
            openQty -= qty; closedQty += qty; exitSum += price * qty; Seen(price);
            if (openQty > 0) return null;
            Trade x = t; x.Contracts = closedQty; x.Exit = exitSum / closedQty; x.ExitTime = ny; x.GrossPoints = x.Side * (x.Exit - x.Entry); return x;
        }

        /// <summary>A traded price while the position is open: worst and best moment of the trade.</summary>
        public void Seen(double price) { if (t == null || closedQty + openQty == 0) return; double g = t.Side * (price - t.Entry); t.Mae = Math.Min(t.Mae, g); t.Mfe = Math.Max(t.Mfe, g); }

        // ---- calendar
        public static bool ContractTooOld(DateTime expiryMonth, DateTime day)
        {
            DateTime f = new DateTime(expiryMonth.Year, expiryMonth.Month, 1), third = f.AddDays(((int)DayOfWeek.Friday - (int)f.DayOfWeek + 7) % 7 + 14); return day.Date >= third.AddDays(-4);
        }

        public static bool IsFullSession(DateTime day)
        {
            DateTime d = day.Date; int y = d.Year;
            if (d.DayOfWeek == DayOfWeek.Saturday || d.DayOfWeek == DayOfWeek.Sunday) return false;
            DateTime thanks = Nth(y, 11, DayOfWeek.Thursday, 4), may = new DateTime(y, 5, 31); while (may.DayOfWeek != DayOfWeek.Monday) may = may.AddDays(-1);
            if (d == Nth(y, 1, DayOfWeek.Monday, 3) || d == Nth(y, 2, DayOfWeek.Monday, 3) || d == may || d == Nth(y, 9, DayOfWeek.Monday, 1) || d == thanks || d == thanks.AddDays(1) || d == Easter(y).AddDays(-2)) return false;
            if (d == Observed(new DateTime(y, 6, 19)) || d == Observed(new DateTime(y, 7, 4)) || d == Observed(new DateTime(y, 12, 25))) return false;
            return !(d.Month == 1 && (d.Day == 1 || (d.Day == 2 && d.DayOfWeek == DayOfWeek.Monday))) && !(d.Month == 7 && d.Day == 3) && !(d.Month == 12 && d.Day == 24);
        }

        private static DateTime Nth(int y, int m, DayOfWeek w, int n) { DateTime f = new DateTime(y, m, 1); return f.AddDays(((int)w - (int)f.DayOfWeek + 7) % 7 + 7 * (n - 1)); }
        private static DateTime Observed(DateTime d) { return d.DayOfWeek == DayOfWeek.Saturday ? d.AddDays(-1) : d.DayOfWeek == DayOfWeek.Sunday ? d.AddDays(1) : d; }
        private static DateTime Easter(int y)
        {
            int a = y % 19, b = y / 100, c = y % 100, d = b / 4, e = b % 4, f = (b + 8) / 25, g = (b - f + 1) / 3, h = (19 * a + b - d - g + 15) % 30, i = c / 4, k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = (a + 11 * h + 22 * l) / 451, q = h + l - 7 * m + 114;
            return new DateTime(y, q / 31, q % 31 + 1);
        }

        public static string F(double x, string f) { return x.ToString(f, CultureInfo.InvariantCulture); }
        public static string Iso(DateTime d) { return d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture); }
        private static string Stamp(DateTime d) { return d.ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture) + " New York"; }
    }
}
// <<< PURE

namespace NinjaTrader.NinjaScript.Strategies
{
    public class VoltaOpeningCandle : Strategy
    {
        private const int Contracts = 1, MaxBarAgeSeconds = 10, StopDeadlineSeconds = 5;
        private const string InputsUrl = "https://raw.githubusercontent.com/vannaflow1/nasdaq-bot/main/knowledge/payout/sim_inputs.json", EntryName = "VoltaOpen", TimeExit = "VoltaTimeExit", Emergency = "VoltaEmergencyExit";
        private const string Header = "id,session,setting,account,status,reason,side,contracts,candle_open,candle_high,candle_low,candle_close,gap,skip_gap_below,bid_at_order,ask_at_order,first_price_0935,reference_close,sent_utc,entry_time_ny,entry,stop,target,exit_time_ny,exit,exit_reason,exit_reference,entry_slippage,exit_slippage,commission_usd,fees_usd,gross_points,risk_points,mae_points,mfe_points,order_updates,anomalies";
        private static readonly HashSet<string> Running = new HashSet<string>();

        private VoltaOrb.Engine engine; private TimeZoneInfo newYork; private string startedOn, claimed; private DateTime lastFetch = DateTime.MinValue;
        private Order stopOrder; private DateTime filledUtc, sentUtc; private bool exitSent; private int updates; private double bid, ask, firstPrice, reference, commission, fees; private DateTime firstPriceDay = DateTime.MinValue, orphanDay = DateTime.MinValue;
        private string anomalies = "", exitReason = "";

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Description = "Volta opening candle. Simulation accounts only, 1 MNQ, one trade a day."; Name = "VoltaOpeningCandle"; Calculate = Calculate.OnBarClose;
                EntriesPerDirection = 1; EntryHandling = EntryHandling.AllEntries; IsExitOnSessionCloseStrategy = true; ExitOnSessionCloseSeconds = 30; BarsRequiredToTrade = 0;
                StartBehavior = StartBehavior.WaitUntilFlat; StopTargetHandling = StopTargetHandling.PerEntryExecution; RealtimeErrorHandling = RealtimeErrorHandling.StopCancelClose; ConnectionLossHandling = ConnectionLossHandling.KeepRunning;
                Setting = VoltaOrb.Setting.Far5R;
            }
            else if (State == State.DataLoaded) { newYork = FindNewYork(); engine = new VoltaOrb.Engine(Setting, TickSize); }
            else if (State == State.Realtime)
            {
                startedOn = Account == null ? null : Account.Name; string why = SetupProblem();
                Say(why == "" ? "SIMULATION. Volta " + Setting + " is ready on " + Account.Name + " (type " + Account.Provider + "), 1 MNQ, " + engine.Sessions + " past sessions loaded." : "Volta will NOT trade: " + why);
                if (why != "") Log("Volta will NOT trade: " + why, LogLevel.Alert); else Orphan();
            }
            else if (State == State.Terminated)
            {
                if (engine != null && engine.OpenQty > 0) Say("STOPPED WITH AN OPEN TRADE. NinjaTrader cancels its stop. It is closed at the next start, or close it by hand now.");
                if (claimed != null) lock (Running) { Running.Remove(claimed); claimed = null; }
            }
        }

        private static TimeZoneInfo FindNewYork() { try { return TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time"); } catch (Exception) { return TimeZoneInfo.FindSystemTimeZoneById("America/New_York"); } }
        private DateTime ToNy(DateTime t) { return TimeZoneInfo.ConvertTime(DateTime.SpecifyKind(t, DateTimeKind.Unspecified), NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo, newYork); }
        private DateTime ToUtc(DateTime t) { return TimeZoneInfo.ConvertTimeToUtc(DateTime.SpecifyKind(t, DateTimeKind.Unspecified), NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo); }
        protected virtual DateTime UtcNow() { return DateTime.UtcNow; }

        // ---- decisions
        protected override void OnBarUpdate()
        {
            if (BarsInProgress != 0 || engine == null || BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 1) return;
            DateTime ny = ToNy(Time[0]); bool live = State == State.Realtime; int m = VoltaOrb.Engine.Minute(ny);
            if (live && m >= -30 && m < VoltaOrb.Engine.SignalMinute && engine.OpenQty == 0) LoadInputs(ny);
            VoltaOrb.Decision d = engine.OnBar(ny, Open[0], High[0], Low[0], Close[0], engine.OpenQty > 0, live, live && m == VoltaOrb.Engine.SignalMinute ? BlockReason(ny) : "");
            if (d.Note != "" && !(d.Flatten && exitSent)) Say(d.Note);
            if (d.Flatten) Exit(TimeExit);
            else if (d.Enter) Enter(d);
            else if (d.Reason != "") WriteDay(d.Reason);
        }

        private void Enter(VoltaOrb.Decision d)
        {
            string why = SetupProblem(); if (why != "") { WriteDay(why); return; }                  // once more, directly before the order
            engine.EntrySent(d); stopOrder = null; exitSent = false; updates = 0; anomalies = ""; exitReason = ""; commission = fees = 0; reference = d.Reference; bid = GetCurrentBid(); ask = GetCurrentAsk(); sentUtc = UtcNow();
            if (!SaveState("SENT")) { WriteDay("the state file cannot be written, so a restart could trade twice"); return; }
            SetStopLoss(EntryName, CalculationMode.Price, d.Stop, false); SetProfitTarget(EntryName, CalculationMode.Price, d.FirstTarget);
            Order o = d.Side > 0 ? EnterLong(Contracts, EntryName) : EnterShort(Contracts, EntryName);
            if (o == null) WriteDay("NinjaTrader ignored the entry order");
        }

        private void Exit(string name)
        {
            if (exitSent || Position.MarketPosition == MarketPosition.Flat) return;
            exitSent = true; exitReason = name == TimeExit ? "time" : "emergency";
            if (Position.MarketPosition == MarketPosition.Long) ExitLong(name, EntryName); else ExitShort(name, EntryName);
        }

        private string SetupProblem()
        {
            string why = VoltaOrb.Engine.AccountProblem(Setting, Account == null ? null : Account.Name, Account == null ? null : Account.Provider.ToString(), startedOn); if (why != "") return why;
            if (Instrument.MasterInstrument.Name != "MNQ") return "the chart shows " + Instrument.MasterInstrument.Name + ", it must be MNQ";
            if (BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 1) return "the chart must be a 1-minute chart";
            if (engine.Day != DateTime.MinValue && VoltaOrb.Engine.ContractTooOld(Instrument.Expiry, engine.Day)) return "this contract expires this week: open a chart of the next one";
            return "";
        }

        private string BlockReason(DateTime ny)
        {
            string why = SetupProblem(); if (why != "") return why;
            if (claimed == null) lock (Running) { if (Running.Add(Account.Name)) claimed = Account.Name; }
            if (claimed == null) return "another copy of this script already runs on " + Account.Name;
            double age = (UtcNow() - ToUtc(Time[0])).TotalSeconds; if (Math.Abs(age) > MaxBarAgeSeconds) return "this bar is " + VoltaOrb.Engine.F(age, "F0") + " seconds old (late data, or the PC clock is wrong)";
            if (UsedToday(ny.Date)) { engine.MarkTraded(); return "today's one trade was already used (before a restart)"; }
            if (PositionAccount.MarketPosition != MarketPosition.Flat) { Orphan(); return "the account still held an older position"; }
            return "";
        }

        /// <summary>A position on this dedicated, verified simulation account that this run did not open has no stop: close it.</summary>
        private void Orphan()
        {
            if (PositionAccount.MarketPosition == MarketPosition.Flat || engine.OpenQty > 0 || SetupProblem() != "" || orphanDay == UtcNow().Date) return;
            orphanDay = UtcNow().Date; string text = "found a position without a stop on " + Account.Name + " (left over from a restart) and closed it"; Say("EMERGENCY: " + text); Log("Volta " + text, LogLevel.Alert); Account.Flatten(new[] { Instrument });
        }

        // ---- every traded price: protection check, worst and best moment, first price after 09:35
        protected override void OnMarketData(MarketDataEventArgs e)
        {
            if (State != State.Realtime || engine == null || e.MarketDataType != MarketDataType.Last) return;
            DateTime ny = ToNy(e.Time); if (firstPriceDay != ny.Date && VoltaOrb.Engine.Minute(ny) == VoltaOrb.Engine.SignalMinute) { firstPriceDay = ny.Date; firstPrice = e.Price; }
            if (engine.OpenQty == 0) return;
            engine.Seen(e.Price);
            if (!exitSent && !Protected() && (UtcNow() - filledUtc).TotalSeconds > StopDeadlineSeconds) { Odd("no working stop after " + StopDeadlineSeconds + " s"); Log("Volta: the trade had no working stop and was closed.", LogLevel.Alert); Exit(Emergency); }
        }

        private bool Protected()
        {
            Order o = stopOrder; if (o == null) return false;
            return (o.OrderState == OrderState.Accepted || o.OrderState == OrderState.Working || o.OrderState == OrderState.TriggerPending || o.OrderState == OrderState.ChangePending || o.OrderState == OrderState.ChangeSubmitted || o.OrderState == OrderState.PartFilled)
                && o.Quantity >= engine.OpenQty && Math.Abs(o.StopPrice - engine.Current.Stop) < TickSize / 2;
        }

        protected override void OnOrderUpdate(Order order, double limitPrice, double stopPrice, int quantity, int filled, double averageFillPrice, OrderState orderState, DateTime time, ErrorCode error, string comment)
        {
            if (order == null || State != State.Realtime) return;
            updates++; if (order.IsStopMarket) stopOrder = order;
            Append("orders.csv", "written_utc,id,order,type,action,state,quantity,filled,limit,stop,average,platform_time_ny,error,comment", string.Join(",", new[] { Utc(UtcNow()), TradeId(engine.Day), Clean(order.Name), order.IsStopMarket ? "stop" : order.IsLimit ? "limit" : "market", order.OrderAction.ToString(), orderState.ToString(),
                quantity.ToString(CultureInfo.InvariantCulture), filled.ToString(CultureInfo.InvariantCulture), N(limitPrice), N(stopPrice), N(averageFillPrice), Ny(ToNy(time)), error.ToString(), Clean(comment) }));
            if (error != ErrorCode.NoError) Odd(order.Name + " " + error);
            if (orderState != OrderState.Rejected && orderState != OrderState.Cancelled) return;
            if (order.Name == EntryName) { if (filled == 0 && engine.OpenQty == 0) WriteDay("entry order " + orderState); }
            else if (order.Name == TimeExit || order.Name == Emergency) { exitSent = false; Odd("exit order " + orderState); }      // tried again on the next price or bar
        }

        protected override void OnExecutionUpdate(Execution execution, string executionId, double price, int quantity, MarketPosition marketPosition, string orderId, DateTime time)
        {
            if (State != State.Realtime) return;
            if (engine.KnownFill(executionId)) { Odd("the same fill twice"); return; }
            commission += execution.Commission; fees += execution.Fee;
            if (execution.Name == EntryName)
            {
                double target = engine.EntryFill(executionId, price, quantity, ToNy(time)); 
                filledUtc = UtcNow(); SaveState("OPEN"); if (engine.Current.Risk > 0) SetProfitTarget(EntryName, CalculationMode.Price, target); else Odd("filled beyond the stop"); return;
            }
            if (execution.Order != null && execution.Order.IsStopMarket) exitReason = "stop"; else if (execution.Order != null && execution.Order.IsLimit) exitReason = "target"; else if (exitReason == "") exitReason = "platform";
            VoltaOrb.Trade t = engine.ExitFill(executionId, price, quantity, ToNy(time)); if (t == null) return;
            WriteTrade(t); SaveState("DONE");
        }

        // ---- the gap limit, once a day from Volta's public repo
        private void LoadInputs(DateTime ny)
        {
            if ((ny - lastFetch).TotalMinutes < 5 && lastFetch.Date == ny.Date || VoltaOrb.Engine.Minute(ny) == VoltaOrb.Engine.SignalMinute - 1 && lastFetch.Date == ny.Date) return;
            lastFetch = ny; string why; try { why = engine.ReadInputs(DownloadInputs()); } catch (Exception e) { why = "download failed (" + e.Message + ")"; } if (why != "") Say("gap limit: " + why);
        }

        protected virtual string DownloadInputs()
        {
            ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12; HttpWebRequest r = (HttpWebRequest)WebRequest.Create(InputsUrl + "?t=" + DateTime.UtcNow.Ticks); r.Timeout = 8000; r.ReadWriteTimeout = 8000;
            using (WebResponse a = r.GetResponse()) using (StreamReader s = new StreamReader(a.GetResponseStream())) return s.ReadToEnd();
        }

        // ---- files in Documents\NinjaTrader 8\volta_orb
        private static string N(double x) { return double.IsNaN(x) ? "" : x.ToString("0.#####", CultureInfo.InvariantCulture); }
        private static string Ny(DateTime d) { return d.ToString("yyyy-MM-dd HH:mm:ss.fff", CultureInfo.InvariantCulture); }
        private static string Utc(DateTime d) { return d.ToString("yyyy-MM-ddTHH:mm:ss.fffZ", CultureInfo.InvariantCulture); }
        private static string Clean(string s) { return (s ?? "").Replace(',', ';').Replace('\r', ' ').Replace('\n', ' '); }
        private string TradeId(DateTime day) { return Setting + "-" + day.ToString("yyyyMMdd", CultureInfo.InvariantCulture); }
        private string Folder() { string d = Path.Combine(NinjaTrader.Core.Globals.UserDataDir, "volta_orb"); Directory.CreateDirectory(d); return d; }
        private string StatePath() { return Path.Combine(Folder(), "state_" + Setting + ".txt"); }
        private void Odd(string what) { anomalies += (anomalies == "" ? "" : " | ") + Clean(what); Say("ODD: " + what); }

        private void Append(string name, string header, string line)
        {
            string p = Path.Combine(Folder(), Path.GetFileNameWithoutExtension(name) + "_" + Setting + Path.GetExtension(name));
            for (int k = 0; k < 5; k++) try { if (!File.Exists(p)) File.AppendAllText(p, header + "\r\n"); File.AppendAllText(p, line + "\r\n"); return; } catch (IOException) { System.Threading.Thread.Sleep(20); }
            Print("Volta: could not write " + p + " (is it open in Excel?)  " + line);
        }

        private bool SaveState(string what) { try { File.WriteAllText(StatePath(), VoltaOrb.Engine.Iso(engine.Day) + ";" + what); return true; } catch (Exception e) { Say("state not saved: " + e.Message); return false; } }

        private bool UsedToday(DateTime day)
        {
            try
            {
                if (File.Exists(StatePath()) && File.ReadAllText(StatePath()).StartsWith(VoltaOrb.Engine.Iso(day) + ";")) return true;
                string p = Path.Combine(Folder(), "ledger_" + Setting + ".csv"); return File.Exists(p) && File.ReadAllLines(p).Any(x => x.StartsWith(TradeId(day) + ",") && x.Contains(",TRADE,"));
            }
            catch (Exception e) { Say("own files not readable, so no trade: " + e.Message); return true; }
        }

        private void Say(string text)
        {
            Print("Volta " + Setting + ": " + text); if (State == State.Historical) return;
            try { File.AppendAllText(Path.Combine(Folder(), "log_" + Setting + ".txt"), Utc(UtcNow()) + "  " + (Account == null ? "none" : Account.Name) + "  " + text + "\r\n"); } catch (Exception e) { Print("Volta: log file: " + e.Message); }
        }

        private void WriteDay(string reason) { Row("NO_TRADE", reason, null); Say("no trade today: " + reason); }
        private void WriteTrade(VoltaOrb.Trade t) { Row("TRADE", "", t); Say("trade closed (" + exitReason + "): " + VoltaOrb.Engine.F(t.GrossPoints, "F2") + " points before costs"); }

        private void Row(string status, string reason, VoltaOrb.Trade t)
        {
            bool first = firstPriceDay == engine.Day; double exitRef = t == null ? double.NaN : exitReason == "stop" ? t.Stop : exitReason == "target" ? t.Target : engine.LastClose;
            List<string> c = new List<string> { TradeId(engine.Day), VoltaOrb.Engine.Iso(engine.Day), Setting.ToString(), Account == null ? "none" : Clean(Account.Name), status, Clean(reason), t == null ? "" : t.Side > 0 ? "LONG" : "SHORT", t == null ? "0" : t.Contracts.ToString(CultureInfo.InvariantCulture),
                N(engine.DayOpen), N(engine.CandleHigh), N(engine.CandleLow), N(engine.CandleClose), N(engine.Gap), N(engine.SkipBelow) };
            if (t == null) c.AddRange(Enumerable.Repeat("", 23));
            else c.AddRange(new[] { N(bid), N(ask), first ? N(firstPrice) : "", N(reference), Utc(sentUtc), Ny(t.EntryTime), N(t.Entry), N(t.Stop), N(t.Target), Ny(t.ExitTime), N(t.Exit), exitReason, N(exitRef), first ? N(t.Side * (t.Entry - firstPrice)) : "", N(t.Side * (exitRef - t.Exit)),
                N(commission), N(fees), N(t.GrossPoints), N(t.Risk), N(t.Mae), N(t.Mfe), updates.ToString(CultureInfo.InvariantCulture), Clean(anomalies) });
            Append("ledger.csv", Header, string.Join(",", c));
        }

        [NinjaScriptProperty]
        [Display(Name = "Setting", Description = "Half15R on Sim111, Far5R on Sim112, Far3R on Sim113, Half5R on Sim114", Order = 1, GroupName = "Volta")]
        public VoltaOrb.Setting Setting { get; set; }
    }
}
