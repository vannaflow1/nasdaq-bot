// Hand-written stand-ins for the part of the NinjaTrader 8 API that VoltaBandBreakout.cs uses, plus a tiny order simulator.
// NOT NinjaTrader code. "doc" = signature checked on 25 Dec 2026 in NinjaTrader's online help; "memory" = written from
// knowledge of the documented API and only confirmed by a real compile inside NinjaTrader.
using System;
using System.Collections.Generic;

namespace NinjaTrader.Gui { public static class StubGui { } }
namespace NinjaTrader.Gui.Tools { public static class StubTools { } }
namespace NinjaTrader.Core.FloatingPoint { public static class StubFloat { } }

namespace NinjaTrader.Core
{
    public class GeneralOptions { public TimeZoneInfo TimeZoneInfo { get; set; } }                 // memory (name confirmed in NT forum)
    public static class Globals                                                                  // memory
    {
        public static GeneralOptions GeneralOptions = new GeneralOptions();
        public static string UserDataDir = "";
    }
}

namespace NinjaTrader.Cbi
{
    public enum MarketPosition { Long, Short, Flat }                                               // doc
    public enum OrderState { Accepted, Cancelled, Filled, Rejected, Submitted, Working }            // memory (subset)
    public enum ErrorCode { NoError, OrderRejected }                                               // memory (subset)
    public enum LogLevel { Alert, Error, Information, Warning }                                    // memory
    public class MasterInstrument { public string Name { get; set; } }                             // doc
    public class Instrument { public MasterInstrument MasterInstrument { get; set; } public DateTime Expiry { get; set; } }   // doc
    public class Account { public string Name { get; set; } }                                      // doc
    public class Position { public MarketPosition MarketPosition { get; set; } public int Quantity { get; set; } }            // doc
    public class Order { public string Name { get; set; } }                                        // doc
    public class Execution { public string Name { get; set; } }                                    // doc
}

namespace NinjaTrader.Data
{
    public enum BarsPeriodType { Tick, Volume, Range, Second, Minute, Day }                        // memory (subset)
    public class BarsPeriod { public BarsPeriodType BarsPeriodType { get; set; } public int Value { get; set; } }             // doc
    public interface ISeries<T> { T this[int barsAgo] { get; } }                                   // doc
}

namespace NinjaTrader.NinjaScript
{
    public enum State { SetDefaults, Configure, Active, DataLoaded, Historical, Transition, Realtime, Terminated }            // doc
    public enum Calculate { OnBarClose, OnEachTick, OnPriceChange }                                // doc
    public enum EntryHandling { AllEntries, UniqueEntries }                                        // doc
    public enum StartBehavior { WaitUntilFlat, ImmediatelySubmit }                                 // doc (subset)
    public enum StopTargetHandling { ByStrategyPosition, PerEntryExecution }                       // memory
    public enum RealtimeErrorHandling { IgnoreAllErrors, StopCancelClose, StopCancelCloseIgnoreRejects }                       // memory
    public enum ConnectionLossHandling { KeepRunning, Recalculate, StopStrategy }                  // doc
    public enum CalculationMode { Currency, Percent, Price, Ticks }                                // doc (subset)
    [AttributeUsage(AttributeTargets.Property)] public class NinjaScriptPropertyAttribute : Attribute { }                     // memory
}

namespace NinjaTrader.NinjaScript.Strategies
{
    using NinjaTrader.Cbi;
    using NinjaTrader.Data;
    using NinjaTrader.NinjaScript;

    public class One<T> : ISeries<T> { public T V; public T this[int i] { get { if (i != 0) throw new Exception("only [0] is stubbed"); return V; } } }

    /// <summary>How the order simulator fills. Volta = the pessimistic rules of strategy_lab._run_trade.</summary>
    public class FillModel { public double EntrySlip = 1, StopSlip = 1; public bool TargetNeedsTickThrough = true, TargetOnEntryBar = false; }

    public abstract class Strategy
    {
        // --- the API the script sees ---
        public State State { get; private set; }
        public string Description { get; set; }
        public string Name { get; set; }
        public Calculate Calculate { get; set; }
        public int EntriesPerDirection { get; set; }
        public EntryHandling EntryHandling { get; set; }
        public bool IsExitOnSessionCloseStrategy { get; set; }
        public int ExitOnSessionCloseSeconds { get; set; }
        public int BarsRequiredToTrade { get; set; }
        public StartBehavior StartBehavior { get; set; }
        public StopTargetHandling StopTargetHandling { get; set; }
        public RealtimeErrorHandling RealtimeErrorHandling { get; set; }
        public ConnectionLossHandling ConnectionLossHandling { get; set; }
        public Account Account { get; set; }
        public Instrument Instrument { get; set; }
        public BarsPeriod BarsPeriod { get; set; }
        public Position Position { get; private set; }
        public Position PositionAccount { get; set; }                                              // doc
        public double TickSize { get; set; }
        public int BarsInProgress { get { return 0; } }
        public ISeries<DateTime> Time { get { return time; } }
        public ISeries<double> Open { get { return open; } }
        public ISeries<double> Close { get { return close; } }

        protected virtual void OnStateChange() { }                                                 // doc
        protected virtual void OnBarUpdate() { }                                                   // doc
        protected virtual void OnOrderUpdate(Order order, double limitPrice, double stopPrice, int quantity, int filled, double averageFillPrice,
                                             OrderState orderState, DateTime time, ErrorCode error, string comment) { }       // doc
        protected virtual void OnExecutionUpdate(Execution execution, string executionId, double price, int quantity,
                                                 MarketPosition marketPosition, string orderId, DateTime time) { }            // doc

        protected void Print(object value) { Output.Add(Convert.ToString(value)); }                // doc
        protected void Log(string message, LogLevel logLevel) { Alerts.Add(message); }             // memory
        protected void SetStopLoss(string fromEntrySignal, CalculationMode mode, double value, bool isSimulatedStop) { stopTicks = value; }   // doc
        protected void SetProfitTarget(string fromEntrySignal, CalculationMode mode, double value) { targetTicks = value; }                   // memory
        protected Order EnterLong(int quantity, string signalName) { return SendEntry(1, quantity, signalName); }                              // doc
        protected Order EnterShort(int quantity, string signalName) { return SendEntry(-1, quantity, signalName); }                            // doc
        protected Order ExitLong(string signalName, string fromEntrySignal) { return SendExit(1, signalName); }                                // memory
        protected Order ExitShort(string signalName, string fromEntrySignal) { return SendExit(-1, signalName); }                              // memory

        // --- the simulator the harness drives ---
        public readonly List<string> Output = new List<string>(), Alerts = new List<string>();
        public int OrdersSent, MaxQty, ExitOrders; public int HoldExitBars; public bool RejectNext, IgnoreNext;
        public FillModel Fills = new FillModel();
        private readonly One<DateTime> time = new One<DateTime>(); private readonly One<double> open = new One<double>(), close = new One<double>();
        private double stopTicks, targetTicks, stop, target; private int side, qty, waitingEntry, waitingQty; private string entryName, exitName; private bool entryBar;

        public void Go(State s) { State = s; if (s == State.SetDefaults) { Position = new Position { MarketPosition = MarketPosition.Flat }; PositionAccount = new Position { MarketPosition = MarketPosition.Flat }; } OnStateChange(); }

        private Order SendEntry(int s, int q, string name)
        {
            if (IgnoreNext) { IgnoreNext = false; return null; }
            if (side != 0 || waitingEntry != 0) throw new Exception("second entry while one is open: " + name);
            OrdersSent++; MaxQty = Math.Max(MaxQty, q); Order o = new Order { Name = name };
            if (RejectNext) { RejectNext = false; OnOrderUpdate(o, 0, 0, q, 0, 0, OrderState.Rejected, time.V, ErrorCode.OrderRejected, "stub reject"); return o; }
            waitingEntry = s; waitingQty = q; entryName = name; return o;
        }

        private Order SendExit(int s, string name) { if (side != s) throw new Exception("exit without a matching position"); if (exitName != null) throw new Exception("second exit order"); ExitOrders++; exitName = name; return new Order { Name = name }; }

        private void Filled(string name, double price, int newSide, DateTime t)
        {
            bool entry = newSide != 0; int q = entry ? waitingQty : qty; MarketPosition mp = (entry ? newSide : -side) == 1 ? MarketPosition.Long : MarketPosition.Short;
            side = newSide; qty = entry ? q : 0;
            Position.MarketPosition = PositionAccount.MarketPosition = side == 1 ? MarketPosition.Long : side == -1 ? MarketPosition.Short : MarketPosition.Flat;
            Position.Quantity = PositionAccount.Quantity = qty;
            OnExecutionUpdate(new Execution { Name = name }, "x", price, q, mp, "o", t);
        }

        /// <summary>One closed 1-minute bar; start = its open time, end = its close time, both in the platform's time zone.</summary>
        public void Feed(DateTime start, DateTime end, double o, double h, double l, double c)
        {
            entryBar = false;
            if (waitingEntry != 0)
            {
                int s = waitingEntry; waitingEntry = 0; double p = o + s * Fills.EntrySlip * TickSize; entryBar = true;
                stop = p - s * stopTicks * TickSize; target = p + s * targetTicks * TickSize; Filled(entryName, p, s, start);
            }
            if (exitName != null && side != 0 && HoldExitBars-- <= 0) { string n = exitName; exitName = null; Filled(n, o - side * TickSize, 0, start); }
            if (side != 0)
            {
                double need = Fills.TargetNeedsTickThrough ? TickSize : 0;
                if (side == 1 ? l <= stop : h >= stop) Filled("Stop-Loss (deutsch)", stop - side * Fills.StopSlip * TickSize, 0, end.AddSeconds(-1));
                else if ((!entryBar || Fills.TargetOnEntryBar) && (side == 1 ? h >= target + need : l <= target - need)) Filled("Gewinnziel (deutsch)", target, 0, end.AddSeconds(-1));
            }
            time.V = end; open.V = o; close.V = c; OnBarUpdate();
        }
    }
}
