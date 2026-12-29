"""The payout engine against a second set of books written from the rule texts (reference_accounts.py): every event of every account, every dollar."""
import unittest
import numpy as np
from _util import ROOT                                            # noqa: F401  (puts the repo on the path)
import reference_accounts as R
from payout import audit as A, engine as E, strategies as S


def d(r, stop=100.0): return [stop, r * stop, min(r, 0) * stop, max(r, 0) * stop, max(-r, 0) * stop, 0.0]


SKIP = [E.NO_TRADE, 0, 0, 0, 0, 0]


def both(plan, rows, risk=400, news=None, **k):
    """One life in both versions. Checks that they agree and returns the events and the final cash."""
    t = np.array([SKIP if r is None else (r if isinstance(r, list) else d(r)) for r in rows], float); P = E.plans()[plan]; n = np.zeros(len(t), bool) if news is None else np.array(news, bool); i = np.arange(len(t)); deny = k.pop("deny", 0.0)
    o, tr = E.play(P, t, risk, t, risk, i[None, :], n, reliability=1.0, trace=True, deny=deny, **k); ev, cash = R.lives(P, t, t, risk, risk, i, n, arrives=1.0, refused=np.random.default_rng(0).random((1, len(t)))[0] < deny, **k)
    a = [E.EVENTS[int(x)] for x in tr[:, 5]]; assert a == ev, (a, ev); assert np.allclose(tr[:, 6], cash); assert E.books(o) < 1e-6; return a, cash[-1], o[0]


class Scenarios(unittest.TestCase):
    F = staticmethod(lambda plan: E.plans()[plan]["fee"])

    def test_evaluation_failure_and_repeated_attempts(self):
        ev, cash, o = both("mffu_builder_50k", [-1.0] * 11); self.assertEqual([i for i, e in enumerate(ev) if e == "eval_blown"], [4, 9]); self.assertAlmostEqual(cash, -3 * self.F("mffu_builder_50k"))

    def test_pass_then_a_new_account_that_starts_at_zero(self):
        ev, _, o = both("lucid_pro_50k", [8.0, -1.0, -1.0, -1.0, -1.0, -1.0]); self.assertEqual((ev[0], ev[5]), ("eval_pass", "funded_blown")); self.assertEqual(o[E.COLS.index("left_eval")], 3200)

    def test_trailing_limit(self):                                # +$1,600, so the limit rises to -$400: five losses of $400 end it
        ev, _, _ = both("lucid_pro_50k", [4.0] + [-1.0] * 10); self.assertEqual(ev.index("eval_blown"), 5)

    def test_the_limit_stops_100_above_the_start(self):
        ev, _, _ = both("mffu_builder_50k", [8.0, 5.0, 5.0] + [-1.0] * 5); self.assertEqual((ev[2], ev[7]), ("payout", "funded_blown")); self.assertEqual(ev[3:7], ["none"] * 4)      # $2,100 left, limit +$100

    def test_daily_loss_limit_is_never_planned_through(self): self.assertEqual(both("mffu_builder_50k", [-1.0], risk=1500)[2][E.COLS.index("trading")], -1000)

    def test_payout_split_and_buffer(self):
        ev, cash, _ = both("mffu_builder_50k", [8.0, 4.0, 4.0]); self.assertEqual(ev, ["eval_pass", "none", "payout"]); self.assertAlmostEqual(cash, 0.8 * 1100 - self.F("mffu_builder_50k"))

    def test_refused_payout_pays_nothing_and_closes_the_account(self):
        ev, cash, _ = both("mffu_builder_50k", [8.0, 4.0, 4.0, -1.0], deny=1.0); self.assertEqual(ev[2], "denied"); self.assertAlmostEqual(cash, -2 * self.F("mffu_builder_50k"))

    def test_inactivity_closes_a_funded_builder_account(self):
        ev, _, _ = both("mffu_builder_50k", [8.0] + [None] * 5); self.assertEqual(ev[-1], "idle_closed"); self.assertNotIn("idle_closed", both("mffu_builder_50k", [8.0, None, None, None, None, 1.0, None])[0])

    def test_five_payouts_finish_the_account(self): self.assertIn("finished", both("mffu_builder_50k", [8.0] + [3.0] * 25)[0])

    def test_no_money_no_new_account(self):
        f = self.F("mffu_builder_50k"); ev, cash, o = both("mffu_builder_50k", [-1.0] * 12, budget=1.5 * f); self.assertEqual(ev[5:], ["no_money"] * 7); self.assertAlmostEqual(cash, -f); self.assertEqual(o[E.COLS.index("broke_day")], 6)
        self.assertEqual(both("mffu_builder_50k", [-1.0] * 12, per_year=2)[0][10:], ["no_money"] * 2)

    def test_daily_plan_is_flat_on_news_days_when_funded(self):
        ev, _, o = both("lucid_daily_50k", [3.0, 3.0, 3.0, 8.0], news=[0, 0, 0, 1]); self.assertEqual(ev[2:], ["eval_pass", "none"]); self.assertEqual(o[E.COLS.index("end_balance")], 0)


class RealDays(unittest.TestCase):
    def test_every_event_agrees_on_every_plan(self):
        b = S.since(S.load(), "2022-01-01"); news = S.news_days(b[6]); T = S.table(["orb_100_5g", "orb_100_3g", "noise_band"], b); g = np.random.default_rng(5); n = len(b[6]); seen = set()
        for P in E.plans().values():
            for e, f, re, rf in (("orb_100_5g", "orb_100_3g", 750, 750), ("noise_band", "orb_100_5g", 500, 400)):
                for q in range(5):
                    i = E.journeys(np.arange(n), 1, int(g.integers(1e9)))[0]; m = dict(budget=float(g.integers(300, 3000)), per_year=float(g.integers(4, 30))); o, tr = E.play(P, T[e], re, T[f], rf, i, news, trace=True, deny=.2, seed=q, **m)
                    ev, h = R.lives(P, T[e], T[f], re, rf, i, news, refused=np.random.default_rng(q).random((1, len(i)))[0] < .2, **m); self.assertEqual([E.EVENTS[int(x)] for x in tr[:, 5]], ev); self.assertTrue(np.allclose(tr[:, 6], h)); self.assertLess(E.books(o), .01); seen |= set(ev)
        self.assertGreaterEqual(seen, {"eval_pass", "eval_blown", "payout", "funded_blown", "denied", "no_money"})

    def test_without_edge_the_payouts_come_from_losses_the_firm_absorbs(self):
        """A fair coin (no costs): trading makes nothing, yet cash is left because a lost account costs its fee and not its loss."""
        g = np.random.default_rng(3); t = np.array([d(3.0) if x else d(-1.0) for x in g.random(4000) < .25]); t = E.keep_edge(t, np.arange(4000), 0.0); w = A.purse(E.play("mffu_builder_50k", t, 400, t, 400, E.journeys(np.arange(4000), 4000, 2)))
        self.assertLess(abs(w["trading_result"]), 0.1 * w["losses_the_firm_absorbed"]); self.assertGreater(w["cash_to_you"], 0)      # small rest: the last loss is cut at the limit
        P = E.plans()["mffu_builder_50k"]; self.assertLess(E.play({**P, "fee": 3 * P["fee"]}, t, 400, t, 400, E.journeys(np.arange(4000), 1000, 2))[:, 2].mean(), 0)      # with a fair fee the money is gone

    def test_a_coin_trade_keeps_day_stop_and_target(self):
        b = S.since(S.load(), "2025-01-01"); T = S.table(["orb_100_5g"], b); c = A.coin(T, "orb_100_5g", 5, b, 1); np.testing.assert_allclose(c[:, 0], T["orb_100_5g"][:, 0]); self.assertGreater((c[:, 1] != T["orb_100_5g"][:, 1]).sum(), 20)


if __name__ == "__main__": unittest.main()
