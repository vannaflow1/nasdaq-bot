import os, tempfile, unittest
import numpy as np, pandas as pd
from _util import ROOT
import families as F, redfolder as R, sealed
from tools import bad_days as B

T = pd.date_range("2026-11-02 08:30", "2026-11-02 14:59", freq="min")


def store(folder, change=None):
    for i, mk in enumerate(("NQ", "ES", "YM", "RTY")):
        c = (i + 1) * 1000 * np.exp(np.cumsum(np.random.default_rng(0).normal(0, 2e-4, len(T))))
        d = pd.DataFrame({"ts": T, "open": c, "high": c, "low": c, "close": c, "volume": 1})
        if change: d = change(mk, d)
        d.to_csv(os.path.join(folder, f"{mk}_2026-11.csv.gz"), index=False)
    return B.excluded("NQ", folder)


class BadDays(unittest.TestCase):
    def run_with(self, change=None):
        with tempfile.TemporaryDirectory() as f: return store(f, change)

    def test_clean_day_and_real_moves_stay(self):
        def crash(mk, d): d.loc[200:, ["open", "high", "low", "close"]] *= 0.96; return d              # every market falls together
        def gap_down(mk, d): d = crash(mk, d); return d.drop(range(192, 200))                            # after a gap, and it stays there
        for c in (None, crash, gap_down): self.assertEqual(self.run_with(c), {})

    def test_roll_is_found_but_a_spike_is_not_a_roll(self):
        def roll(mk, d): d.loc[(d.index >= 120) & (mk == "NQ"), ["open", "high", "low", "close"]] *= 1.01; return d
        def spike(mk, d): d.loc[(d.index == 120) & (mk == "NQ"), ["open", "high", "low", "close"]] *= 1.01; return d
        self.assertIn("contract roll", self.run_with(roll)["2026-11-02"]); self.assertEqual(self.run_with(spike), {})

    def test_false_price_after_a_gap(self):
        def false(mk, d): d.loc[300, ["open", "high"]] *= 1.04; return d.drop(range(291, 300))
        self.assertIn("false price", self.run_with(false)["2026-11-02"])

    def test_the_two_known_days_and_only_those(self):
        self.assertEqual([d for d in B.excluded() if d < "2026-12-25"], ["2026-10-30", "2026-12-14"])

    def test_both_numbers_are_kept_and_disagreement_decides_nothing(self):
        dec, st = F.with_bad_days("CONFIRMED", {"n": 60, "edge": .2}, "CONTINUE", {"n": 64, "edge": .1}, {"2026-10-30": "x"})
        self.assertEqual(dec, "CONTINUE"); self.assertEqual(st["all_days"]["n"], 64); self.assertIn("disagree", st)
        self.assertEqual(F.with_bad_days("STOPPED (futility)", {}, "STOPPED (futility)", {}, {})[0], "STOPPED (futility)")


class Looks(unittest.TestCase):
    def test_a_lucky_day_between_two_looks_does_not_confirm(self):
        import json
        d = json.load(open(os.path.join(ROOT, "knowledge", "frozen", "F13_forward_design.json")))
        t = pd.DataFrame({"session": [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(100)], "k": 0, "R": 0.1})
        old = sealed.edge_days
        try:
            sealed.edge_days = lambda T, **k: {"z": 9.0 if len(T) > 60 else 1.0}                         # strong only after trade 60
            dec, st = sealed.forward_decision_v3(t, d); self.assertGreater(st["z"], st["boundary"]); self.assertEqual(dec, "CONTINUE")
            sealed.edge_days = lambda T, **k: {"z": 9.0}
            self.assertEqual(sealed.forward_decision_v3(t, d)[0], "CONFIRMED")
        finally: sealed.edge_days = old


class RedDays(unittest.TestCase):
    def test_speeches_are_not_fed_decisions(self):
        old = R.DAYS
        with tempfile.TemporaryDirectory() as f:
            R.DAYS = os.path.join(f, "d.csv")
            try:
                e = lambda day, t: {"title": t, "country": "USD", "impact": "High", "date": f"2026-12-{day}T14:00:00-05:00"}
                R.remember([e("08", "FOMC Member Smith Speaks"), e("09", "Federal Funds Rate"), e("10", "CPI m/m")])
                d = pd.read_csv(R.DAYS).set_index("session")
            finally: R.DAYS = old
        self.assertEqual(d.k_red_any.tolist(), [0, 0, 1, 1, 0]); self.assertEqual(d.k_fomc_day.tolist(), [0, 0, 1, 0, 0])


if __name__ == "__main__": unittest.main()
