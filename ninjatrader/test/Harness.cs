// Compares VoltaBandBreakout.cs with Volta's Python simulation, trade by trade, and tests the guards. Run: bash ninjatrader/test/run.sh
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
using NinjaTrader.NinjaScript.Strategies;
using VoltaExecution;

class Bar { public DateTime T; public double O, H, L, C; public int M { get { return T.Hour * 60 + T.Minute - 510; } } }   // T = OPEN time, Chicago
class Session { public string Day; public double Fc, Slip; public bool Tradable; }
class Tr { public string Day; public int K, Side; public double R, Pnl; }

class TestStrategy : VoltaBandBreakout
{
    public DateTime Clock; public string Json = ""; public int Downloads; public bool Offline;
    protected override DateTime UtcNow() { return Clock; }
    protected override string DownloadInputs() { Downloads++; if (Offline) throw new Exception("offline"); return Json; }
}

static class Harness
{
    static readonly CultureInfo I = CultureInfo.InvariantCulture;
    static readonly TimeZoneInfo CT = TimeZoneInfo.FindSystemTimeZoneById("America/Chicago"), LUX = TimeZoneInfo.FindSystemTimeZoneById("Europe/Luxembourg");
    static List<Bar> bars; static List<Session> sessions; static string dir; static int failed;

    static void Check(string what, bool ok) { Console.WriteLine((ok ? "  ok    " : "  FAIL  ") + what); if (!ok) failed++; }
    static double D(string s) { return s == "" ? double.NaN : double.Parse(s, I); }
    static IEnumerable<string[]> Csv(string f) { return File.ReadAllLines(Path.Combine(dir, f)).Skip(1).Select(l => l.Split(',')); }
    static List<Tr> PythonTrades(string v) { return Csv("trades_" + v + ".csv").Select(p => new Tr { Day = p[0], K = int.Parse(p[1]), Side = (int)D(p[2]), Pnl = D(p[3]), R = D(p[4]) }).ToList(); }
    static string Json(string day, double fc) { return "{\n \"session\": \"" + day + "\",\n \"fc_frac\": " + fc.ToString("R", I) + ",\n \"stop_share_of_range\": 0.2,\n \"made_utc\": \"x\"\n}"; }
    static string Published(Session s) { return Json(s.Day, Math.Round(s.Fc, 6)); }              // tools/sim_inputs.py rounds to 6 digits
    static DateTime Utc(DateTime ct) { return TimeZoneInfo.ConvertTimeToUtc(ct, CT); }
    static DateTime Lux(DateTime ct) { return TimeZoneInfo.ConvertTimeFromUtc(Utc(ct), LUX); }

    // --- 1. the pure class alone, with Python's fill rules written out here -------------------------------------------------
    static List<Tr> Pure(VoltaVariant v)
    {
        VoltaEngine e = new VoltaEngine(v, 0.25); List<Tr> res = new List<Tr>(); VoltaDecision want = null; int side = 0, k = 0; double stop = 0, tgt = 0; bool exit = false;
        Dictionary<string, Session> S = sessions.ToDictionary(x => x.Day);
        foreach (Bar b in bars.Where(x => x.M >= 0 && x.M < 390))
        {
            Session s; S.TryGetValue(b.T.ToString("yyyy-MM-dd", I), out s); VoltaTrade t = null; bool entryBar = false;
            if (want != null) { side = want.Side; double p = b.O + side * 0.25; stop = p - side * want.StopTicks * 0.25; tgt = p + side * want.TargetTicks * 0.25; e.Fill(true, p, 1, b.T); want = null; k = b.M; entryBar = true; }
            if (exit) { exit = false; t = e.Fill(false, b.O - side * 0.25, 1, b.T); }
            else if (side == 1 ? b.L <= stop : side == -1 && b.H >= stop) t = e.Fill(false, stop - side * s.Slip * 0.25, 1, b.T);
            else if (side != 0 && !entryBar && (side == 1 ? b.H >= tgt + 0.25 : b.L <= tgt - 0.25)) t = e.Fill(false, tgt, 1, b.T);
            if (t != null) { res.Add(new Tr { Day = s.Day, K = k, Side = t.Side, R = t.NetR, Pnl = t.GrossPoints - 0.25 }); side = 0; }
            DateTime end = b.T.AddMinutes(1);
            if (s != null && s.Fc > 0 && e.Day == end.Date && !e.HasForecast) e.SetForecast(end, s.Fc);
            VoltaDecision d = e.OnBar(end, b.O, b.C, side != 0, s != null && s.Tradable, "");
            if (d.Action == VoltaAction.Enter) { e.EntrySent(end, d); want = d; } else if (d.Action == VoltaAction.Flatten) exit = true;
        }
        return res;
    }

    // --- 2. the whole strategy class, in the stub platform, clock set to Luxembourg, all 23 hours of bars ---------------------
    static TestStrategy New(VoltaVariant v, string account)
    {
        NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo = LUX;
        TestStrategy s = new TestStrategy(); s.Go(State.SetDefaults); s.Variant = v; s.TickSize = 0.25; s.Account = new Account { Name = account };
        s.Instrument = new Instrument { MasterInstrument = new MasterInstrument { Name = "MNQ" }, Expiry = new DateTime(2027, 3, 1) };
        s.BarsPeriod = new BarsPeriod { BarsPeriodType = BarsPeriodType.Minute, Value = 1 };
        s.Go(State.Configure); s.Go(State.DataLoaded); s.Go(State.Historical); return s;
    }

    static void Feed(TestStrategy s, Bar b) { s.Clock = Utc(b.T.AddMinutes(1)).AddSeconds(1); s.Feed(Lux(b.T), Lux(b.T.AddMinutes(1)), b.O, b.H, b.L, b.C); }

    static string TempData() { string d = Path.Combine(dir, "nt8"); if (Directory.Exists(d)) Directory.Delete(d, true); Directory.CreateDirectory(d); NinjaTrader.Core.Globals.UserDataDir = d; return d; }

    static List<Tr> Whole(VoltaVariant v, bool python, out TestStrategy s)
    {
        string data = TempData(); s = New(v, "Sim101"); string first = sessions.First(x => x.Tradable).Day; Dictionary<string, Session> S = sessions.ToDictionary(x => x.Day);
        s.Json = Json("2026-01-01", 0.01);
        foreach (Bar b in bars)
        {
            string day = b.T.ToString("yyyy-MM-dd", I); Session x;
            if (s.State == State.Historical && day == first) s.Go(State.Realtime);
            if (b.M == 0 && S.TryGetValue(day, out x)) { if (x.Fc > 0) s.Json = Published(x); if (python) s.Fills = new FillModel { StopSlip = x.Slip }; else s.Fills = new FillModel { TargetNeedsTickThrough = false, TargetOnEntryBar = true }; }
            Feed(s, b);
        }
        s.Go(State.Terminated); string f = Path.Combine(data, "volta_sim_trades.csv");
        return File.ReadAllLines(f).Skip(1).Select(l => l.Split(',')).Select(p => new Tr { Day = p[0], K = int.Parse(p[3].Substring(0, 2)) * 60 + int.Parse(p[3].Substring(3, 2)) - 510,
            Side = p[5] == "LONG" ? 1 : -1, Pnl = D(p[10]) - 0.25, R = D(p[11]) }).ToList();
    }

    static void Compare(string what, List<Tr> py, List<Tr> cs, double tolerance)
    {
        Func<Tr, string> key = t => t.Day + " " + t.K; Dictionary<string, Tr> C = cs.ToDictionary(key); Dictionary<string, Tr> P = py.ToDictionary(key);
        List<Tr> both = py.Where(t => C.ContainsKey(key(t))).ToList(); int side = both.Count(t => C[key(t)].Side == t.Side);
        List<double> diff = both.Select(t => C[key(t)].R - t.R).ToList(); double max = diff.Count == 0 ? 99 : diff.Max(x => Math.Abs(x));
        Console.WriteLine(string.Format(I, "  {0}: Python {1} trades, script {2}; same day+minute {3}; same side {4}; R difference: mean {5:F4}, largest {6:F4}; over 0.05R: {7}",
            what, py.Count, cs.Count, both.Count, side, diff.DefaultIfEmpty(0).Average(), max, diff.Count(x => Math.Abs(x) > 0.05)));
        foreach (Tr t in py.Where(t => !C.ContainsKey(key(t)))) Console.WriteLine("    only Python: " + key(t));
        foreach (Tr t in cs.Where(t => !P.ContainsKey(key(t)))) Console.WriteLine("    only script: " + key(t));
        if (tolerance > 0)
        {
            foreach (Tr t in both.Where(t => Math.Abs(C[key(t)].R - t.R) > tolerance)) Console.WriteLine(string.Format(I, "    R differs {0}: Python {1:F4} script {2:F4}", key(t), t.R, C[key(t)].R));
            Check(what + " matches", py.Count > 0 && py.Count == cs.Count && both.Count == py.Count && side == py.Count && max <= tolerance);
        }
    }

    // --- 3. guards: one day replayed with something wrong --------------------------------------------------------------------
    delegate void Hook(TestStrategy s, Bar b);

    /// <summary>History up to `day`, then that day live. `before` runs before each live bar; returns the strategy after 15:59.</summary>
    static TestStrategy Day(string day, VoltaVariant v, string account, Hook setup, Hook before, Func<Bar, bool> skip, bool keepFiles)
    {
        if (!keepFiles) TempData();
        TestStrategy s = New(v, account); Session x = sessions.First(q => q.Day == day); s.Json = Published(x); DateTime d = DateTime.ParseExact(day, "yyyy-MM-dd", I);
        s.Fills = new FillModel { StopSlip = x.Slip };
        foreach (Bar b in bars.Where(q => q.T.Date < d && q.T >= d.AddDays(-39))) Feed(s, b);
        if (setup != null) setup(s, null);
        s.Go(State.Realtime);
        foreach (Bar b in bars.Where(q => q.T.Date == d && q.T.Hour < 16)) { if (skip != null && skip(b)) continue; if (before != null) before(s, b); Feed(s, b); }
        return s;
    }

    static bool Said(TestStrategy s, string part) { return s.Output.Any(x => x.Contains(part)) || s.Alerts.Any(x => x.Contains(part)); }

    static void Refuses(string what, string part, Hook setup, string account) { Refuses(what, part, setup, account, null, null); }
    static void Refuses(string what, string part, Hook setup, string account, Hook before, Func<Bar, bool> skip)
    {
        TestStrategy s = Day(good, VoltaVariant.F10, account, setup, before, skip, false); s.Go(State.Terminated);
        Check(what + " -> no order, reason printed", s.OrdersSent == 0 && Said(s, part));
        if (s.OrdersSent != 0 || !Said(s, part)) Console.WriteLine("        orders " + s.OrdersSent + "; " + string.Join(" | ", s.Output.Take(6)));
    }

    static string good;

    static void Guards()
    {
        List<Tr> py = PythonTrades("F10"); good = py.First(t => t.K == 30).Day;
        TestStrategy s = Day(good, VoltaVariant.F10, "Sim101", null, null, null, false); s.Go(State.Terminated); int normal = s.OrdersSent;
        Check("control day " + good + " trades, one contract per order", normal > 0 && s.MaxQty == 1);
        foreach (string n in new[] { "sim101", "Sim101x", "MySim101", "Sim101\n", "SIM-12345", "DEMO12345", "LFE0251234", "Live", "Backtest", "" }) if (VoltaEngine.IsSimAccount(n)) Check("account " + n + " refused", false);
        Check("account names: only Sim101-style and Playback101 pass", VoltaEngine.IsSimAccount("Sim101") && VoltaEngine.IsSimAccount("Sim102") && VoltaEngine.IsSimAccount("Playback101") && !VoltaEngine.IsSimAccount(null));
        Refuses("non-simulation account", "not a NinjaTrader simulation account", null, "LFE0251234");
        Refuses("forecast of another day", "today is", (q, b) => q.Json = Json("2026-01-02", 0.01), "Sim101");
        Refuses("no internet", "download failed", (q, b) => q.Offline = true, "Sim101");
        Refuses("forecast too large", "not plausible", (q, b) => q.Json = Json(good, 0.5), "Sim101");
        Refuses("forecast zero", "not plausible", (q, b) => q.Json = Json(good, 0), "Sim101");
        Refuses("forecast NaN", "not understood", (q, b) => q.Json = "{\"session\": \"" + good + "\", \"fc_frac\": NaN, \"stop_share_of_range\": 0.2}", "Sim101");
        Refuses("half a file", "not understood", (q, b) => q.Json = "{\"session\": \"" + good + "\", \"fc_frac\": 0.0", "Sim101");
        Refuses("web page instead of the file", "not understood", (q, b) => q.Json = "<html>404</html>", "Sim101");
        Refuses("changed stop rule", "stop share", (q, b) => q.Json = Json(good, 0.01).Replace("0.2,", "0.3,"), "Sim101");
        Refuses("manual forecast on Sim101", "manual forecast", (q, b) => q.ManualForecast = 0.01, "Sim101");
        Refuses("test mode in real time", "Test on history", (q, b) => q.TestOnHistory = true, "Sim101");
        Refuses("wrong instrument (NQ)", "must be MNQ", (q, b) => q.Instrument.MasterInstrument.Name = "NQ", "Sim101");
        Refuses("expiring contract", "expires", (q, b) => { DateTime g = DateTime.ParseExact(good, "yyyy-MM-dd", I); q.Instrument.Expiry = new DateTime(g.Year, g.Month, 1).AddMonths(-1); }, "Sim101");
        Refuses("5-minute chart", "1-minute", (q, b) => q.BarsPeriod.Value = 5, "Sim101");
        Refuses("08:30 bar missing", "08:30 bar is missing", null, "Sim101", null, b => b.M == 0);
        Refuses("PC clock 2 minutes wrong / late bars", "seconds old", (q, b) => { }, "Sim101", null, null, 120);
        Refuses("unknown position in the account", "close it by hand", (q, b) => q.PositionAccount = new Position { MarketPosition = MarketPosition.Long }, "Sim101");
        int calls = 0;
        s = Day(good, VoltaVariant.F10, "Sim101", (q, b) => q.Offline = true, (q, b) => { if (b.M == 12) q.Offline = false; }, null, false); calls = s.Downloads; s.Go(State.Terminated);
        Check("internet back before 09:00 -> loads the forecast and trades normally (" + calls + " downloads)", s.OrdersSent == normal && calls <= 5);

        // disconnect: no bars from 10 minutes after the entry until after the close -> flat on the first bar that arrives
        Tr hold = py.First(t => t.K == 30 && t.R > 0.5 && t.R < 4.5);                               // a trade Volta closes by time
        s = Day(hold.Day, VoltaVariant.F10, "Sim101", null, null, b => b.M > 40 && b.M < 400, false); s.Go(State.Terminated);
        Check("bars missing 09:11-15:09 with an open trade -> flattened by the first bar after it, once", s.Position.MarketPosition == MarketPosition.Flat && s.ExitOrders == 1 && s.OrdersSent == 1);

        s = Day(good, VoltaVariant.F13, "Sim101", null, null, null, false); s.Go(State.Terminated); int f13 = s.OrdersSent;
        Check("F13 control day trades (" + f13 + ")", f13 > 0);

        s = Day(hold.Day, VoltaVariant.F10, "Sim101", (q, b) => q.HoldExitBars = 4, null, null, false); s.Go(State.Terminated);
        Check("slow exit order (fills 5 minutes late) -> not sent twice", s.ExitOrders == 1 && s.Position.MarketPosition == MarketPosition.Flat);

        // reconnect: the bars of 08:55-10:04 (with check minutes and signals in them) all arrive at 10:05
        DateTime back = DateTime.ParseExact(good, "yyyy-MM-dd", I).AddHours(10).AddMinutes(5); int during = 0;
        TestStrategy r = null; TempData(); r = New(VoltaVariant.F13, "Sim101"); r.Json = Published(sessions.First(q => q.Day == good));
        foreach (Bar b in bars.Where(q => q.T.Date < back.Date)) Feed(r, b); r.Go(State.Realtime);
        foreach (Bar b in bars.Where(q => q.T.Date == back.Date && q.M < 390))
        {
            DateTime end = b.T.AddMinutes(1); r.Clock = Utc(b.M >= 25 && end < back ? back : end).AddSeconds(1);
            r.Feed(Lux(b.T), Lux(end), b.O, b.H, b.L, b.C); if (end < back) during = r.OrdersSent;
        }
        r.Go(State.Terminated); Check("reconnect: 70 late bars at once -> no order from them, normal trading afterwards (" + r.OrdersSent + " orders)", during == 0 && r.OrdersSent > 0 && Said(r, "seconds old"));

        // rejected and ignored orders are not repeated in the same minute and still count
        s = Day(good, VoltaVariant.F10, "Sim101", (q, b) => q.RejectNext = true, null, null, false); s.Go(State.Terminated);
        Check("rejected entry: attempt counts, never more than 3 orders", s.OrdersSent <= 3 && Said(s, "Rejected"));
        s = Day(good, VoltaVariant.F10, "Sim101", (q, b) => q.IgnoreNext = true, null, null, false); s.Go(State.Terminated);
        Check("ignored entry: strategy goes on", s.OrdersSent <= 2 && Said(s, "ignored"));

        // restart with an open trade, old position closed by hand: no second trade that day
        TestStrategy a = null;
        Day2(hold.Day, out a, out s); Check("restart while a trade was open -> no new trade that day", a.OrdersSent == 1 && s.OrdersSent == 0);

        // two strategies on one account
        s = Day(good, VoltaVariant.F10, "Sim101", null, null, null, false); TestStrategy z = Day(good, VoltaVariant.F13, "Sim101", null, null, null, true);
        Check("second Volta strategy on the same account refused", s.OrdersSent > 0 && z.OrdersSent == 0 && Said(z, "already running")); s.Go(State.Terminated); z.Go(State.Terminated);
        z = Day(good, VoltaVariant.F13, "Sim102", null, null, null, false); z.Go(State.Terminated); Check("... but allowed on its own account Sim102", z.OrdersSent == f13);

        string real = File.ReadAllText(Path.Combine(dir, "sim_inputs.json")); DateTime rd = DateTime.ParseExact(real.Substring(real.IndexOf("20"), 10), "yyyy-MM-dd", I);
        VoltaEngine e = new VoltaEngine(VoltaVariant.F10, 0.25); e.OnBar(rd.AddHours(8).AddMinutes(31), 1, 1, false, true, ""); string why = e.ReadForecast(real);
        Check("the real knowledge/sim_inputs.json (" + rd.ToString("yyyy-MM-dd", I) + ") is accepted on its own day " + why, why == "");

        // calendar and time zone
        Check("half days and holidays 2026/27", new[] { "2026-11-26", "2026-11-27", "2026-12-24", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-11-26", "2027-12-24" }.All(x => !VoltaEngine.IsFullSession(DateTime.ParseExact(x, "yyyy-MM-dd", I)))
              && new[] { "2026-12-23", "2026-12-28", "2026-12-31", "2027-01-04", "2027-03-25", "2027-07-02", "2027-12-23", "2027-12-31" }.All(x => VoltaEngine.IsFullSession(DateTime.ParseExact(x, "yyyy-MM-dd", I))));
        Check("roll: Dec contract refused from Mon 14 Dec 2026", VoltaEngine.ContractTooOld(new DateTime(2026, 12, 1), new DateTime(2026, 12, 14)) && !VoltaEngine.ContractTooOld(new DateTime(2026, 12, 1), new DateTime(2026, 12, 11)));
        Check("08:30 Chicago = 15:30 Luxembourg in winter, 14:30 in the March gap weeks", Lux(new DateTime(2026, 12, 28, 8, 30, 0)).Hour == 15 && Lux(new DateTime(2027, 3, 15, 8, 30, 0)).Hour == 14 && Lux(new DateTime(2027, 4, 1, 8, 30, 0)).Hour == 15);
        List<string> wrong = File.Exists(Path.Combine(dir, "calendar.csv")) ? Csv("calendar.csv").Where(p => VoltaEngine.IsFullSession(DateTime.ParseExact(p[0], "yyyy-MM-dd", I)) != (p[1] == "1")).Select(p => p[0] + (p[1] == "1" ? " (session, script says no)" : " (no session, script says yes)")).ToList() : new List<string>();
        Console.WriteLine("  calendar vs Volta's 2014-2026 session list: " + wrong.Count + " weekdays differ: " + string.Join(", ", wrong));
    }

    static void Refuses(string what, string part, Hook setup, string account, Hook before, Func<Bar, bool> skip, int late)
    {
        TempData(); TestStrategy s = New(VoltaVariant.F10, account); s.Json = Published(sessions.First(q => q.Day == good)); DateTime d = DateTime.ParseExact(good, "yyyy-MM-dd", I);
        foreach (Bar b in bars.Where(q => q.T.Date < d)) Feed(s, b); s.Go(State.Realtime);
        foreach (Bar b in bars.Where(q => q.T.Date == d)) { s.Clock = Utc(b.T.AddMinutes(1)).AddSeconds(late); s.Feed(Lux(b.T), Lux(b.T.AddMinutes(1)), b.O, b.H, b.L, b.C); }
        s.Go(State.Terminated); Check(what + " -> no order, reason printed", s.OrdersSent == 0 && Said(s, part));
    }

    static void Day2(string day, out TestStrategy a, out TestStrategy b2)
    {
        TempData(); DateTime d = DateTime.ParseExact(day, "yyyy-MM-dd", I); string json = Published(sessions.First(q => q.Day == day)); a = New(VoltaVariant.F10, "Sim101"); a.Json = json;
        foreach (Bar b in bars.Where(q => q.T.Date < d)) Feed(a, b); a.Go(State.Realtime);
        foreach (Bar b in bars.Where(q => q.T.Date == d && q.M < 45)) Feed(a, b); a.Go(State.Terminated);          // trade open, NinjaTrader closed
        b2 = New(VoltaVariant.F10, "Sim101"); b2.Json = json; foreach (Bar b in bars.Where(q => q.T.Date < d || (q.T.Date == d && q.M < 50))) Feed(b2, b); b2.Go(State.Realtime);
        foreach (Bar b in bars.Where(q => q.T.Date == d && q.M >= 50)) Feed(b2, b); b2.Go(State.Terminated);
    }

    static int Main(string[] args)
    {
        System.Threading.Thread.CurrentThread.CurrentCulture = new CultureInfo("de-DE");           // the owner's Windows writes 1,5 not 1.5
        dir = args[0];
        bars = Csv("bars.csv").Select(p => new Bar { T = DateTime.ParseExact(p[0], "yyyy-MM-dd HH:mm", I), O = D(p[1]), H = D(p[2]), L = D(p[3]), C = D(p[4]) }).ToList();
        sessions = Csv("sessions.csv").Select(p => new Session { Day = p[0], Fc = D(p[1]), Slip = D(p[2]), Tradable = p[3] == "1" }).ToList();
        foreach (VoltaVariant v in new[] { VoltaVariant.F10, VoltaVariant.F13 })
        {
            Console.WriteLine(v + " parity"); List<Tr> py = PythonTrades(v.ToString()); TestStrategy s;
            Compare("decision class alone, Python fills, exact forecast", py, Pure(v), 1e-6);
            Compare("whole strategy, Python fills, published 6-digit forecast", py, Whole(v, true, out s), 0.001);
            Compare("whole strategy, ordinary SIM-like fills (1 tick on entry and stop, target on touch) - expected gap to Volta", py, Whole(v, false, out s), 0);
        }
        Console.WriteLine("Guards"); Guards();
        Console.WriteLine(failed == 0 ? "ALL PASSED" : failed + " FAILED"); return failed == 0 ? 0 : 1;
    }
}
