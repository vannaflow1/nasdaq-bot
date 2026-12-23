import unittest
import numpy as np, pandas as pd
from math import erf, log, sqrt
from _util import ROOT
import chain_series as CS


def bs_delta(S, K, iv, T, call=True):
    d1 = (log(S / K) + 0.5 * iv * iv * T) / (iv * sqrt(T))
    n = 0.5 * (1 + erf(d1 / sqrt(2)))
    return n if call else n - 1


class Vanna(unittest.TestCase):
    def test_matches_finite_difference_of_delta(self):          # vanna = d(delta)/d(vol), same for calls and puts
        for S, K, iv, T in ((100, 105, 0.25, 0.1), (100, 90, 0.4, 0.02), (600, 600, 0.18, 1 / 365)):
            h = 1e-5
            for call in (True, False):
                fd = (bs_delta(S, K, iv + h, T, call) - bs_delta(S, K, iv - h, T, call)) / (2 * h)
                self.assertAlmostEqual(float(CS._vanna(S, K, iv, T)), fd, places=5)

    def test_unusable_inputs_are_nan(self):
        self.assertTrue(np.isnan(CS._vanna(100, 100, 0.0, 0.1)))
        self.assertTrue(np.isnan(CS._vanna(100, 100, 0.2, 0.0)))

    def test_time_left_to_ny_close(self):                          # 14:00 UTC in December = 09:00 New York -> 7 hours
        T = CS._years_left(["2026-12-10 14:00:00"], ["2026-12-10"])[0]
        self.assertAlmostEqual(T * 365 * 24, 7.0, places=6)
        self.assertAlmostEqual(CS._years_left(["2026-12-10 21:30:00"], ["2026-12-10"])[0] * 365 * 86400, 300.0)


class Delta(unittest.TestCase):
    def _chain(self):                                              # two snapshots, one call + one put, spot +2
        rows = []
        for ts, S, dc, dp in (("2026-12-10 15:00:00", 600.0, 0.50, -0.50), ("2026-12-10 15:15:00", 602.0, 0.60, -0.40)):
            rows.append(dict(quote_ts=pd.Timestamp(ts), spot=S, expiration="2026-12-11", cp="C", strike=600.0, delta=dc,
                             gamma=0.05, open_interest=10.0))
            rows.append(dict(quote_ts=pd.Timestamp(ts), spot=S, expiration="2026-12-11", cp="P", strike=600.0, delta=dp,
                             gamma=0.05, open_interest=20.0))
        return pd.DataFrame(rows)

    def test_exposure_and_flow(self):
        v = CS.delta_series(d=self._chain())
        self.assertAlmostEqual(v.net_delta_sh.iloc[0], 0.5 * 10 * 100 + 0.5 * 20 * 100)        # long calls + short puts
        self.assertAlmostEqual(v.net_gamma_sh.iloc[0], 0.05 * 10 * 100 - 0.05 * 20 * 100)
        self.assertTrue(np.isnan(v.hedge_flow_sh.iloc[0]))                                     # first snapshot of the day
        self.assertAlmostEqual(v.hedge_flow_sh.iloc[1], -((0.6 * 1000 + 0.4 * 2000) - 1500))
        self.assertAlmostEqual(v.gamma_flow_sh.iloc[1], -(-50.0) * 2.0)
        self.assertAlmostEqual(v.other_flow_sh.iloc[1], v.hedge_flow_sh.iloc[1] - v.gamma_flow_sh.iloc[1])

    def test_unmatched_strike_is_not_flow(self):                   # a strike appearing only in the 2nd snapshot adds exposure, not flow
        c = self._chain(); extra = c.iloc[[2]].copy(); extra["strike"] = 605.0
        a, b = CS.delta_series(d=c), CS.delta_series(d=pd.concat([c, extra]))
        self.assertAlmostEqual(a.hedge_flow_sh.iloc[1], b.hedge_flow_sh.iloc[1])
        self.assertNotAlmostEqual(a.net_delta_sh.iloc[1], b.net_delta_sh.iloc[1])


class VannaSpike(unittest.TestCase):
    def _v(self, vals, per_day=None):
        ts = pd.date_range("2026-12-01 15:00", periods=len(vals), freq="15min") if per_day is None else per_day
        return pd.DataFrame({"quote_ts": ts, "net_vanna_usd": vals})

    def test_no_lookahead_and_flag(self):
        rng = np.random.default_rng(0); x = np.cumsum(rng.normal(0, 1, 40)); x[30] += 50.0
        a = CS.add_vanna_spike(self._v(x), min_hist=10)
        self.assertTrue(a.vanna_spike.iloc[30]); self.assertTrue(np.isnan(a.vanna_spike_ratio.iloc[5]))
        y = x.copy(); y[35:] += 1000.0                                  # future change must not alter earlier rows
        b = CS.add_vanna_spike(self._v(y), min_hist=10)
        pd.testing.assert_series_equal(a.vanna_spike_ratio.iloc[:35], b.vanna_spike_ratio.iloc[:35])

    def test_first_snapshot_of_day_has_no_change(self):
        ts = pd.to_datetime(["2026-12-01 20:45", "2026-12-02 14:35", "2026-12-02 14:50"])
        a = CS.add_vanna_spike(self._v([1.0, 100.0, 103.0], per_day=ts))
        self.assertTrue(np.isnan(a.d_net_vanna_usd.iloc[1])); self.assertAlmostEqual(a.abs_d_vanna_usd.iloc[2], 3.0)
        self.assertFalse(a.vanna_spike.any())


if __name__ == "__main__":
    unittest.main()
