"""The opening-candle simulation: safety promises in the C# file, the daily gap limit and the cost grader."""
import hashlib, os, re, shutil, subprocess, sys, tempfile, unittest
import numpy as np, pandas as pd
from _util import ROOT
from payout import forward as F, strategies as S
from tools import orb_sim_check as G

CS = open(os.path.join(ROOT, "ninjatrader", "VoltaOpeningCandle.cs"), encoding="utf-8").read(); HEAD = re.search(r'Header = "([^"]+)"', CS).group(1).split(",")


def row(i=0, **k):
    r = {h: "" for h in HEAD}; r.update(id=f"Far5R-{i}", session="2026-01-05", setting="Far5R", status="TRADE", side="LONG", contracts=1, entry=28000, entry_slippage=.5, exit_slippage=.5, commission_usd=1.0, fees_usd=1.0, gross_points=-21, risk_points=20, exit_reason="stop"); r.update(k); return r


class Script(unittest.TestCase):
    def test_it_can_only_trade_one_micro_on_a_simulator(self):
        self.assertIn('if (provider != "Simulator") return', CS); self.assertIn("Contracts = 1,", CS); self.assertEqual(len(re.findall(r"= d\.Side > 0 \? EnterLong\(Contracts, EntryName\) : EnterShort\(Contracts, EntryName\)", CS)), 1)
        for word in ("CreateOrder", "Account.All", ".Submit(", "AtmStrategy", "EnterLongLimit"): self.assertNotIn(word, CS)

    def test_settings_are_the_frozen_ones(self):
        self.assertIn('StopShare = s == Setting.Half15R || s == Setting.Half5R ? 0.5 : 1.0; TargetR = s == Setting.Half15R ? 15 : s == Setting.Far3R ? 3 : 5;', CS); self.assertEqual(G.RULE, {"Half15R": (.5, 15.), "Far5R": (1., 5.), "Far3R": (1., 3.), "Half5R": (.5, 5.)})

    @unittest.skipUnless(shutil.which("mcs") and shutil.which("mono"), "no C# compiler (Mono) on this machine")
    def test_same_trades_as_python_and_all_guards(self):
        r = subprocess.run(["bash", os.path.join(ROOT, "ninjatrader", "test", "run_opening_candle.sh")], capture_output=True, text=True, timeout=900, env=dict(os.environ, PYTHON=sys.executable)); self.assertEqual(r.returncode, 0, r.stdout[-4000:] + r.stderr[-2000:])


class Limit(unittest.TestCase):
    def test_one_number_gives_the_same_days_as_the_rank(self):
        b = S.since(S.load(), "2022-01-01"); g = S.gap_size(b); k = S.gap_rank(b); n = 0
        for i in range(300, len(g)):
            if np.isfinite(g[i]): n += 1; self.assertEqual(g[i] < F.gap_limit(g[:i]), k[i] <= 1 / 3, b[6][i])
        self.assertGreater(n, 500)


class Grader(unittest.TestCase):
    def test_cost_is_slippage_plus_fees(self): t = G.costs(pd.DataFrame([row()])); self.assertAlmostEqual(t.cost.iloc[0], 2.0); self.assertAlmostEqual(t.cost_bp.iloc[0], 2 / 2.8)

    def test_no_fees_booked_means_the_assumed_fee(self): t = G.costs(pd.DataFrame([row(commission_usd=0, fees_usd=0)])); self.assertAlmostEqual(t.cost.iloc[0], 1.75); self.assertTrue(t.fee_assumed.iloc[0])

    def test_verdicts(self):
        f = lambda n, s: G.grade(G.costs(pd.DataFrame([row(i, entry_slippage=s) for i in range(n)])))["verdict"]
        self.assertTrue(f(39, .5).startswith("TOO EARLY")); self.assertEqual((f(40, .5), f(40, 3.0), f(40, 5.0)), ("ENCOURAGING", "INCONCLUSIVE", "STOP AND REWORK"))

    def test_differences_get_a_reason(self):
        b = S.since(S.load(), "2024-06-01"); t = S.opening_candle(b, 1.0, 5.0); O, H, L, C = b[:4]; f = [i for i in np.where(t[:, 0] < 1e8)[0] if t[i, 1] == -t[i, 0]][-3:]; no = [i for i in range(len(O)) if t[i, 0] > 1e8][-1]; rows = []
        def day(i, **k): return row(i, session=str(b[6][i]), candle_open=O[i, 0], candle_high=H[i, :5].max(), candle_low=L[i, :5].min(), candle_close=C[i, 4], side="LONG" if C[i, 4] > O[i, 0] else "SHORT", gross_points=t[i, 1] * O[i, 5] / S.LEVEL, **k)
        rows = [day(f[0]), day(f[1], exit_reason="time"), day(f[2], exit_reason="emergency", anomalies="no working stop"), {**day(no), "status": "NO_TRADE", "reason": "small gap (x)"}, {**day(f[0]), "id": "a", "status": "NO_TRADE", "reason": "bar is 40 seconds old"}, {**day(f[0]), "id": "b", "candle_high": H[f[0], :5].max() + 9}]
        self.assertEqual(G.compare(pd.DataFrame(rows), b)["class"].tolist(), ["SAME", "FILL ORDER", "PLATFORM", "SAME", "PLATFORM", "DATA"])


if __name__ == "__main__": unittest.main()
