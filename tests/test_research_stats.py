"""Global trial ledger + research statistics. Prints its measured rates.  python -m unittest tests.test_research_stats -v"""
import json, math, os, sys, tempfile, unittest
import numpy as np
from scipy import stats as st
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research.core import stats as RS
from research.core.ledger import Ledger, LedgerError


class TestLedger(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.L = Ledger(os.path.join(self.d.name, "t.jsonl"))

    def tearDown(self): self.d.cleanup()

    def read(self):
        with open(self.L.path) as f: return f.read().splitlines()

    def write(self, lines):
        with open(self.L.path, "w") as f: f.write("\n".join(lines) + "\n")

    def test_order_and_no_edits(self):
        L = self.L
        with self.assertRaises(LedgerError): L.record("nope", n=10, p=0.01)             # result before registration
        t = L.register("macro", "Curve slope predicts bonds", "20d")
        with self.assertRaises(LedgerError): L.register("Macro", "curve  slope predicts BONDS", "20d")   # same test again
        with self.assertRaises(LedgerError): L.record(t, n=10, p=1.2)
        with self.assertRaises(LedgerError): L.record(t, n=10, p=float("nan"))
        with self.assertRaises(LedgerError): L.record(t, n=10)                          # finished without a p-value
        L.record(t, n=100, effect=0.1, se=0.05, t=2, p=0.04)
        with self.assertRaises(LedgerError): L.record(t, n=100, p=0.001)                # second result
        r = L.trials().iloc[0]
        self.assertEqual((r.p, r.status), (0.04, "done")); self.assertLess(r.preregistered_at, r.date)

    def test_failed_batch_writes_nothing(self):
        ids = self.L.register_many([dict(domain="d", hypothesis="h", variant=str(i)) for i in range(3)])
        with self.assertRaises(LedgerError): self.L.record_many([dict(id=ids[0], n=5, p=0.5), dict(id="x", n=5, p=0.5)])
        self.assertEqual(self.L.count()["with_result"], 0)

    def test_count_includes_unreported_and_legacy(self):
        L = self.L; ids = L.register_many([dict(domain="d", hypothesis="h", variant=str(i)) for i in range(4)])
        L.record(ids[0], n=50, p=0.001); L.record(ids[1], status="abandoned"); L.add_legacy("price", 1000, "old search")
        with self.assertRaises(LedgerError): L.add_legacy("price", 1000, "Old search")
        self.assertEqual(L.count(), {"registered": 4, "with_result": 2, "open": 2, "legacy": 1000, "total": 1004})
        C = RS.correct_ledger(L); self.assertEqual(len(C), 1); self.assertEqual(C.m[0], 1004); self.assertFalse(C.discovery[0])

    def test_tampering_is_found(self):
        L = self.L; ids = L.register_many([dict(domain="d", hypothesis="h", variant=str(i)) for i in range(4)])
        L.record(ids[0], n=5, p=0.5); head = L.head(); good = self.read(); self.assertTrue(L.verify(head))
        e = json.loads(good[4]); e["p"] = 0.001
        for bad in (good[:4] + [json.dumps(e, sort_keys=True)], good[:1] + good[2:], [good[1], good[0]] + good[2:]):
            self.write(bad)
            with self.assertRaises(LedgerError): L.verify()
            with self.assertRaises(LedgerError): L.register("d", "new", "x")            # a broken ledger accepts nothing
        self.write(good[:3]); self.assertRaises(LedgerError, L.verify)  # a cut tail: found through events/
        with self.assertRaises(LedgerError): L.verify(head)


class TestFormulas(unittest.TestCase):
    def test_by_matches_statsmodels(self):
        from statsmodels.stats.multitest import multipletests
        p = np.random.default_rng(0).random(200) ** 3
        np.testing.assert_allclose(RS.benjamini_yekutieli(p), multipletests(p, method="fdr_by")[1])
        np.testing.assert_allclose(RS.benjamini_yekutieli(p, 500)[:200], multipletests(np.r_[p, np.ones(300)], method="fdr_by")[1][:200])

    def test_expected_max(self):
        z = np.random.default_rng(1).standard_normal((4000, 1000)).max(1)
        self.assertAlmostEqual(RS.expected_max_z(1000), z.mean(), delta=0.03)
        self.assertAlmostEqual((z > RS.max_z_threshold(1000)).mean(), 0.05, delta=0.012)
        self.assertAlmostEqual(float(RS.deflated_p(st.norm.sf(RS.max_z_threshold(1000)), 1000)), 0.05, places=6)

    def test_regression_point_estimates_and_mean(self):
        import statsmodels.api as sm
        rng = np.random.default_rng(2); X = rng.normal(size=(400, 2)); y = 1 + X @ [0.5, 0] + rng.normal(size=400)
        r = RS.hac_regression(y, X); f = sm.OLS(y, sm.add_constant(X)).fit()
        np.testing.assert_allclose(r.effect, f.params); np.testing.assert_allclose(r.se, f.bse, rtol=0.35)
        a, b = RS.hac_mean(y), RS.hac_regression(y, np.arange(400.0) - 199.5).loc["const"]
        self.assertAlmostEqual(a["effect"], b.effect)
        with self.assertRaises(ValueError): RS.hac_regression(y, np.ones(400))

    def test_mde_and_power_agree(self):
        self.assertAlmostEqual(RS.power_at(RS.mde(0.3), 0.3), 0.8, places=3)


class TestCalibration(unittest.TestCase):
    """The point of the module: known truth in, measured error rates out."""
    N = 500

    def test_false_positives_mean(self):
        for phi, tol in ((0.0, 0.02), (0.3, 0.02), (0.6, 0.025), (0.9, 0.08)):   # 0.9 = KNOWN LIMIT: about 10% instead of 5%
            mk = lambda r: RS.ar1(self.N, phi, r)
            naive = RS.calibrate(lambda x: st.ttest_1samp(x, 0).pvalue, mk, 2000)["rate"]
            hac = RS.calibrate(lambda x: RS.hac_mean(x)["p"], mk, 2000)["rate"]
            bo = RS.calibrate(lambda x: RS.boot_mean(x, reps=299)["p"], mk, 1000)["rate"]
            print(f"\n[mean, null, n={self.N}, AR {phi}] false positives at 5%: plain t {naive:.3f} | HAC {hac:.3f} | bootstrap {bo:.3f}", end="")
            self.assertLess(abs(hac - 0.05), tol)
            self.assertLess(abs(bo - 0.05), tol + 0.005)
            if phi >= 0.6: self.assertGreater(naive, 0.2)

    def test_false_positives_regression(self):
        mk = lambda r: (RS.ar1(self.N, 0.6, r), RS.ar1(self.N, 0.6, r))
        hac = RS.calibrate(lambda d: RS.hac_regression(*d).p.iloc[1], mk, 2000)["rate"]
        bo = RS.calibrate(lambda d: RS.boot_regression(*d, reps=299)["p"], mk, 1000)["rate"]
        ols = RS.calibrate(lambda d: st.linregress(d[1], d[0]).pvalue, mk, 2000)["rate"]
        print(f"\n[slope, null, n={self.N}, AR 0.6 both] false positives at 5%: plain OLS {ols:.3f} | HAC {hac:.3f} | bootstrap {bo:.3f}", end="")
        self.assertLess(abs(hac - 0.05), 0.025); self.assertLess(abs(bo - 0.05), 0.025)

    def test_power_planted_mean(self):
        phi = 0.3; se = math.sqrt((1 + phi) / (1 - phi) / self.N); d = RS.mde(se)      # true standard error of the mean
        r = {k: RS.calibrate(lambda x: RS.hac_mean(x)["p"], lambda g: RS.ar1(self.N, phi, g) + k * d, 2000)["rate"] for k in (0.5, 1, 1.5)}
        b = RS.calibrate(lambda x: RS.boot_mean(x, reps=299)["p"], lambda g: RS.ar1(self.N, phi, g) + d, 1000)["rate"]
        print(f"\n[mean, planted, n={self.N}, AR {phi}] MDE {d:.3f} sd. Power HAC: " + ", ".join(
            f"{k}x {v:.3f} (theory {RS.power_at(k * d, se):.3f})" for k, v in r.items()) + f" | bootstrap 1x {b:.3f}", end="")
        self.assertLess(abs(r[1] - 0.8), 0.06); self.assertLess(r[0.5], r[1]); self.assertLess(r[1], r[1.5])

    def test_whole_ledger(self):
        """20 ledgers of 200 correlated trials, 10 real effects each: full pipeline, false-discovery rate and power."""
        fdr, found, any_null, raw = [], [], [], []
        for w in range(20):
            g = np.random.default_rng(100 + w); common = RS.ar1(self.N, 0.3, g)
            with tempfile.TemporaryDirectory() as d:
                L = Ledger(os.path.join(d, "t.jsonl")); ids = L.register_many([dict(domain="sim", hypothesis="h", variant=str(i)) for i in range(200)])
                res = []
                for i, t in enumerate(ids):
                    x = math.sqrt(0.3) * common + math.sqrt(0.7) * RS.ar1(self.N, 0.3, g) + (0.35 if i < 10 else 0)
                    h = RS.hac_mean(x); res.append(dict(id=t, **{k: h[k] for k in ("n", "effect", "se", "t", "p")}))
                L.record_many(res); C = RS.correct_ledger(L)
            real = C.variant.astype(int) < 10; hit = C.discovery
            fdr.append((hit & ~real).sum() / max(hit.sum(), 1)); found.append((hit & real).sum() / 10)
            any_null.append((C.beats_luck & ~real).any()); raw.append(((C.p <= 0.05) & ~real).sum())
        print(f"\n[ledger, 20 x 200 correlated trials, 10 real at 0.35 sd] BY: false-discovery rate {np.mean(fdr):.3f}, real effects found {np.mean(found):.3f} | "
              f"luck threshold: ledgers with a false hit {np.mean(any_null):.2f} | uncorrected: {np.mean(raw):.1f} false hits per ledger", end="")
        self.assertLessEqual(np.mean(fdr), 0.06); self.assertGreater(np.mean(found), 0.7)


if __name__ == "__main__":
    unittest.main()
