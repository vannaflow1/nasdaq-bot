import json, os, unittest
import numpy as np, pandas as pd
from _util import ROOT
from research.core.ledger import Ledger
from research.domains.auctions import study as A
from research.domains.contracts import study as C
from research.domains.industries import study as I
from research.domains.news_days import study as N
from research.domains.news_days.fetch import HEAD, meeting


class Studies(unittest.TestCase):
    def test_reserved_years_are_not_in_the_repo(self):
        for d, f, c in (("auctions", "yields.csv", "Date"), ("auctions", "auctions.csv", "auction_date"), ("news_days", "fomc.csv", "date")):
            self.assertLess(pd.read_csv(os.path.join(ROOT, "research", "domains", d, "data", f), usecols=[c])[c].max(), "2022", f)

    def test_no_kenneth_french_raw_data_in_the_repo(self):          # its terms allow results, not copies of the data
        import subprocess
        files = subprocess.run(["git", "ls-files", "research"], cwd=ROOT, capture_output=True, text=True).stdout
        for bad in ("market.csv", "30_Industry", "industries.csv", "F-F_"): self.assertNotIn(bad, files)

    def test_ledger_is_intact_and_holds_every_published_result(self):
        L = Ledger(); self.assertTrue(L.verify()); T = L.trials().set_index("variant")
        for S, d in ((A, "auctions"), (N, "news_days"), (I, "industries"), (C, "contracts")):
            for k, x in json.load(open(os.path.join(ROOT, "research", "domains", d, "results.json")))["tests"].items():
                self.assertAlmostEqual(T.loc[S.name(k)].effect, x.get("effect_bp", x.get("mean_pct", x.get("mean_pct_per_day"))), places=2); self.assertAlmostEqual(T.loc[S.name(k)].p, x["p"], places=9)

    def test_fed_meeting_headings(self):
        for t, want in (("January 26-27 Meeting - 2010", ("2010-01-27", True)), ("April 30-May 1 Meeting - 2013", ("2013-05-01", True)),
                        ("Jan/Feb 31-1 Meeting - 2017", ("2017-02-01", True)), ("May 9 Conference Call - 2010", ("2010-05-09", False)),
                        ("March 15 (unscheduled) Meeting - 2020", ("2020-03-15", False)), ("March 17-18 (cancelled) Meeting - 2020", ("2020-03-18", False))):
            (text, y), = HEAD.findall(f"<h5>{t}</h5>"); self.assertEqual(meeting(text, int(y)), want)

    def test_industry_trades_use_the_next_period_and_pay_costs(self):
        r = np.random.default_rng(0); R = pd.DataFrame(r.normal(0, .05, (200, 30)), index=pd.date_range("1960-01-31", periods=200, freq="ME"))
        T = I.trade(R.shift(-1).fillna(0), R)                                                            # a signal that knows the future must win
        self.assertGreater(T.gross.mean(), 0.05); self.assertLess(abs(I.trade(R, R).gross.mean()), 0.01)  # noise must not
        self.assertTrue((T.net < T.gross).all()); w = I.weights(R); self.assertTrue(np.allclose(w.sum(1), 0) and np.allclose(np.abs(w).sum(1), 2))
        text = "x\n\n,A,B\n202111,1.00,-99.99\n202112,2.00,3.00\n202201,9.00,9.00\n\n Equal\n,A,B\n202111,7,7\n"
        P = I.parse(text, False); self.assertEqual(len(P), 2); self.assertTrue(np.isnan(P.iloc[0, 1])); self.assertAlmostEqual(P.iloc[1, 1], .03)

    def test_auction_legs_use_the_right_days(self):
        d = pd.bdate_range("2015-01-01", "2015-12-31"); y = pd.Series(1.0, d); y.iloc[100] = 1.05                   # one-day bump of 5 bp
        L = A.legs(pd.DataFrame({"SVENPY10": y}), 10); r = L.loc[d[100]]
        self.assertAlmostEqual(r.before, 5, places=6); self.assertAlmostEqual(r.after, -5, places=6); self.assertAlmostEqual(r.V, 10, places=6)


if __name__ == "__main__": unittest.main()
