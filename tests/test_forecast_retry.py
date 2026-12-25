"""The second chance for a missing evening forecast (tools/forecast_retry.py), with planted failures and no network."""
import csv, io, json, math, os, shutil, tempfile, unittest
from datetime import date, datetime, timedelta, timezone
from unittest import mock
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
from _util import ROOT
import analyst, brain, nasdaq_bot as NB, qqq_gex_daily as q, watchdog
from tools import forecast_retry as R

NY = ZoneInfo("America/New_York")
def ny(*a): return datetime(*a, tzinfo=NY).astimezone(timezone.utc)
def ncdf(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def chain(session, stamp, quotes=True, spot=680.0, trade=None):
    """A small Black-Scholes QQQ chain in CBOE's own format."""
    rows = []
    e = session
    for _ in range(35):
        e = R.step(e, 1); T = max((e - session).days, .25) / 365
        for k in range(600, 761, 4):
            iv = .2 + .3 * max(0, (spot - k) / spot); sd = iv * math.sqrt(T)
            d1 = (math.log(spot / k) + .5 * sd * sd) / sd
            c = spot * ncdf(d1) - k * ncdf(d1 - sd); g = math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi) / (spot * sd)
            for cp, px, dl in (("C", c, ncdf(d1)), ("P", c - spot + k, ncdf(d1) - 1)):
                rows.append({"option": f"QQQ{e:%y%m%d}{cp}{k * 1000:08d}", "bid": round(px + .01, 2) if quotes else 0, "ask": round(px + .03, 2) if quotes else 0,
                             "open_interest": 500 + k % 7 * 90 + (cp == "P") * 40, "gamma": g, "iv": iv, "delta": dl,
                             "last_trade_time": f"{trade or session}T16:14:59"})
    return {"timestamp": stamp, "data": {"current_price": spot, "options": rows}}


def bars(last, base):
    idx = pd.bdate_range(end=pd.Timestamp(last), periods=60); n = np.arange(60)
    c = base * (1 + .01 * np.sin(n)); return pd.DataFrame({"open": c, "high": c * 1.01, "low": c * .99, "close": c}, index=idx)


S, N = date(2026, 12, 21), date(2026, 12, 22)                 # an ordinary Monday -> Tuesday
GOOD = "2026-12-22 01:04:50"                                  # 20:04 New York on the 21st


class Gate(unittest.TestCase):
    def setUp(self): self.dir = tempfile.TemporaryDirectory(); self.p = os.path.join(self.dir.name, "p.csv")
    def tearDown(self): self.dir.cleanup()

    def rows(self, *R_):
        with open(self.p, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["date", "next_date", "feat"])
            for r in R_: w.writerow(r)

    def need(self, *t): return R.need(ny(*t), self.p)[0]

    def test_row_missing(self):
        self.rows(("2026-12-18", "2026-12-21", '{"l_bot": -4}'))
        for t in ((2026, 12, 21, 17, 30), (2026, 12, 21, 23, 59), (2026, 12, 22, 4, 0), (2026, 12, 22, 9, 0)):
            self.assertEqual(self.need(*t), (S, N))

    def test_row_present(self):
        self.rows(("2026-12-21", "2026-12-22", '{"l_bot": -4}'))
        self.assertIsNone(self.need(2026, 12, 21, 17, 30)); self.assertIsNone(self.need(2026, 12, 22, 5, 0))

    def test_row_without_the_stop_input_counts_as_missing(self):
        self.rows(("2026-12-21", "2026-12-22", '{"l_bot": NaN}')); self.assertEqual(self.need(2026, 12, 21, 17, 30), (S, N))

    def test_never_after_the_open_and_never_backwards(self):
        for t in ((2026, 12, 22, 9, 25), (2026, 12, 22, 9, 30), (2026, 12, 22, 12, 0), (2026, 12, 22, 17, 0)): self.assertIsNone(self.need(*t))
        self.assertEqual(self.need(2026, 12, 22, 17, 30), (N, date(2026, 12, 23)))      # moves on; the 22nd stays skipped

    def test_evening_job_has_its_turn_first(self): self.assertIsNone(self.need(2026, 12, 21, 16, 55))

    def test_weekend_uses_friday(self):
        for t in ((2026, 12, 18, 18, 0), (2026, 12, 19, 12, 0), (2026, 12, 20, 23, 0), (2026, 12, 21, 9, 0)):
            self.assertEqual(self.need(*t), (date(2026, 12, 18), S))

    def test_holiday_and_half_day(self):
        w, th, f = date(2026, 11, 25), date(2026, 11, 26), date(2026, 11, 27)            # Thanksgiving; Friday closes at 13:00
        self.assertEqual(self.need(2026, 11, 26, 18, 0), (w, f)); self.assertEqual(self.need(2026, 11, 27, 9, 0), (w, f))
        self.assertIsNone(self.need(2026, 11, 27, 14, 0)); self.assertEqual(self.need(2026, 11, 27, 17, 30), (f, date(2026, 11, 30)))
        self.assertEqual(self.need(2026, 12, 25, 18, 0), (date(2026, 12, 24), date(2026, 12, 28)))

    def test_summer_time(self):
        self.assertEqual(self.need(2027, 6, 15, 9, 20), (date(2027, 6, 14), date(2027, 6, 15))); self.assertIsNone(self.need(2027, 6, 15, 9, 25))

    def test_same_holidays_as_the_forecast(self):
        self.assertEqual(watchdog.HOLIDAYS, set(analyst.NYSE_HOLIDAYS))
        for d in pd.date_range("2026-10-01", "2027-12-20"):
            if R.trading(d.date()): self.assertEqual(R.step(d.date(), 1), (d + analyst.TRADING_DAY).date())


class HolidayRepeat(unittest.TestCase):
    def test_only_a_holiday_with_a_finished_last_session_is_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "p.csv"); open(p, "w").write('date,next_date,feat\n2026-12-24,2026-12-28,"{""l_bot"": -5.4}"\n')
            self.assertTrue(R.holiday_repeat(ny(2026, 12, 25, 16, 40), p))                    # Christmas, forecast there: same recap again
            self.assertFalse(R.holiday_repeat(ny(2026, 12, 24, 16, 40), p)); self.assertFalse(R.holiday_repeat(ny(2026, 12, 28, 16, 40), p))
            self.assertFalse(R.holiday_repeat(ny(2026, 12, 26, 16, 40), p))
            open(p, "w").write("date,next_date,feat\n"); self.assertFalse(R.holiday_repeat(ny(2026, 12, 25, 16, 40), p))   # forecast missing: run


class Make(unittest.TestCase):
    """Runs the real calculation on copies of the state files."""
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); t = self.dir.name; self.posts = []
        h = pd.read_csv(os.path.join(ROOT, "gex_history.csv")); h[h.date < "2026-12-21"].to_csv(os.path.join(t, "h.csv"), index=False)
        p = pd.read_csv(os.path.join(ROOT, "brain_preds.csv")); p[p.date < "2026-12-18"].to_csv(os.path.join(t, "p.csv"), index=False)
        shutil.copy(os.path.join(ROOT, "brain_memory.csv"), os.path.join(t, "m.csv"))
        fake = lambda sym, rng="3mo": bars("2026-12-22", 28000 if "NQ" in sym else 680)
        self.ps = [mock.patch.object(q, "HIST", t + "/h.csv"), mock.patch.object(q, "PAPER", t + "/paper.csv"), mock.patch.object(brain, "PREDS", t + "/p.csv"),
                   mock.patch.object(brain, "MEM", t + "/m.csv"), mock.patch.object(brain, "yahoo", fake), mock.patch.object(q, "_print", lambda *a, **k: None),
                   mock.patch.object(q, "push", lambda *a, **k: self.posts.append(a)), mock.patch.object(NB, "write_status", lambda **k: None),
                   mock.patch.object(R, "before_open", lambda nxt, now: True)]
        for x in self.ps: x.start()
        self.t = t
    def tearDown(self):
        for x in self.ps: x.stop()
        self.dir.cleanup()
    def read(self, f): return open(os.path.join(self.t, f)).read()

    def evening(self, raw):
        """What the evening job does with this chain, up to and including its forecast."""
        with mock.patch("cboe.download", lambda *a, **k: json.dumps(raw).encode()), mock.patch.object(q, "market_open_now", lambda: False), \
             mock.patch("sys.argv", ["x"]):
            text, ts, d, S_ = NB.run_qqq()
        qn = NB._quintile(text); NB.brain_step(d, S_, ts, text, qn, NB.levels.expected_range(d, S_, ts, qn, 28000.0), 28000.0)

    def test_same_row_as_the_evening_job_and_no_post(self):
        raw = chain(S, GOOD); before = self.read("p.csv"), self.read("h.csv")
        R.make(S, N, raw); mine = self.read("p.csv"), self.read("h.csv"); self.assertEqual(self.posts, [])
        self.assertTrue(R.has_row(S, N, self.t + "/p.csv")); self.assertNotEqual(mine, before)
        for f, x in zip(("p.csv", "h.csv"), before): open(os.path.join(self.t, f), "w").write(x)
        self.evening(raw); self.assertTrue(self.posts)
        pick = lambda s: [l for l in s.splitlines() if l.startswith("2026-12-21,")]
        self.assertEqual(pick(self.read("p.csv")), pick(mine[0])); self.assertEqual(len(pick(mine[0])), 1); self.assertEqual(self.read("h.csv"), mine[1])
        R.make(S, N, raw); self.assertEqual(len(pick(self.read("p.csv"))), 1)            # never two rows

    def test_refuses_any_other_chain(self):
        before = self.read("p.csv"), self.read("h.csv")
        bad = {"republished next morning": chain(S, "2026-12-22 08:47:01"), "stamped before the close": chain(S, "2026-12-21 17:33:27"),
               "quotes emptied": chain(S, GOOD, quotes=False), "still the session before": chain(S, GOOD, trade="2026-12-18"), "no stamp": chain(S, None)}
        for name, raw in bad.items():
            with self.subTest(name), self.assertRaises(R.Refused): R.make(S, N, raw)
        self.assertEqual((self.read("p.csv"), self.read("h.csv")), before)

    def test_session_opened_meanwhile(self):
        with mock.patch.object(R, "before_open", lambda nxt, now: False), self.assertRaises(R.Refused): R.make(S, N, chain(S, GOOD))
        self.assertFalse(R.has_row(S, N, self.t + "/p.csv"))

    def test_delayed_evening_run_cannot_use_a_republished_chain(self):
        self.evening(chain(S, "2026-12-22 08:47:01")); self.assertFalse(R.has_row(S, N, self.t + "/p.csv"))
        self.assertTrue(any("republished" in str(p) for p in self.posts))
        self.evening(chain(S, "2026-12-21 21:56:01")); self.assertTrue(R.has_row(S, N, self.t + "/p.csv"))


class Main(unittest.TestCase):
    def test_present_row_downloads_nothing_and_missing_row_is_made(self):
        def boom(*a, **k): raise AssertionError("must not download")
        with mock.patch.object(R, "need", lambda now: (None, "exists")), mock.patch("cboe.chain", boom), mock.patch("sys.argv", ["x"]): self.assertEqual(R.main(), 0)
        with mock.patch.object(R, "need", lambda now: ((S, N), "missing")), mock.patch("cboe.chain", side_effect=RuntimeError("403")), \
             mock.patch("sys.argv", ["x"]), self.assertRaises(RuntimeError): R.main()    # red run, tried again an hour later

    def test_gate_line(self):
        out = io.StringIO()
        with mock.patch.object(R, "need", lambda now: ((S, N), "missing")), mock.patch("sys.argv", ["x", "--gate"]), mock.patch("sys.stdout", out): R.main()
        self.assertEqual(out.getvalue(), "need=yes\n")


if __name__ == "__main__":
    unittest.main()
