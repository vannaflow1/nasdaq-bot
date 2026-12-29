// Stand-ins for the part of NinjaTrader 8 that VoltaOpeningCandle.cs uses, with a small order simulator that can be told to misbehave.
// Names and signatures were compared with NinjaTrader.Core.dll 8.1.9 by compiling the script against the real file (29 Dec 2026).
using System;
using System.Collections.Generic;

namespace NinjaTrader.Core { public class GeneralOptions { public TimeZoneInfo TimeZoneInfo; } public static class Globals { public static GeneralOptions GeneralOptions = new GeneralOptions(); public static string UserDataDir = ""; } }

namespace NinjaTrader.Cbi
{
    public enum MarketPosition { Long, Short, Flat }
    public enum OrderState { Accepted, Cancelled, Filled, Initialized, PartFilled, CancelSubmitted, ChangeSubmitted, Submitted, TriggerPending, Rejected, Working, CancelPending, ChangePending }
    public enum OrderAction { Buy, BuyToCover, Sell, SellShort }
    public enum ErrorCode { NoError, OrderRejected }
    public enum LogLevel { Alert, Error, Information, Warning }
    public enum Provider { Gain, Hosted, Playback, Simulator }
    public class MasterInstrument { public string Name; }
    public class Instrument { public MasterInstrument MasterInstrument = new MasterInstrument(); public DateTime Expiry; }
    public class Account { public string Name; public Provider Provider; public int Flattened; public Action OnFlatten; public void Flatten(ICollection<Instrument> i) { Flattened++; if (OnFlatten != null) OnFlatten(); } }
    public class Position { public MarketPosition MarketPosition = MarketPosition.Flat; public int Quantity; }
    public class Order { public string Name; public bool IsStopMarket, IsLimit; public OrderAction OrderAction; public OrderState OrderState; public int Quantity; public double StopPrice, LimitPrice; }
    public class Execution { public string Name; public Order Order; public double Commission, Fee; }
}
namespace NinjaTrader.Data
{
    public enum BarsPeriodType { Tick, Minute, Day } public class BarsPeriod { public BarsPeriodType BarsPeriodType = BarsPeriodType.Minute; public int Value = 1; }
    public enum MarketDataType { Ask, Bid, Last } public class MarketDataEventArgs { public MarketDataType MarketDataType = MarketDataType.Last; public double Price; public DateTime Time; }
    public class One<T> { public T V; public T this[int i] { get { if (i != 0) throw new Exception("only [0]"); return V; } } }
}
namespace NinjaTrader.NinjaScript
{
    public enum State { SetDefaults, Configure, DataLoaded, Historical, Transition, Realtime, Terminated } public enum Calculate { OnBarClose } public enum EntryHandling { AllEntries } public enum StartBehavior { WaitUntilFlat }
    public enum StopTargetHandling { PerEntryExecution } public enum RealtimeErrorHandling { StopCancelClose } public enum ConnectionLossHandling { KeepRunning } public enum CalculationMode { Price, Ticks }
    [AttributeUsage(AttributeTargets.Property)] public class NinjaScriptPropertyAttribute : Attribute { }
}
namespace NinjaTrader.NinjaScript.Strategies
{
    using NinjaTrader.Cbi; using NinjaTrader.Data; using NinjaTrader.NinjaScript;

    public abstract class Strategy
    {
        public State State; public string Description, Name; public Calculate Calculate; public int EntriesPerDirection, ExitOnSessionCloseSeconds, BarsRequiredToTrade; public EntryHandling EntryHandling; public bool IsExitOnSessionCloseStrategy; public StartBehavior StartBehavior;
        public StopTargetHandling StopTargetHandling; public RealtimeErrorHandling RealtimeErrorHandling; public ConnectionLossHandling ConnectionLossHandling; public Account Account; public Instrument Instrument = new Instrument(); public BarsPeriod BarsPeriod = new BarsPeriod();
        public Position Position = new Position(), PositionAccount = new Position(); public double TickSize = 0.25; public int BarsInProgress { get { return 0; } }
        public One<DateTime> Time = new One<DateTime>(); public One<double> Open = new One<double>(), High = new One<double>(), Low = new One<double>(), Close = new One<double>();
        protected virtual void OnStateChange() { } protected virtual void OnBarUpdate() { } protected virtual void OnMarketData(MarketDataEventArgs e) { }
        protected virtual void OnOrderUpdate(Order order, double limitPrice, double stopPrice, int quantity, int filled, double averageFillPrice, OrderState orderState, DateTime time, ErrorCode error, string comment) { }
        protected virtual void OnExecutionUpdate(Execution execution, string executionId, double price, int quantity, MarketPosition marketPosition, string orderId, DateTime time) { }
        protected void Print(object o) { Output.Add(Convert.ToString(o)); } protected void Log(string m, LogLevel l) { Alerts.Add(m); } protected double GetCurrentBid() { return last - 0.25; } protected double GetCurrentAsk() { return last; }

        // --- simulator
        public readonly List<string> Output = new List<string>(), Alerts = new List<string>(); public int Entries, MaxQty, Exits; public double Slip; public int DelayTicks;
        public bool RejectEntry, IgnoreEntry, NoStop, WrongStop, FillTwice, RejectExit; public double SentStop, SentTarget; private double last; private int side, wait, waitTicks, n; private bool wantExit; private Order stop, target, entry, exit; private DateTime now;
        public void Go(State s) { State = s; if (s == State.Historical && Account.OnFlatten == null) Account.OnFlatten = () => { PositionAccount.MarketPosition = MarketPosition.Flat; }; OnStateChange(); }
        protected void SetStopLoss(string e, CalculationMode m, double v, bool sim) { SentStop = v; } protected void SetProfitTarget(string e, CalculationMode m, double v) { SentTarget = v; if (target != null) target.LimitPrice = v; }
        protected Order EnterLong(int q, string s) { return Send(1, q, s); } protected Order EnterShort(int q, string s) { return Send(-1, q, s); } protected Order ExitLong(string s, string e) { return SendExit(1, s); } protected Order ExitShort(string s, string e) { return SendExit(-1, s); }
        private void Tell(Order o, OrderState s, ErrorCode e) { o.OrderState = s; OnOrderUpdate(o, o.LimitPrice, o.StopPrice, o.Quantity, s == OrderState.Filled ? o.Quantity : 0, s == OrderState.Filled ? last : 0, s, now, e, ""); }
        private Order Send(int s, int q, string name)
        {
            if (IgnoreEntry) return null; if (side != 0 || wait != 0) throw new Exception("second entry"); Entries++; MaxQty = Math.Max(MaxQty, q); entry = new Order { Name = name, Quantity = q, OrderAction = s > 0 ? OrderAction.Buy : OrderAction.SellShort };
            Tell(entry, OrderState.Submitted, ErrorCode.NoError); if (RejectEntry) { Tell(entry, OrderState.Rejected, ErrorCode.OrderRejected); return entry; } wait = s; waitTicks = DelayTicks; return entry;
        }
        private Order SendExit(int s, string name) { if (side != s) throw new Exception("exit without position"); if (wantExit) throw new Exception("second exit"); Exits++; exit = new Order { Name = name, Quantity = 1 }; if (RejectExit) { RejectExit = false; Tell(exit, OrderState.Rejected, ErrorCode.OrderRejected); return exit; } wantExit = true; return exit; }
        public void CancelStop() { Order o = stop; stop = null; Tell(o, OrderState.Cancelled, ErrorCode.NoError); }
        private void Fill(Order o, double p, int newSide)
        {
            MarketPosition m = newSide > 0 ? MarketPosition.Long : newSide < 0 ? MarketPosition.Short : MarketPosition.Flat; side = newSide; Position.MarketPosition = PositionAccount.MarketPosition = m; string id = "x" + ++n; last = p; Tell(o, OrderState.Filled, ErrorCode.NoError);
            Execution e = new Execution { Name = o == stop ? "Stop-Loss (deutsch)" : o == target ? "Gewinnziel (deutsch)" : o.Name, Order = o, Commission = 0.5, Fee = 0.35 }; OnExecutionUpdate(e, id, p, 1, m, "o", now); if (FillTwice) OnExecutionUpdate(e, id, p, 1, m, "o", now);
            if (newSide == 0) { stop = target = null; wantExit = false; }
        }
        /// <summary>One traded price. jump = the market opened here (a stop fills at this price); otherwise it traded through every price on the way.</summary>
        public void Tick(DateTime t, double p, bool jump)
        {
            now = t; last = p;
            if (wait != 0 && waitTicks-- <= 0) { int s = wait; wait = 0; Fill(entry, p + s * Slip, s); if (side != 0 && !NoStop) { stop = new Order { Name = "Stop-Loss (deutsch)", IsStopMarket = true, Quantity = 1, StopPrice = SentStop + (WrongStop ? 5 : 0) }; Tell(stop, OrderState.Accepted, ErrorCode.NoError); } if (side != 0) { target = new Order { Name = "Gewinnziel (deutsch)", IsLimit = true, Quantity = 1, LimitPrice = SentTarget }; Tell(target, OrderState.Working, ErrorCode.NoError); } }
            else if (side != 0 && wantExit) Fill(exit, p - side * Slip, 0);
            else if (side != 0 && stop != null && side * (p - stop.StopPrice) <= 0) Fill(stop, (jump ? p : stop.StopPrice) - side * Slip, 0);
            else if (side != 0 && target != null && side * (p - target.LimitPrice) >= 0) Fill(target, target.LimitPrice, 0);
            OnMarketData(new MarketDataEventArgs { Price = p, Time = t });
        }
        public void Bar(DateTime end, double o, double h, double l, double c) { now = end; last = c; Time.V = end; Open.V = o; High.V = h; Low.V = l; Close.V = c; OnBarUpdate(); }
    }
}
