"""Planted faults for research/core/dataquality.py: every check must catch its fault and stay silent on clean data."""
import gzip, importlib.util, os, sys, tempfile, unittest
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_s = importlib.util.spec_from_file_location("dataquality", os.path.join(ROOT, "research", "core", "dataquality.py"))
Q = importlib.util.module_from_spec(_s); sys.modules["dataquality"] = Q; _s.loader.exec_module(Q)


def bars(start="2026-11-02", end="2026-11-10", seed=0):
    """Clean one-minute bars 07:00-15:59 Chicago with a volume jump at 08:30."""
    ts = pd.DatetimeIndex([d + pd.Timedelta(minutes=m) for d in pd.to_datetime(Q.trading_days(start, end)) for m in range(420, 960)])
    r = np.random.default_rng(seed); c = 25000 + np.cumsum(r.normal(0, 2, len(ts))); o = np.r_[c[0], c[:-1]]
    m = ts.hour * 60 + ts.minute
    return pd.DataFrame({"ts": ts, "open": o, "high": np.maximum(o, c) + 3, "low": np.minimum(o, c) - 3, "close": c,
                         "volume": np.where((m >= 510) & (m < 900), 5000, 500), "sym": "NQZ26"})


def names(f): return {x.check for x in f}


def stamps(day, first=580, last=955, step=15): return [pd.Timestamp(day) + pd.Timedelta(minutes=m) for m in range(first, last + 1, step)]


class Bars(unittest.TestCase):
    def setUp(self):
        self.b = bars(); self.i = self.b.index[self.b.ts == "2026-11-05 10:00"][0]

    def test_clean_bars_pass(self): self.assertEqual(Q.bar_checks(self.b, "clean"), [])

    def test_duplicate(self):
        b = pd.concat([self.b, self.b.iloc[[self.i]]]).sort_values("ts"); self.assertEqual(names(Q.check_timestamps(b)), {"duplicate_timestamp"})

    def test_out_of_order(self):
        b = self.b.copy(); b.loc[[5, 6], "ts"] = b.loc[[6, 5], "ts"].values; self.assertEqual(names(Q.check_timestamps(b)), {"out_of_order"})

    def test_off_minute_and_unreadable(self):
        b = self.b.copy(); b.loc[self.i, "ts"] += pd.Timedelta(seconds=17); b.loc[3, "ts"] = pd.NaT
        self.assertEqual(names(Q.check_timestamps(b)), {"off_minute_stamp", "bad_timestamp"})

    def test_missing_minutes(self):
        f = Q.check_session_bars(self.b.drop(range(self.i, self.i + 9))); self.assertEqual(names(f), {"missing_minutes"})
        self.assertIn("2026-11-05 (9 of 390 min)", f[0].examples)

    def test_missing_session(self):
        f = Q.check_session_bars(self.b[self.b.ts.dt.strftime("%m-%d") != "11-05"]); self.assertEqual((f[0].check, f[0].examples), ("missing_session", ["2026-11-05"]))

    def test_half_day_is_not_a_gap(self):
        b = bars("2026-11-25", "2026-11-30"); half = (b.ts >= "2026-11-27 12:00") & (b.ts < "2026-11-28"); self.assertEqual(Q.check_session_bars(b[~half]), [])

    def test_impossible_and_missing_price(self):
        b = self.b.copy(); b.loc[self.i, "high"] = b.low[self.i] - 1; b.loc[9, "close"] = np.nan; b.loc[12, ["open", "high", "low", "close"]] = 0.0
        self.assertEqual(names(Q.check_ohlc(b)), {"impossible_bar", "missing_price", "non_positive_price"})

    def test_volume(self):
        b = self.b.copy(); b.loc[self.i:self.i + 60, "volume"] = 0; b.loc[2, "volume"] = -1
        self.assertEqual(names(Q.check_volume(b)), {"negative_volume", "zero_volume"})

    def test_bad_print(self):
        b = self.b.copy(); b.loc[self.i, ["open", "high"]] = b.close[self.i] * 1.045
        f = Q.check_bad_prints(b); self.assertEqual(names(f), {"bad_print"}); self.assertEqual(f[0].count, 1)

    def test_real_move_is_not_a_bad_print(self):
        b = self.b.copy(); b.loc[self.i, "high"] += 300; b.loc[self.i, "close"] += 300; b.loc[self.i + 1:, ["open", "high", "low", "close"]] += 300
        self.assertEqual(Q.check_bad_prints(b), [])

    def test_zero_volume_jump(self):
        b = self.b.copy(); b.loc[self.i, ["open", "high", "low", "close"]] = b.close[self.i - 1] * 1.004; b.loc[self.i, "volume"] = 0
        self.assertEqual(names(Q.check_bad_prints(b)), {"zero_volume_jump"})

    def test_bad_print_uses_no_later_bar(self):
        b = self.b.copy(); b.loc[self.i, ["open", "high"]] = b.close[self.i] * 1.045
        self.assertEqual(Q.check_bad_prints(b.iloc[:self.i + 1])[0].examples, Q.check_bad_prints(b)[0].examples)

    def test_one_hour_shift(self):
        for h in (-1, 1): self.assertEqual(names(Q.check_session_clock(self.b.assign(ts=self.b.ts + pd.Timedelta(hours=h)))), {"session_clock"})

    def test_roll_in_and_out_of_session(self):
        b = self.b.copy(); b.loc[self.i:, "sym"] = "NQH27"; self.assertEqual(names(Q.check_contract_rolls(b)), {"roll_in_session"})
        b = self.b.copy(); b.loc[b.ts >= "2026-11-05", "sym"] = "NQH27"; self.assertEqual(names(Q.check_contract_rolls(b)), {"contract_roll"})


class Ratio(unittest.TestCase):
    def setUp(self):
        self.ref = 650 + np.cumsum(np.random.default_rng(1).normal(0, 2, 30)); self.px = self.ref * 41.1

    def test_clean_and_single_outlier(self):
        self.assertEqual(Q.check_ratio_shift(range(30), self.px, self.ref), [])
        p = self.px.copy(); p[15] *= 1.01; self.assertEqual(Q.check_ratio_shift(range(30), p, self.ref), [])

    def test_splice_found_once_and_causally(self):
        p = self.px.copy(); p[15:] *= 1.0104; f = Q.check_ratio_shift(range(30), p, self.ref)
        self.assertEqual((f[0].check, f[0].count), ("unlabelled_roll", 1)); self.assertTrue(f[0].examples[0].startswith("15 "))
        self.assertEqual(Q.check_ratio_shift(range(16), p[:16], self.ref[:16]), [])
        self.assertEqual(Q.check_ratio_shift(range(17), p[:17], self.ref[:17])[0].examples, f[0].examples)


class Calendar(unittest.TestCase):
    def test_known_days(self):
        for d in ("2026-04-03", "2026-07-03", "2026-11-26", "2026-12-25", "2025-01-09", "2021-12-24"): self.assertFalse(Q.is_trading_day(d), d)
        for d in ("2026-11-11", "2026-11-20", "2021-12-31", "2021-06-18"): self.assertTrue(Q.is_trading_day(d), d)
        for d in ("2026-11-27", "2026-12-24", "2025-07-03"): self.assertTrue(Q.is_half_day(d), d)
        self.assertFalse(Q.is_half_day("2026-07-03"))

    def test_missing_and_closed_days(self):
        d = Q.trading_days("2026-11-02", "2026-12-01"); self.assertEqual(Q.check_calendar(d), [])
        f = Q.check_calendar([x for x in d if x not in ("2026-11-11", "2026-11-20")] + ["2026-11-26"])
        self.assertEqual({x.check: x.examples for x in f}, {"missing_trading_day": ["2026-11-11", "2026-11-20"], "closed_market_day": ["2026-11-26"]})


class Chains(unittest.TestCase):
    def q(self): return pd.DataFrame({"bid": [0.0, 1.0, 2.0, 3.0], "ask": [0.05, 1.1, 2.1, 3.1]})

    def test_quotes(self):
        self.assertEqual(Q.check_quotes(self.q()), [])
        self.assertEqual(names(Q.check_quotes(self.q() * 0)), {"dead_chain"})
        q = self.q(); q.loc[1, "ask"] = 0.0; self.assertEqual(names(Q.check_quotes(q)), {"zero_ask"})
        q = self.q(); q.loc[1, "bid"] = 1.5; self.assertEqual(names(Q.check_quotes(q)), {"crossed_market"})
        q = self.q(); q.loc[1, "bid"] = -1; self.assertEqual(names(Q.check_quotes(q)), {"negative_quote"})
        self.assertEqual(names(Q.check_quotes(self.q().iloc[:0])), {"no_quotes"})

    def test_staleness(self):
        f = pd.Series(pd.to_datetime(["2026-12-09 09:36", "2026-12-09 09:51", "2026-12-09 10:06"])).dt.tz_localize("America/New_York"); u = f.dt.tz_convert("UTC")
        self.assertEqual(Q.check_staleness(f, u - pd.Timedelta(seconds=30)), [])
        self.assertEqual(names(Q.check_staleness(f, pd.Series([u[0]] * 3))), {"stale_quote", "repeated_quote"})
        self.assertEqual(names(Q.check_staleness(f, u + pd.Timedelta(hours=1))), {"quote_in_future"})
        self.assertEqual(names(Q.check_staleness(f, pd.Series([u[0], pd.NaT, u[2]]))), {"no_quote_time"})
        with self.assertRaises(ValueError): Q.check_staleness(f, u.dt.tz_localize(None))

    def test_schedule(self):
        c = lambda s, **k: names([x for x in Q.check_snapshot_schedule(s, **k) if x.severity != "info"]); day = "2026-12-10"
        self.assertEqual(c(stamps(day)), set())
        self.assertEqual(c(stamps(day, first=640)), {"late_first_snapshot"})
        self.assertEqual(c(stamps(day, last=740)), {"early_last_snapshot"})
        self.assertEqual(c([s for i, s in enumerate(stamps(day)) if i not in (5, 6)]), {"snapshot_gap"})
        self.assertEqual(c(stamps(day), days=[day, "2026-12-11"]), {"missing_day"})
        self.assertEqual(c(stamps("2026-12-24", last=780)), set())                # half day: 13:00 close
        self.assertEqual(c(stamps("2026-12-24")), {"outside_session"}); self.assertEqual(c(stamps("2026-12-25"), days=[]), {"outside_session"})

    def test_feed_delay_notes(self):
        f = Q.check_snapshot_schedule(stamps("2026-12-10", first=576, last=951)); self.assertEqual(names(f), {"close_not_covered", "preopen_content"})


class PointInTime(unittest.TestCase):
    def t(self, a, u): return pd.DataFrame({"available_at": pd.to_datetime(a), "used_at": pd.to_datetime(u)})

    def test_violation(self):
        self.assertEqual(Q.check_point_in_time(self.t(["2026-01-05 08:00", "2026-01-05 08:30"], ["2026-01-05 08:30"] * 2)), [])
        f = Q.check_point_in_time(self.t(["2026-01-05 08:00", "2026-01-05 08:31"], ["2026-01-05 08:30"] * 2))
        self.assertEqual((names(f), f[0].count), ({"used_before_available"}, 1))

    def test_unknown_and_mixed_zone(self):
        self.assertEqual(names(Q.check_point_in_time(self.t([None, "2026-01-05"], ["2026-01-06"] * 2))), {"unknown_availability"})
        d = self.t(["2026-01-05"], ["2026-01-06"]); d["used_at"] = d.used_at.dt.tz_localize("UTC")
        with self.assertRaises(ValueError): Q.check_point_in_time(d)
        with self.assertRaises(KeyError): Q.check_point_in_time(d.drop(columns="available_at"))

    def test_inputs(self):
        self.assertEqual(Q.check_inputs_present(["2026-11-12"], ["2026-11-12"]), [])
        self.assertEqual(Q.check_inputs_present(["2026-11-12", "2026-11-13"], ["2026-11-13"])[0].examples, ["2026-11-12"])


class EndToEnd(unittest.TestCase):
    def test_small_repo(self):
        with tempfile.TemporaryDirectory() as r:
            os.makedirs(os.path.join(r, "knowledge/data/archive")); os.makedirs(os.path.join(r, "knowledge/data/chains/QQQ/2026-11-05"))
            b = bars().drop(columns="sym"); i = b.index[b.ts == "2026-11-05 10:00"][0]; b.loc[i, ["open", "high"]] = b.close[i] * 1.045
            b.to_csv(os.path.join(r, "knowledge/data/archive/NQ_2026-11.csv.gz"), index=False)
            p = os.path.join(r, "knowledge/data/chains/QQQ/2026-11-05/0951.csv.gz")
            with gzip.open(p, "wt") as f: f.write("quote_ts,spot,bid,ask\n2026-11-05 12:33:27,640,0,0\n")
            with open(os.path.join(r, "qqq_closes.csv"), "w") as f: f.write("date,spot\n2026-11-03,640\n2026-11-04,641\n2026-11-06,642\n2026-11-09,642\n2026-11-10,642\n")
            before = {f: os.stat(os.path.join(d, f)).st_mtime_ns for d, _, fs in os.walk(r) for f in fs}
            R = Q.run(r); n = names(R.findings)
            self.assertTrue({"bad_print", "dead_chain", "stale_quote", "missing_trading_day"} <= n, n); self.assertFalse(R.ok)
            self.assertIn("ERROR", R.summary()); self.assertEqual(R.to_dict()["errors"], R.count("error"))
            self.assertEqual(before, {f: os.stat(os.path.join(d, f)).st_mtime_ns for d, _, fs in os.walk(r) for f in fs})


if __name__ == "__main__":
    unittest.main()
