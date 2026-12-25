import json, os, tempfile, unittest
from datetime import datetime, timezone
import numpy as np, pandas as pd
from _util import ROOT
import outlook, range2 as R

FEAT = {"l_impl": -4.8, "l_rng": -4, "l_rng5": -4, "l_rng20": -4}


def archive(folder, days, seed=0, short=()):
    r = np.random.default_rng(seed)
    for mk in ("NQ", "ES", "YM", "RTY"):
        out = []
        for d in days:
            n = 200 if str(d.date()) in short else 390; t = pd.date_range(d + pd.Timedelta(hours=8, minutes=30), periods=n, freq="min"); c = 1000 * np.exp(np.cumsum(r.normal(0, 3e-4, n)))
            out.append(pd.DataFrame({"ts": t, "open": c, "high": c, "low": c, "close": c, "volume": 1}))
        pd.concat(out).to_csv(os.path.join(folder, f"{mk}_2026-11.csv.gz"), index=False)


class Range2(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = self.t.name; self.days = pd.bdate_range("2026-10-26", periods=30); archive(self.d, self.days)
        self.p, self.log = os.path.join(self.d, "p.csv"), os.path.join(self.d, "log.csv")
    def tearDown(self): self.t.cleanup()
    def preds(self, i): pd.DataFrame([{"date": str(self.days[j].date()), "next_date": str(self.days[j + 1].date()), "pred": .02, "actual": np.nan, "feat": json.dumps(FEAT)} for j in i]).to_csv(self.p, index=False)

    def test_forecast_uses_nothing_after_its_day(self):
        a = R.realized(self.d).iloc[25].to_numpy(); archive(self.d, self.days[:26]); np.testing.assert_allclose(a, R.realized(self.d).iloc[25].to_numpy())

    def test_live_flag_and_no_rewriting(self):
        self.preds([24, 25]); before = datetime(2026, 12, 1, 3, tzinfo=timezone.utc)                    # after the open of the first, before that of the second
        L, _ = R.update(before, self.d, self.p, self.log); self.assertEqual(L.live.tolist(), [str(self.days[j].date()) > "2026-11-30" for j in (25, 26)])
        first = open(self.log).read(); R.update(datetime(2026, 12, 9, tzinfo=timezone.utc), self.d, self.p, self.log); self.assertEqual(first, open(self.log).read())

    def test_half_day_gives_no_forecast(self):
        archive(self.d, self.days, short=(str(self.days[25].date()),)); self.preds([25]); self.assertEqual(len(R.update(None, self.d, self.p, self.log)[0]), 0)

    def test_message_is_never_about_an_old_day(self):
        self.preds([24]); L, P = R.update(None, self.d, self.p, self.log); self.assertIn("none for the next session", R.lines(L, P, "2027-01-01")[0]); self.assertIn("Second opinion", R.lines(L, P, "2026-11-01")[0])
        f = os.path.join(self.d, "s.json"); json.dump({"range2_pred": {"date": "2026-12-01", "pred": .02}}, open(f, "w"))
        self.assertEqual(outlook.second_opinion("2026-12-01", f), .02); self.assertIsNone(outlook.second_opinion("2026-12-02", f))

    def test_model_is_the_tested_one(self):
        m = json.load(open(R.MODEL)); d = json.load(open(os.path.join(ROOT, "knowledge", "frozen", "RV1_range_design.json")))
        self.assertEqual(m["features"], R.OPT + R.REAL); self.assertLess(m["trained"].split(" .. ")[1], "2026-02"); self.assertIn("NEW, separately labelled", d["if_pass"])


if __name__ == "__main__": unittest.main()
