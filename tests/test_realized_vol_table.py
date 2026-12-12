"""Lookahead test for tools/realized_vol_table.py: no column for session i may change when later sessions change, the
k_ (known-at-the-open) columns may not change when session i itself changes, and the jump test must find a planted jump."""
import unittest
import numpy as np, pandas as pd
from _util import ROOT  # noqa: F401  (puts tools/ on sys.path)
import realized_vol_table as RV


def bars(n=400, seed=0):
    rng = np.random.default_rng(seed)
    vol = np.exp(np.cumsum(rng.normal(0, 0.05, n)))[:, None] * 4e-4          # persistent daily vol
    r = rng.normal(0, 1, (n, 390)) * vol; C = 5000 * np.exp(np.cumsum(r.ravel())).reshape(n, 390)
    O = np.c_[C[:, :1], C[:, :-1]]
    return O, C, [f"s{i:04d}" for i in range(n)], rng.normal(-4.6, 0.3, n)


class NoLookahead(unittest.TestCase):
    def test_future_sessions_never_change_the_past(self):
        O, C, ses, li = bars(); base = RV.compute(O, C, ses, l_impl=li)
        for cut in (280, 330, 399):
            O2, C2, li2 = O.copy(), C.copy(), li.copy()
            C2[cut + 1:] *= np.linspace(1, 1.3, 390); O2[cut + 1:] *= 1.1; li2[cut + 1:] += 0.5
            new = RV.compute(O2, C2, ses, l_impl=li2)
            pd.testing.assert_frame_equal(base.iloc[:cut + 1], new.iloc[:cut + 1])

    def test_known_at_open_columns_ignore_the_session_itself(self):
        O, C, ses, li = bars(seed=1); base = RV.compute(O, C, ses, l_impl=li)
        i = 350; C2, li2 = C.copy(), li.copy(); C2[i, 200:] *= 1.03; C2[i, 100:150] *= 0.99; li2[i] += 1.0
        new = RV.compute(O, C2, ses, l_impl=li2)
        for c in ("k_cv_vol5", "k_cv_vol22", "k_harcj_vol", "k_rvfc_vol"):
            self.assertEqual(base[c].iloc[i], new[c].iloc[i], c)
        self.assertNotEqual(base.y_rv_vol.iloc[i], new.y_rv_vol.iloc[i])
        self.assertNotEqual(base.k_rvfc_vol.iloc[i + 1], new.k_rvfc_vol.iloc[i + 1])   # the close's l_impl is used next day

    def test_planted_jump_is_found(self):
        O, C, ses, li = bars(seed=2); C2 = C.copy(); C2[300, 200:] *= 1.02; O2 = np.c_[C2[:, :1], C2[:, :-1]]
        t = RV.compute(O2, C2, ses)
        self.assertEqual(t.y_jump_day.iloc[300], 1.0); self.assertGreater(t.y_jump_share.iloc[300], 0.5)
        self.assertLess(t.y_jump_day.mean(), 0.05)


if __name__ == "__main__":
    unittest.main()
