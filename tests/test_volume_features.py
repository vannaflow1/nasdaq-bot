"""Lookahead test for tools/volume_features.py: no column for session i may change when later sessions change, the k_
(known-at-the-open) columns may not change when session i itself changes, and y_open30_* may only use the first 30
minutes of session i (plus earlier sessions)."""
import unittest
import numpy as np, pandas as pd
from _util import ROOT  # noqa: F401  (puts tools/ on sys.path)
import volume_features as VF


def bars(n=200, seed=0):
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 5e-4, (n, 390)); C = 5000 * np.exp(np.cumsum(r.ravel())).reshape(n, 390)
    O = np.c_[C[:, :1], C[:, :-1]]
    shape = 1 + 2 * np.abs(np.linspace(-1, 1, 390)) ** 2                       # U-shaped volume
    V = rng.poisson(200 * shape * np.exp(rng.normal(0, 0.3, (n, 1)))).astype(float)
    sym = np.array(["A"] * 100 + ["B"] * (n - 100))
    return O, C, V, [f"s{i:04d}" for i in range(n)], sym


class NoLookahead(unittest.TestCase):
    def test_future_sessions_never_change_the_past(self):
        O, C, V, ses, sym = bars(); base = VF.compute(O, C, V, ses, sym)
        for cut in (90, 150, 198):
            O2, C2, V2 = O.copy(), C.copy(), V.copy()
            C2[cut + 1:] *= 1.05; O2[cut + 1:] *= 1.05; V2[cut + 1:] *= 3
            pd.testing.assert_frame_equal(base.iloc[:cut + 1], VF.compute(O2, C2, V2, ses, sym).iloc[:cut + 1])

    def test_known_at_open_columns_ignore_the_session_itself(self):
        O, C, V, ses, sym = bars(seed=1); base = VF.compute(O, C, V, ses, sym)
        i = 150; C2, V2 = C.copy(), V.copy(); C2[i, 10:] *= 1.02; V2[i] *= 4
        new = VF.compute(O, C2, V2, ses, sym)
        for c in ("k_relvol5", "k_amihud20"):
            self.assertEqual(base[c].iloc[i], new[c].iloc[i], c)
            self.assertNotEqual(base[c].iloc[i + 1], new[c].iloc[i + 1], c)
        self.assertNotEqual(base.y_rth_relvol.iloc[i], new.y_rth_relvol.iloc[i])

    def test_open30_uses_only_the_first_30_minutes(self):
        O, C, V, ses, sym = bars(seed=2); base = VF.compute(O, C, V, ses, sym)
        i = 160; C2, V2 = C.copy(), V.copy(); C2[i, 30:] *= 1.03; V2[i, 30:] *= 5
        new = VF.compute(O, C2, V2, ses, sym)
        for c in ("y_open30_relvol", "y_open30_z"):
            self.assertEqual(base[c].iloc[i], new[c].iloc[i], c)

    def test_roll_window_is_blanked(self):
        O, C, V, ses, sym = bars(seed=3); t = VF.compute(O, C, V, ses, sym)
        self.assertTrue(t.y_rth_relvol.iloc[98:103].isna().all())
        self.assertTrue(t.y_rth_relvol.iloc[120:].notna().all())


if __name__ == "__main__":
    unittest.main()
