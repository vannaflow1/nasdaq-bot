"""The grader must accept a correct script, and must notice every way in which it can be wrong."""
import os, tempfile, unittest
import numpy as np, pandas as pd
from _util import ROOT
from tools import sim_check as C


def hm(m): return f"{m // 60:02d}:{m % 60:02d}:00"


def write_log(path, V, fid="F13", account="Sim101"):
    pd.DataFrame({"session": V.session, "account": account, "variant": fid, "entry_time_ct": [hm(m) for m in V.minute], "exit_time_ct": "14:59:00",
                  "side": np.where(V.side == 1, "LONG", "SHORT"), "contracts": 1, "entry": 1.0, "exit": 1.0, "stop_ticks": 80, "points_gross": 0.0, "R_after_costs": V.R}).to_csv(path, index=False)


class SimCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bars = C.archive(); cls.bars = cls.bars[cls.bars.ts < "2026-12-24"]; cls.V, cls.ready = C.volta("F13", cls.bars); cls.V1, _ = C.volta("F13", cls.bars, harsh=False)
    def run_with(self, V, **k):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "l.csv"); write_log(p, V, **k); return C.report("F13", C.read_log(p, "F13"), self.V, self.V1, self.ready)

    def test_perfect_script_passes(self):
        out, r = self.run_with(self.V); self.assertTrue(r["passed"], out); self.assertGreater(len(self.V), 50); self.assertIn("0 missing, 0 extra", out[1])

    def test_missing_extra_and_wrong_trades_fail(self):
        v = self.V.reset_index(drop=True); flip = v.copy(); flip.loc[5, "side"] *= -1; late = v.copy(); late.loc[5, "minute"] += 7; bad = v.copy(); bad.loc[5, "R"] += 0.06
        extra = pd.concat([v, v.iloc[[5]].assign(minute=871)])
        for x in (v.drop(5), flip, late, bad, extra): self.assertFalse(self.run_with(x)[1]["passed"])

    def test_sim_like_stops_are_explained_not_hidden(self):
        v = self.V1.copy(); out, _ = self.run_with(v); m = C.compare(v, self.V, self.V1, self.ready); self.assertLess(m.gap_1tick.max(), 1e-9); self.assertGreater(m.gap.max(), 0)

    def test_history_tests_and_other_accounts_do_not_count(self):
        for a in ("history", "Playback101", "LTF12345"): self.assertIsNone(self.run_with(self.V, account=a)[1])

    def test_quiet_days_count_only_when_the_log_shows_the_script_ran(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "l.txt"); quiet = next(d for d in self.ready if d not in set(self.V.session)) if set(self.ready) - set(self.V.session) else None
            busy = self.V.session.iloc[0]; days = [d for d in (quiet, busy) if d]
            open(p, "w").write("".join(f"{d} 16:00:01  Sim101  Volta {d} 09:00 CT check: close 1.00, band 0.90 .. 1.10 -> inside, no trade\n" for d in days) + "x  LTF123  Volta 2026-11-06 09:00 CT check: close 1\n")
            ran = C.running_days(p); self.assertEqual(ran, set(days)); none = self.V.iloc[:0][["session", "minute", "side", "R"]]
            out, r = C.report("F13", none, self.V, self.V1, self.ready, ran=ran)
            self.assertEqual(r["clean"], 1 if quiet else 0); self.assertFalse(r["passed"]); self.assertIn("missing in NinjaTrader", "\n".join(out))   # it ran on the busy day but traded nothing

    def test_exported_bars_find_their_time_zone(self):
        b = self.bars[(self.bars.ts >= "2026-12-08") & (self.bars.ts < "2026-12-12")]
        for shift in (6 * 60 + 1, 7 * 60 + 1, 1):                                                    # UTC, Luxembourg, Chicago; stamped at the bar's close; another contract = other price level
            with tempfile.TemporaryDirectory() as t:
                p = os.path.join(t, "x.txt"); x = b.copy(); x[["open", "high", "low", "close"]] *= 1.01
                with open(p, "w") as f: f.writelines(f"{(r.ts + pd.Timedelta(minutes=shift)):%Y%m%d %H%M%S};{r.open};{r.high};{r.low};{r.close};{int(r.volume)}\n" for r in x.itertuples())
                g = C.read_export(p, self.bars); m = g.merge(b, on="ts"); self.assertGreater(len(m), 0.95 * len(b)); self.assertLess((m.close_x / m.close_y - 1.01).abs().max(), 1e-6)


if __name__ == "__main__": unittest.main()
