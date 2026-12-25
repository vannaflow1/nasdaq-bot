"""Faults the red team planted on 25 Dec 2026. Each one got through the first version."""
import json, os, shutil, subprocess, sys, tempfile, unittest
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research.core import stats as S
from research.core.ledger import Ledger, LedgerError


class Led(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp(); self.L = Ledger(os.path.join(self.d, "trials.jsonl"))
    def tearDown(self): shutil.rmtree(self.d)

    def test_lossy_git_merge_is_noticed(self):
        def git(where, *a): return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=where, capture_output=True, text=True)
        o, a, b = (os.path.join(self.d, x) for x in "oab")
        git(self.d, "init", "-q", "--bare", "-b", "main", o); git(self.d, "clone", "-q", o, a); git(a, "checkout", "-q", "-b", "main")
        Ledger(a + "/l/t.jsonl").register("d", "start"); git(a, "add", "."); git(a, "commit", "-qm", "0"); git(a, "push", "-q", "origin", "main")
        git(self.d, "clone", "-q", o, b)
        for w in (a, b):
            Ledger(w + "/l/t.jsonl").register_many([dict(domain="d", hypothesis=f"{w}{i}") for i in range(2)])
            git(w, "add", "."); git(w, "commit", "-qm", "x")
        self.assertEqual(git(a, "push", "-q", "origin", "main").returncode, 0)
        self.assertEqual(git(b, "pull", "-q", "--rebase", "-X", "theirs", "origin", "main").returncode, 0)
        self.assertRaises(LedgerError, Ledger(b + "/l/t.jsonl").verify)

    def test_cut_or_deleted_file(self):
        self.L.register("d", "one"); self.L.register("d", "two"); t = open(self.L.path).read()
        open(self.L.path, "w").write(t.split("\n")[0] + "\n"); self.assertRaises(LedgerError, self.L.verify)
        os.remove(self.L.path); self.assertRaises(LedgerError, self.L.verify)

    def test_unicode_line_breaks(self):
        self.L.register("d", "a\u2028b\u0085c\r\nd"); self.L.register("d", "next"); self.assertEqual(self.L.count()["registered"], 2)

    def test_impossible_results(self):
        i = self.L.register("d", "h", alternative="greater")
        for bad in (dict(n=0, p=.5), dict(n=50, p=0), dict(n=50, effect=-5, p=1e-9), dict(n=50, t=-3, p=.01)):
            with self.assertRaises(LedgerError): self.L.record(i, **bad)
        self.L.record(i, n=50, effect=-5, t=-3, p=.99); self.assertTrue(self.L.verify())


class Const(unittest.TestCase):
    def test_constant_and_infinite_data_refused(self):
        c, x = np.full(50, .1), np.random.default_rng(0).normal(size=50); inf = x.copy(); inf[3] = np.inf
        for f in (lambda: S.hac_mean(c), lambda: S.boot_mean(c), lambda: S.boot_regression(x, c), lambda: S.hac_regression(x, c),
                  lambda: S.boot_regression(c, x), lambda: S.hac_regression(2 * x + 1, x), lambda: S.boot_regression(2 * x + 1, x),
                  lambda: S.hac_mean(inf), lambda: S.boot_mean(inf)):
            self.assertRaises(ValueError, f)

    def test_small_scale_and_nan_still_work(self):
        x = np.random.default_rng(0).normal(size=60) * 1e-9; x[5] = np.nan
        self.assertEqual(S.hac_mean(x)["n"], 59); self.assertGreater(S.boot_mean(x)["p"], 0)


if __name__ == "__main__": unittest.main()
