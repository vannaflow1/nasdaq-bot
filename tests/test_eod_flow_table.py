"""Lookahead test for tools/eod_flow_table.py: no column for session i may change when later sessions change,
and the k_ (known-at-the-open) columns may not change when session i itself changes."""
import unittest
import numpy as np, pandas as pd
from _util import ROOT  # noqa: F401  (puts tools/ on sys.path)
import eod_flow_table as EF


def bars(n=300, seed=0):
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 3e-4, (n, 390)); C = 5000 * np.exp(np.cumsum(r.ravel())).reshape(n, 390)
    O = np.c_[C[:, :1], C[:, :-1]]; V = rng.integers(50, 500, (n, 390)).astype(float)
    sym = np.array(["NQH"] * 100 + ["NQM"] * 100 + ["NQU"] * (n - 100 - 100))
    return O, C, V, sym, [f"s{i:04d}" for i in range(n)]


class NoLookahead(unittest.TestCase):
    def test_future_sessions_never_change_the_past(self):
        O, C, V, sym, ses = bars(); base = EF.compute(O, C, V, sym, ses)
        for cut in (150, 220, 299):
            O2, C2, V2 = O.copy(), C.copy(), V.copy()
            C2[cut + 1:] *= 1.37; O2[cut + 1:] *= 1.37; V2[cut + 1:] *= 3
            new = EF.compute(O2, C2, V2, sym, ses)
            pd.testing.assert_frame_equal(base.iloc[:cut + 1], new.iloc[:cut + 1])

    def test_known_at_open_columns_ignore_the_session_itself(self):
        O, C, V, sym, ses = bars(seed=1); base = EF.compute(O, C, V, sym, ses)
        i = 250; C2, V2 = C.copy(), V.copy(); C2[i, 300:] *= 1.05; V2[i] *= 10
        new = EF.compute(O, C2, V2, sym, ses)
        for c in ("k_eod_beta120", "k_last30_vol_share20"):
            self.assertEqual(base[c].iloc[i], new[c].iloc[i])
        self.assertNotEqual(base.y_last30_return.iloc[i], new.y_last30_return.iloc[i])

    def test_roll_days_have_no_rest_of_day_return(self):
        O, C, V, sym, ses = bars(); t = EF.compute(O, C, V, sym, ses)
        self.assertTrue(np.isnan(t.y_rod_return.iloc[0])); self.assertTrue(np.isnan(t.y_rod_return.iloc[100]))
        self.assertTrue(np.isfinite(t.y_rod_return.iloc[101]))


if __name__ == "__main__":
    unittest.main()
