import os, tempfile, unittest
import numpy as np, pandas as pd
from _util import ROOT
from research.core.ledger import Ledger
from research.domains.contracts import awards as W, study as C


def fake(jump=0.0, day1=0.0, seed=0, price=50.0, volume=2e4):
    """Made-up prices. jump = extra return overnight after a release, day1 = extra return from the next open to the close."""
    r = np.random.default_rng(seed); days = pd.bdate_range("2013-01-02", "2021-12-31"); e = C.events(); raw = {}; mo, md = r.normal(0, .004, len(days)), r.normal(0, .008, len(days))
    for t in ["SPY"] + sorted(e.ticker.unique()):
        s = 0 if t == "SPY" else .01; on = mo + r.normal(0, s / 2, len(days)); oc = md + r.normal(0, s, len(days))
        if t != "SPY": p = days.searchsorted(e.date[e.ticker == t], side="right"); p = np.unique(p[p < len(days)]); on[p] += jump; oc[p] += day1
        c = price * np.cumprod((1 + on) * (1 + oc)); raw[t] = pd.DataFrame({"adjOpen": c / (1 + oc), "adjClose": c, "close": price, "volume": volume}, index=days)
    return raw


class Contracts(unittest.TestCase):
    def test_owner_on_the_day_decides(self):
        for n, d, t in (("Sikorsky Aircraft Corp.", "2015-06-01", "RTX"), ("Sikorsky Aircraft Corp.", "2016-06-01", "LMT"), ("Raytheon Co.", "2019-01-02", "RTN"), ("Raytheon Co.", "2021-01-04", "RTX"),
                        ("L-3 Communications Corp.", "2015-01-05", "LLL"), ("L3Harris Technologies Inc.", "2020-01-06", "LHX"), ("Vertex Aerospace LLC", "2020-01-06", None), ("Bell Boeing Joint Project Office", "2016-01-05", None),
                        ("The Boeing Co.", "2016-01-05", "BA"), ("Emergent LLC", "2016-01-05", None), ("PAE Applied Technologies LLC", "2017-01-05", None), ("Harrison Smith Inc.", "2016-01-05", None)):
            self.assertEqual(W.ticker(n, d), t, (n, d))

    def test_no_reserved_years_and_no_prices_in_the_repo(self):
        self.assertLess(C.events().date.max(), pd.Timestamp("2022-01-01")); self.assertEqual(C.CUT, "2021-12-31")
        self.assertEqual(list(C.events().columns), ["date", "ticker", "usd"])
        allowed = {"NOTE.md", "DESIGN.md", "awards.py", "study.py", "events.csv", "results.json", "check.txt", "run.txt", "__pycache__"}
        self.assertLessEqual(set(os.listdir(os.path.join(ROOT, "research", "domains", "contracts"))), allowed)

    def test_entry_is_the_open_after_the_release(self):
        P = C.panel(fake(jump=.05)); _, b = C.big(C.size(P, C.events())); a = (P, b.pos.to_numpy(), b.col.to_numpy())
        self.assertGreater(C.series(*a, 1, False, overnight=True).mean(), 4); self.assertLess(abs(C.series(*a, 1, False).mean()), .1)     # the overnight jump cannot be earned
        P = C.panel(fake(day1=.02)); a = (P,) + a[1:]; self.assertAlmostEqual(C.series(*a, 1, False).mean(), 2, delta=.15)

    def test_costs_are_paid_once_in_and_once_out(self):
        P = C.panel(fake()); p, c = np.array([600]), np.array([5]); adv = P["adv"].iloc[599, 5]
        for hold in (1, 5, 20):
            gap = C.series(P, p, c, hold, False).sum() - C.series(P, p, c, hold, True).sum(); self.assertAlmostEqual(gap, 200 * float(C.cost(adv)), places=6)
            self.assertEqual(len(C.series(P, p, c, hold, True)), hold)
        two = C.series(P, np.array([600, 602]), np.array([5, 5]), 5, False).sum() - C.series(P, np.array([600, 602]), np.array([5, 5]), 5, True).sum(); self.assertAlmostEqual(two, 200 * float(C.cost(adv)), places=6)

    def test_size_uses_only_what_was_known(self):
        raw = fake(); e = C.events(); A = C.size(C.panel(raw), e); cut = pd.Timestamp("2018-01-02")
        for t in raw: raw[t].loc[raw[t].index > cut, "volume"] *= 50
        B = C.size(C.panel(raw), e); q = A.date <= cut; self.assertTrue(np.allclose(A.ratio[q], B.ratio[q], equal_nan=True)); self.assertFalse(np.allclose(A.ratio[~q], B.ratio[~q], equal_nan=True))

    def test_price_errors_stop_the_run(self):
        raw = fake(); self.assertEqual(C.suspicious(C.panel(raw)), []); d = raw["LMT"].index[900]
        raw["LMT"].loc[d, ["adjOpen", "adjClose"]] *= 1.6; self.assertEqual(C.suspicious(C.panel(raw))[0], f"LMT {d:%Y-%m-%d}")          # one bad print
        raw = fake(); raw["BA"].loc[raw["BA"].index >= d, ["adjOpen", "adjClose"]] /= 2; r = C.panel(raw)["raw"]["BA"].loc[d]
        self.assertEqual(bool(C.suspicious(C.panel(raw))), abs((1 + r) * 2 - 1) < .02)                                                   # a missed split
        with tempfile.TemporaryDirectory() as t:
            raw["LMT"].loc[d, ["adjOpen", "adjClose"]] *= 1.6; L = Ledger(os.path.join(t, "l.jsonl")); C.register(L)
            with self.assertRaises(SystemExit): C.run(raw, L, t, worlds=10)
            self.assertEqual(L.count()["with_result"], 0)

    def test_whole_run_on_made_up_prices(self):
        with tempfile.TemporaryDirectory() as d:
            for seed, kw, want in ((1, {}, False), (2, dict(jump=.01, day1=.02), True)):
                os.mkdir(os.path.join(d, str(seed))); L = Ledger(os.path.join(d, str(seed), "l.jsonl")); C.register(L); out, cal = C.run(fake(seed=seed, **kw), L, d, worlds=100)
                self.assertEqual(out["K1"]["passes"], want); self.assertEqual(out["L1"]["passes"], want); self.assertLess(cal["false_alarms_at_5%"], .15)
                with self.assertRaises(SystemExit): C.run(fake(seed=seed), L, d, worlds=10)                      # only once


if __name__ == "__main__": unittest.main()
