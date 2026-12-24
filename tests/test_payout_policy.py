import unittest
import numpy as np, pandas as pd
import _util                                                      # noqa: F401  (puts the repo and tools/ on the path)
import paper_replication as R, payout_forward as PF, payout_policy as PP

FLEX = {"mll": 2000, "lock_over_start": 100, "target": 3000, "eval_consistency": 0.4, "payout_days": 5, "day_min": 150, "payout_frac": 0.5,
        "caps": [2000], "min_req": 500, "split": 0.9, "payouts_to_live": 5}


def flat(n, level=20000.0):
    A = np.full((n, 390), level); return [A.copy() for _ in range(4)] + [np.ones((n, 390)), np.full(n, level)]


class Account(unittest.TestCase):
    def play(self, days, start_phase=None):
        return PP.simulate(PP.Playbook(FLEX, 1, 2.0, 1, 2000, 400.0), FLEX, [{2.0: d, PP.NO_CAP: d} for d in days], 0, 400.0, 146, reliability=1.0)

    def test_losing_account_is_blown_and_never_paid(self):
        cash, passed, used, first, paid = self.play([(-1.0, -1.0)] * 50)
        self.assertEqual((cash, passed, paid), (0.0, False, 0)); self.assertEqual(used, 5)          # 5 x $400 = the $2,000 loss limit

    def test_a_day_that_touches_the_floor_kills_the_account_even_if_it_recovers(self):
        cash, passed, used, *_ = self.play([(-1.0, -1.0)] * 4 + [(2.0, -1.0)] + [(2.0, 0.0)] * 50)
        self.assertEqual((cash, passed, used), (0.0, False, 5))

    def test_a_winner_passes_then_is_paid_half_the_profit_after_five_winning_days(self):
        cash, passed, used, first, paid = self.play([(1.0, 0.0)] * 13)                            # 8 days x $400 pass, 5 days = $2,000
        self.assertTrue(passed); self.assertEqual(first, None)
        cash, passed, used, first, paid = self.play([(1.0, 0.0)] * 14)
        self.assertEqual((cash, first, paid), (900.0, 13, 1))                                     # half of $2,000, 90% split

    def test_consistency_rule_blocks_a_pass_made_on_one_big_day(self):
        self.assertFalse(self.play([(5.0, 0.0), (2.5, 0.0)])[1])


class Best(unittest.TestCase):
    def test_without_an_edge_the_account_cannot_be_worth_more_than_its_loss_limit(self):
        x = np.array([[1.0, 0.0], [-1.0, -1.0]] * 50); s = PP.Solver(FLEX, {1.0: x}, [400.0, 800.0]).solve()
        self.assertLess(s.funded, FLEX["mll"] * FLEX["split"]); self.assertLess(s.value, s.funded); self.assertGreater(s.value, 0)

    def test_an_edge_makes_it_worth_more_and_a_handicap_less(self):
        v = [PP.Solver(FLEX, {1.0: np.array([[1.0, 0.0]] * w + [[-1.0, -1.0]] * (100 - w))}, [400.0]).solve().value for w in (45, 50, 55)]
        self.assertTrue(v[0] < v[1] < v[2])


class Rule(unittest.TestCase):
    def test_no_trade_when_nothing_moves_and_long_after_a_breakout(self):
        O, H, L, C, V, pc = flat(16)
        for i in range(15): C[i] *= 1.001                         # a normal day moves 0.1%
        self.assertEqual(R.band(O, H, L, C, V, pc), [])
        for A in (O, H, L, C): A[15, 100:] *= 1.01
        rows = R.band(O, H, L, C, V, pc); self.assertEqual([(r[0], r[1], r[2], r[3]) for r in rows], [(15, 1, 120, 389)])

    def test_the_decision_uses_only_closed_bars(self):
        rng = np.random.default_rng(0); O, H, L, C, V, pc = flat(20); C[:] = 20000 * np.exp(np.cumsum(rng.normal(0, 4e-4, C.shape), 1)); O[:, 1:] = C[:, :-1]
        H[:], L[:] = np.maximum(O, C), np.minimum(O, C); a = R.band(O, H, L, C, V, pc); C2, H2, L2 = C.copy(), H.copy(), L.copy()
        for A in (C2, H2, L2): A[19, 200:] = 1.0                  # rewrite the future of the last day
        b = R.band(O, H2, L2, C2, V, pc); cut = lambda q: [r[:3] for r in q if r[0] < 19 or r[2] <= 200]
        self.assertEqual(cut(a), cut(b)); self.assertGreater(len(a), 5)


class Design(unittest.TestCase):
    def account(self, rows, usd=100.0, intraday="", days=6, risk=500.0, **kw):
        import payout_design as D
        P = {**D.DAILY["lucid_daily_25k_intraday"], "intraday": intraday, **kw}; R_ = np.array(rows, float).T
        return D.run(P, 100.0, R_, R_, np.full(len(rows), usd), np.arange(days)[None] % len(rows), risk, risk, 0.25 * P["mll"] + P["buffer"])

    def test_steady_wins_pass_then_pay_only_above_the_buffer(self):
        v = self.account([(1, 0, 1, 0, 0)], days=6)                                 # $500 a day: passes on day 3, has $1,500 after day 6
        self.assertEqual((v["pass"], v["p_payout"]), (1.0, 0.0)); v = self.account([(1, 0, 1, 0, 0)], days=7)
        self.assertEqual((v["p_payout"], v["sessions_to_first_payout"]), (1.0, 7)); self.assertEqual(v["net_per_eval"], round(900 * 0.9 * 0.95 - 100))

    def test_intraday_trail_closes_an_account_that_end_of_day_rules_keep(self):
        day = [(0, 0, 2.5, 2.5, 0), (1, 0, 1, 0, 0)]                                # up $1,250, back to zero; then normal days
        self.assertEqual(self.account(day, days=8)["pass"], 1.0); self.assertEqual(self.account(day, intraday="both", days=8)["pass"], 0.0)


class Forward(unittest.TestCase):
    def test_contract_roll_gives_no_previous_close_and_short_days_are_skipped(self):
        def day(d, px, bars=390): t = pd.date_range(f"{d} 08:30", periods=bars, freq="min"); return pd.DataFrame({"ts": t, "open": px, "high": px, "low": px, "close": px, "volume": 1.0})
        o = PF.archive_sessions(pd.concat([day("2026-12-14", 100.0), day("2026-12-15", 102.0), day("2026-12-24", 102.0, 200), day("2026-12-28", 102.0)]))
        self.assertEqual(list(o[6]), ["2026-12-14", "2026-12-15", "2026-12-28"]); self.assertTrue(np.isnan(o[5][1])); self.assertEqual(o[5][2], 102.0)

    def test_verdict_waits_and_retires(self):
        self.assertIn("TESTING", PF.verdict([{"R": 0.1}] * 5)); self.assertIn("RETIRED", PF.verdict([{"R": -1.0}] * 12 + [{"R": 5.0}] * 200))


if __name__ == "__main__":
    unittest.main()
