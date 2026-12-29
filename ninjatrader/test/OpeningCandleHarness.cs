// Compares VoltaOpeningCandle.cs with payout/strategies.py trade by trade and tries to break every guard. Run: bash ninjatrader/test/run_opening_candle.sh
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using NinjaTrader.Cbi;
using NinjaTrader.NinjaScript;
using NinjaTrader.NinjaScript.Strategies;
using VoltaOrb;

class B { public DateTime T; public double O, H, L, C; }                                        // T = start of the minute, New York
class Py { public string Day; public int Side; public double Entry, Stop, Dist, Gross; }

class Test : VoltaOpeningCandle
{
    public DateTime Clock; public string Json; public bool Offline; protected override DateTime UtcNow() { return Clock; }
    protected override string DownloadInputs() { if (Offline) throw new Exception("offline"); return Json; }
}

static class H
{
    static readonly CultureInfo I = CultureInfo.InvariantCulture; static readonly TimeZoneInfo NY = TimeZoneInfo.FindSystemTimeZoneById("America/New_York"), LUX = TimeZoneInfo.FindSystemTimeZoneById("Europe/Luxembourg");
    static string dir; static int failed; static List<IGrouping<DateTime, B>> days; static Dictionary<string, string> inputs; static readonly Dictionary<Setting, List<Py>> py = new Dictionary<Setting, List<Py>>();
    static void Check(string what, bool ok) { Console.WriteLine((ok ? "  ok    " : "  FAIL  ") + what); if (!ok) failed++; }
    static double D(string s) { return double.Parse(s, I); } static string Iso(DateTime d) { return d.ToString("yyyy-MM-dd", I); }
    static IEnumerable<string[]> Csv(string f) { return File.ReadAllLines(Path.Combine(dir, f)).Skip(1).Select(x => x.Split(',')); }
    static DateTime Utc(DateTime ny) { return TimeZoneInfo.ConvertTimeToUtc(ny, NY); } static DateTime Lux(DateTime ny) { return TimeZoneInfo.ConvertTimeFromUtc(Utc(ny), LUX); }
    static string Json(string after, string limit) { return "{\"after_session\": \"" + after + "\", \"skip_gap_below\": " + limit + ", \"x\": 1}"; }

    static Test New(Setting s, string account, Provider p)
    {
        NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo = LUX; Test t = new Test(); t.Account = new Account { Name = account, Provider = p }; t.Go(State.SetDefaults); t.Setting = s; t.Instrument.MasterInstrument.Name = "MNQ"; t.Instrument.Expiry = new DateTime(2027, 6, 1);
        t.Go(State.Configure); t.Go(State.DataLoaded); t.Go(State.Historical); return t;
    }
    static string Fresh() { string d = Path.Combine(dir, "nt8"); if (Directory.Exists(d)) Directory.Delete(d, true); Directory.CreateDirectory(d); NinjaTrader.Core.Globals.UserDataDir = d; return d; }

    /// <summary>A minute as prices in the order that matches the pessimistic model: open, against the trade, with it, close.</summary>
    static void Minute(Test t, B b, bool ticks, int late)
    {
        if (ticks) { bool up = t.Position.MarketPosition != MarketPosition.Short; if (t.Entries > 0 && t.SentStop > t.SentTarget) up = false; double[] p = up ? new[] { b.O, b.L, b.H, b.C } : new[] { b.O, b.H, b.L, b.C }; for (int k = 0; k < 4; k++) { t.Clock = Utc(b.T.AddSeconds(k * 15)).AddSeconds(late); t.Tick(Lux(b.T.AddSeconds(k * 15)), p[k], k == 0); } }
        t.Clock = Utc(b.T.AddMinutes(1)).AddSeconds(late); t.Bar(Lux(b.T.AddMinutes(1)), b.O, b.H, b.L, b.C);
    }

    delegate void Hook(Test t, B b);
    static Test Day(string day, Setting s, string account, Provider p, Hook setup, Hook before, Func<B, bool> skip, int late, bool keep)
    {
        if (!keep) Fresh(); Test t = New(s, account, p); DateTime d = DateTime.ParseExact(day, "yyyy-MM-dd", I); t.Json = inputs[day];
        foreach (var g in days.Where(x => x.Key < d && x.Key > d.AddDays(-45))) foreach (B b in g) Minute(t, b, false, 0);
        if (setup != null) setup(t, null); t.Clock = Utc(d.AddHours(9)); t.Go(State.Realtime);
        t.Clock = Utc(d.AddHours(9).AddMinutes(20)); t.Bar(Lux(d.AddHours(9).AddMinutes(20)), 1, 1, 1, 1);
        foreach (B b in days.First(x => x.Key == d)) { if (skip != null && skip(b)) continue; if (before != null) before(t, b); Minute(t, b, true, late); }
        DateTime end = d.AddHours(16); t.Clock = Utc(end); t.Tick(Lux(end), t.Close.V, true); return t;
    }
    static Test Good(Setting s, string day, Hook setup, Hook before, Func<B, bool> skip) { return Day(day, s, Engine.AccountFor(s), Provider.Simulator, setup, before, skip, 0, false); }
    static bool Said(Test t, string x) { return t.Output.Concat(t.Alerts).Any(y => y.Contains(x)); }
    static string[] Ledger(Setting s) { string f = Path.Combine(NinjaTrader.Core.Globals.UserDataDir, "volta_orb", "ledger_" + s + ".csv"); return File.Exists(f) ? File.ReadAllLines(f) : new string[0]; }
    static void Refuses(string what, string part, Test t) { bool ok = t.Entries == 0 && Said(t, part); Check(what + " -> no order", ok); if (!ok) Console.WriteLine("        " + t.Entries + " " + string.Join(" | ", t.Output)); t.Go(State.Terminated); }

    static void Parity(Setting s)
    {
        Engine e = new Engine(s, 0.25); int trades = 0, wrong = 0; double worst = 0; var want = py[s].ToDictionary(x => x.Day); int seen = 0;
        foreach (var g in days)
        {
            string day = Iso(g.Key); Decision d = null; string j, why = ""; bool live = inputs.TryGetValue(day, out j); double entry = 0, exit = 0; bool open = false, done = false; Trade t = null;
            foreach (B b in g)
            {
                if (d != null && !open && !done) { open = true; entry = b.O; e.EntrySent(d); e.EntryFill(day, entry, 1, b.T); t = e.Current; if (t.Risk <= 0) { open = false; done = true; t = null; } }
                if (open) { if (t.Side * ((t.Side > 0 ? b.L : b.H) - t.Stop) <= 0) { exit = t.Side * (b.O - t.Stop) < 0 ? b.O : t.Stop; open = false; done = true; } else if (t.Side * ((t.Side > 0 ? b.H : b.L) - t.Target) >= 0) { exit = t.Target; open = false; done = true; } if (done) e.ExitFill(day + "x", exit, 1, b.T); }
                if (Engine.Minute(b.T) == 0 && live) { e.OnBar(g.Key.AddHours(9).AddMinutes(31), b.O, b.H, b.L, b.C, false, true, ""); if (e.ReadInputs(j) != "") throw new Exception("inputs"); continue; }
                Decision q = e.OnBar(b.T.AddMinutes(1), b.O, b.H, b.L, b.C, open, live, ""); if (q.Enter) d = q; if (q.Reason != "") why = q.Reason; if (q.Flatten && open) { exit = b.C; open = false; done = true; e.ExitFill(day + "x", exit, 1, b.T); }
            }
            if (!live) continue; seen++; Py w; want.TryGetValue(day, out w); bool has = t != null;
            if (has != (w != null)) { wrong++; Console.WriteLine("    " + day + (has ? " only the script trades" : " only Python trades: " + why) + (w != null ? " (stop " + w.Dist.ToString(I) + ")" : "")); continue; }
            if (!has) continue; trades++; double diff = Math.Abs(t.GrossPoints - w.Gross); worst = Math.Max(worst, Math.Abs(t.Risk - w.Dist)); double limit = 0.25 * e.TargetR + 0.26;
            if (t.Side != w.Side || Math.Abs(t.Entry - w.Entry) > 1e-6 || diff > limit) { wrong++; Console.WriteLine(string.Format(I, "    {0}: script {1} {2:F2}, Python {3} {4:F2}", day, t.Side, t.GrossPoints, w.Side, w.Gross)); }
        }
        Check(string.Format(I, "{0}: {1} sessions, {2} trades, same as Python (stop differs by at most {3:F3} points, rounding to the tick)", s, seen, trades, worst), wrong == 0 && trades > 20 && worst <= 0.126);
    }

    static int Main(string[] a)
    {
        System.Threading.Thread.CurrentThread.CurrentCulture = new CultureInfo("de-DE"); dir = a[0];
        days = Csv("bars.csv").Select(p => new B { T = DateTime.ParseExact(p[0], "yyyy-MM-dd HH:mm", I), O = D(p[1]), H = D(p[2]), L = D(p[3]), C = D(p[4]) }).GroupBy(b => b.T.Date).ToList(); inputs = Csv("inputs.csv").ToDictionary(p => p[0], p => Json(p[1], p[2]));
        foreach (Setting s in Enum.GetValues(typeof(Setting))) py[s] = Csv("trades_" + s + ".csv").Select(p => new Py { Day = p[0], Side = int.Parse(p[1]), Entry = D(p[2]), Stop = D(p[3]), Dist = D(p[4]), Gross = D(p[5]) }).ToList();
        Console.WriteLine("Decisions against Python"); foreach (Setting s in Enum.GetValues(typeof(Setting))) Parity(s);

        Console.WriteLine("Whole strategy"); Setting F = Setting.Far5R; Func<Py, bool> fine = x => x.Dist > 8 && Engine.IsFullSession(DateTime.ParseExact(x.Day, "yyyy-MM-dd", I)); int n = 0, bad = 0;
        foreach (Py w in py[F].Where(fine)) { Test t = Good(F, w.Day, null, null, null); t.Go(State.Terminated); string[] L = Ledger(F); string[] c = L.Last().Split(','), h = L[0].Split(','); Func<string, string> v = k => c[Array.IndexOf(h, k)]; n++; if (t.Entries != 1 || t.MaxQty != 1 || L.Length != 2 || c.Length != h.Length || v("status") != "TRADE" || Math.Abs(D(v("gross_points")) - w.Gross) > 1.6 || v("anomalies") != "") { bad++; Console.WriteLine("    " + w.Day + " python " + w.Gross.ToString(I) + " | " + L.Last()); } }
        Check(n + " days through the order simulator: one order, one full ledger line, same result", bad == 0 && n > 20);
        Py win = py[F].First(x => fine(x) && x.Gross > 20 && x.Gross < 4.5 * x.Dist), stopped = py[F].First(x => fine(x) && x.Gross < 0 && Math.Abs(x.Gross + x.Dist) < 0.01); string day = win.Day; Test q;
        q = Good(F, day, (t, b) => t.Slip = 1, null, null); { string[] L = Ledger(F), c = L[1].Split(','), h = L[0].Split(','); Func<string, string> v = k => c[Array.IndexOf(h, k)]; double risk = D(v("risk_points")); Check("slipped entry: stop stays at the candle, target follows the real fill, both slippages are measured", D(v("entry_slippage")) == 1 && Math.Abs(D(v("target")) - D(v("entry")) - win.Side * 5 * risk) < 0.13 && D(v("exit_slippage")) == 1 && D(v("commission_usd")) == 1 && D(v("fees_usd")) == 0.7); } q.Go(State.Terminated);

        Console.WriteLine("Accounts: the type decides, never the name"); 
        foreach (string name in new[] { "Sim112", "SIM112", "SimFunded", "LFE0251234", "Live", "Sim101", "", null }) foreach (string type in new[] { "Simulator", "Gain", "Hosted", "Playback", "", null }) { bool ok = Engine.AccountProblem(F, name, type, name) == ""; if (ok != (name == "Sim112" && type == "Simulator")) Check(name + "/" + type, false); }
        Refuses("broker account that is NAMED Sim112", "not a NinjaTrader simulation account", Day(day, F, "Sim112", Provider.Hosted, null, null, null, 0, false)); Refuses("funded account name", "not a NinjaTrader simulation account", Day(day, F, "LFE0251234", Provider.Gain, null, null, null, 0, false));
        Refuses("another setting's simulation account", "belongs on simulation account", Day(day, F, "Sim111", Provider.Simulator, null, null, null, 0, false)); Refuses("account type changes after the start", "not a NinjaTrader simulation account", Good(F, day, null, (t, b) => { if (b.T.Minute == 33) t.Account.Provider = Provider.Hosted; }, null)); Refuses("account changes after the start", "belongs on", Good(F, day, null, (t, b) => { if (b.T.Minute == 33) t.Account = new Account { Name = "Sim101", Provider = Provider.Simulator }; }, null));

        Console.WriteLine("Data and settings");
        Refuses("no internet", "download failed", Good(F, day, (t, b) => t.Offline = true, null, null)); Refuses("old gap limit", "not from the last sessions", Good(F, day, (t, b) => t.Json = Json("2025-01-02", "0.1"), null, null)); Refuses("gap limit from today or later", "not from the last sessions", Good(F, day, (t, b) => t.Json = Json(day, "0.1"), null, null));
        Refuses("web page instead of the file", "not understood", Good(F, day, (t, b) => t.Json = "<html>404</html>", null, null)); Refuses("absurd gap limit", "not plausible", Good(F, day, (t, b) => t.Json = t.Json.Replace("below\": 0", "below\": 7"), null, null)); Refuses("wrong instrument", "must be MNQ", Good(F, day, (t, b) => t.Instrument.MasterInstrument.Name = "NQ", null, null));
        Refuses("5-minute chart", "1-minute", Good(F, day, (t, b) => t.BarsPeriod.Value = 5, null, null)); Refuses("expiring contract", "expires", Good(F, day, (t, b) => t.Instrument.Expiry = new DateTime(2025, 6, 1), null, null)); Refuses("a minute of the candle is missing", "not complete", Good(F, day, null, null, b => b.T.Hour == 9 && b.T.Minute == 32)); Refuses("first bar after a disconnect at 09:40", "not complete", Good(F, day, null, null, b => b.T.Hour == 9 && b.T.Minute < 40));
        Refuses("bars 30 seconds late", "seconds old", Day(day, F, "Sim112", Provider.Simulator, null, null, null, 30, false)); string small = days.Select(g => Iso(g.Key)).First(d => inputs.ContainsKey(d) && Engine.IsFullSession(DateTime.ParseExact(d, "yyyy-MM-dd", I)) && py[F].All(x => x.Day != d)); q = Good(F, small, null, null, null); Check("small gap: no order, a ledger line with the reason", q.Entries == 0 && Ledger(F).Length == 2 && Ledger(F)[1].Contains("NO_TRADE,small gap")); q.Go(State.Terminated);

        Console.WriteLine("Orders that go wrong"); Func<string, bool> odd = x => Ledger(F).Last().Contains(x);
        q = Good(F, day, (t, b) => t.RejectEntry = true, null, null); Check("entry rejected: one attempt, written down", q.Entries == 1 && odd("entry order Rejected")); q.Go(State.Terminated); q = Good(F, day, (t, b) => t.IgnoreEntry = true, null, null); Check("entry ignored: written down, not repeated", q.Entries == 0 && odd("ignored")); q.Go(State.Terminated);
        q = Good(F, day, (t, b) => t.NoStop = true, null, null); Check("no stop arrives: closed within seconds, alert, marked", q.Position.MarketPosition == MarketPosition.Flat && odd("emergency") && odd("no working stop") && q.Alerts.Count > 0); q.Go(State.Terminated); q = Good(F, day, (t, b) => t.WrongStop = true, null, null); Check("stop at a wrong price: closed", odd("emergency") || odd(",stop,")); q.Go(State.Terminated);
        q = Good(F, day, null, (t, b) => { if (b.T.Hour == 9 && b.T.Minute == 38) t.CancelStop(); }, null); Check("stop cancelled in the middle of the trade: closed", odd("emergency") && q.Position.MarketPosition == MarketPosition.Flat); q.Go(State.Terminated); q = Good(F, day, (t, b) => { t.NoStop = true; t.RejectExit = true; }, null, null); Check("the emergency exit is rejected: tried again until flat", q.Exits == 2 && q.Position.MarketPosition == MarketPosition.Flat); q.Go(State.Terminated);
        q = Good(F, day, (t, b) => t.FillTwice = true, null, null); Check("every fill reported twice: counted once", odd("the same fill twice") && Ledger(F).Last().Split(',')[7] == "1" && Ledger(F).Length == 2); q.Go(State.Terminated); q = Good(F, day, (t, b) => t.DelayTicks = 2, null, null); Check("entry filled 30 seconds late: still one trade with its real fill", q.Entries == 1 && odd("TRADE")); q.Go(State.Terminated);
        q = Good(F, day, null, null, b => b.T.Hour >= 10 && !(b.T.Hour == 15 && b.T.Minute == 59)); Check("no data from 10:00 to 15:59: closed at the end, one exit", q.Exits == 1 && q.Position.MarketPosition == MarketPosition.Flat); q.Go(State.Terminated);
        q = Good(F, stopped.Day, null, null, null); Check("a stopped trade is not followed by another one", q.Entries == 1 && odd(",stop,")); q.Go(State.Terminated);

        Console.WriteLine("Restarts and copies"); Test one = null; Fresh(); { Test t = New(F, "Sim112", Provider.Simulator); DateTime d = DateTime.ParseExact(day, "yyyy-MM-dd", I); t.Json = inputs[day]; foreach (var g in days.Where(x => x.Key < d && x.Key > d.AddDays(-45))) foreach (B b in g) Minute(t, b, false, 0); t.Go(State.Realtime); foreach (B b in days.First(x => x.Key == d).Take(8)) Minute(t, b, true, 0); one = t; }
        Check("trade open before the restart", one.Entries == 1 && one.Position.MarketPosition != MarketPosition.Flat); one.Go(State.Terminated); Check("switching off with an open trade is announced", Said(one, "STOPPED WITH AN OPEN TRADE"));
        q = Day(day, F, "Sim112", Provider.Simulator, (t, b) => t.PositionAccount.MarketPosition = MarketPosition.Long, null, null, 0, true); Check("restart: the leftover position is closed once and nothing new is opened that day", q.Entries == 0 && q.Account.Flattened == 1 && Said(q, "already used")); q.Go(State.Terminated);
        q = Day(day, F, "Sim112", Provider.Hosted, (t, b) => t.PositionAccount.MarketPosition = MarketPosition.Long, null, null, 0, false); Check("a position on a real account is NEVER touched", q.Account.Flattened == 0 && q.Entries == 0 && q.Exits == 0); q.Go(State.Terminated);
        q = Good(F, day, null, null, null); File.Delete(Path.Combine(NinjaTrader.Core.Globals.UserDataDir, "volta_orb", "state_Far5R.txt")); Test z = Day(day, F, "Sim112", Provider.Simulator, null, null, null, 0, true); Check("a second copy on the same account cannot trade", z.Entries == 0 && Said(z, "another copy")); q.Go(State.Terminated); z.Go(State.Terminated);
        z = Day(day, F, "Sim112", Provider.Simulator, null, null, null, 0, true); Check("state file lost: the ledger still prevents a second trade", z.Entries == 0 && Said(z, "already used")); z.Go(State.Terminated);
        z = Day(day, Setting.Far3R, "Sim113", Provider.Simulator, null, null, null, 0, true); Check("the other setting trades on its own account and in its own files", z.Entries == 1 && Ledger(Setting.Far3R).Length == 2); z.Go(State.Terminated);

        Console.WriteLine("Fills in parts and calendar"); Engine e2 = new Engine(F, 0.25); e2.EntrySent(new Decision { Side = 1, Stop = 90, FirstTarget = 150 }); e2.EntryFill("a", 100, 1, DateTime.Now); double tg = e2.EntryFill("b", 101, 1, DateTime.Now); bool half = e2.ExitFill("c", 110, 1, DateTime.Now) == null; Trade tr = e2.ExitFill("d", 112, 1, DateTime.Now); Check("two part fills in and out: average prices, target from the average", tg == 153 && half && tr.Contracts == 2 && Math.Abs(tr.GrossPoints - 10.5) < 1e-9);
        Engine e3 = new Engine(F, 0.25); DateTime h0 = new DateTime(2026, 12, 23); for (int k = 0; k < 390; k++) e3.OnBar(h0.AddMinutes(571 + k), 100, 110, 90, 100, false, true, ""); for (int k = 0; k < 210; k++) e3.OnBar(h0.AddDays(1).AddMinutes(571 + k), 104, 105, 103, 104, false, true, ""); e3.OnBar(h0.AddDays(5).AddMinutes(571), 100, 100, 100, 100, false, true, "");
        Check("a half day gives the last close but no full session for the average", e3.Sessions == 1 && e3.PreviousClose == 104);
        Check("holidays and half days 2026/27", new[] { "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-11-26", "2027-12-24" }.All(x => !Engine.IsFullSession(DateTime.ParseExact(x, "yyyy-MM-dd", I))) && new[] { "2026-12-30", "2026-12-31", "2027-01-04", "2027-07-02" }.All(x => Engine.IsFullSession(DateTime.ParseExact(x, "yyyy-MM-dd", I))));
        Console.WriteLine(failed == 0 ? "ALL PASSED" : failed + " FAILED"); return failed == 0 ? 0 : 1;
    }
}
