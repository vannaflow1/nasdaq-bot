"""Volta 5's judge: the account rules, the trades and the frozen paper test."""
import hashlib, json, os, tempfile, unittest
import numpy as np
from _util import ROOT
from payout import engine as E, forward as F, score as C, strategies as S


def day(r, risk=100.0):                                           # one day that ends at r times the risk, no costs
    return [risk, r * risk, min(r, 0) * risk, max(r, 0) * risk, max(-r, 0) * risk, 0.0]


def life(plan, rs, risk=400, **k):                                # stop 100 points = $200 a contract, so $400 = 2 contracts
    t = np.array([day(r) for r in rs]); return E.play(plan, t, risk, t, risk, np.arange(len(rs))[None, :], reliability=1.0, trace=True, **k)


class Accounts(unittest.TestCase):
    def test_loser_is_blown_at_the_loss_limit_and_the_next_account_costs_a_fee(self):
        o, tr = life("lucid_flex_50k", [-1.0] * 6); fee = E.plans()["lucid_flex_50k"]["fee"]
        self.assertEqual(tr[:, 4].tolist(), [0, 0, 0, 0, 1, 0]); self.assertAlmostEqual(o[0, 2], -2 * fee); self.assertEqual(o[0, 7], 2)

    def test_best_day_rule_blocks_flex_but_not_pro_and_builder(self):
        for plan, passed in (("lucid_flex_50k", 0), ("lucid_pro_50k", 1), ("mffu_builder_50k", 1)): self.assertEqual(life(plan, [8.0, 0.0])[0][0, 8], passed, plan)

    def test_flex_pays_half_the_profit_after_five_winning_days(self):
        o, _ = life("lucid_flex_50k", [1.0] * 8 + [1.0] * 5); self.assertAlmostEqual(o[0, 2] + 89.9, 0.9 * 1000); self.assertEqual(o[0, 6], 13)

    def test_buffer_plans_keep_the_buffer_and_check_the_best_day(self):
        o, tr = life("mffu_builder_50k", [8.0] + [2.0, 2.0, 2.0, 2.0]); self.assertAlmostEqual(o[0, 2] + E.plans()["mffu_builder_50k"]["fee"], 0.8 * 1100); self.assertAlmostEqual(tr[-1, 2], 2100)      # $3,200 - $2,100
        self.assertEqual(life("mffu_builder_50k", [8.0, 8.0, 0.0])[0][0, 5], 0)                # one day made everything: no payout

    def test_daily_plan_trails_open_profit(self):
        win = np.array(day(8.0)); give = np.array([100.0, 0.0, 0.0, 600.0, 600.0, 0.0]); t = np.array([day(2.5)] * 3 + [win, give]); g = lambda p: E.play(p, t, 400, t[[4] * 5], 400, np.arange(5)[None, :], reliability=1.0, trace=True)[1]
        self.assertTrue(g("lucid_daily_50k")[:, 4].any()); self.assertFalse(g("mffu_builder_50k")[:, 4].any())

    def test_daily_loss_limit_caps_the_contracts(self):
        self.assertEqual(life("mffu_builder_50k", [-1.0], risk=1500)[1][0, 0], -1000); self.assertEqual(life("lucid_pro_50k", [-1.0], risk=1500)[1][0, 0], -1400)

    def test_costs_count_as_risk(self):
        t = np.array(day(-1.0)); t[5] = 2.0; o, tr = E.play("lucid_pro_50k", t[None, :], 400, t[None, :], 400, np.zeros((1, 1), int), trace=True); self.assertEqual(tr[0, 0], -204)

    def test_two_strategies_share_the_contract_limit(self):
        a = np.array([[5.0, 5.0, 0, 5.0, 0, 0]]); o, tr = E.play("lucid_pro_50k", [a, a], [500, 500], [a, a], [500, 500], np.zeros((1, 1), int), trace=True); self.assertEqual(tr[0, 0], 40 * 2 * 5)


class Edge(unittest.TestCase):
    def test_no_edge_means_exactly_nothing_on_average(self):
        g = np.random.default_rng(1); t = np.array([day(r) for r in g.choice([-1.0, 3.0], 400, p=[.6, .4])]); t[:, 5] = 2; z = E.keep_edge(t, np.arange(400), 0.0); self.assertAlmostEqual(np.mean((z[:, 1] - z[:, 5]) / (z[:, 0] + z[:, 5])), 0.0)

    def test_more_edge_is_never_worse(self):
        g = np.random.default_rng(2); t = np.array([day(r) for r in g.choice([-1.0, 2.0], 600, p=[.6, .4])]); i = E.journeys(np.arange(600), 150, 1); m = [E.play("mffu_builder_50k", E.keep_edge(t, np.arange(600), s), 400, E.keep_edge(t, np.arange(600), s), 400, i)[:, 2].mean() for s in (0, .5, 1)]
        self.assertLess(m[0], m[1]); self.assertLess(m[1], m[2])


class Trades(unittest.TestCase):
    def test_bracket(self):
        o, h, l = np.array([100., 101, 99]), np.array([101., 104, 100]), np.array([99.5, 100, 95.])
        self.assertEqual(S.bracket(o, h, l, 96., 100., 1, 2., 3.)[1], 3.0); self.assertEqual(S.bracket(o, h, l, 96., 100., 1, 2., 9.)[:2].tolist(), [2.0, -2.0])
        self.assertEqual(S.bracket(np.array([100., 97]), np.array([101., 98]), np.array([99.5, 96]), 97., 100., 1, 2., 9.)[1], -3.0)      # opens beyond the stop
        self.assertEqual(S.bracket(o, np.array([110., 1, 1]), np.array([90., 1, 1]), 96., 100., 1, 2., 3.)[1], -2.0)                        # both in one minute: the stop counts

    def test_opening_candle_uses_nothing_from_after_the_entry(self):
        b = S.since(S.load(), "2025-06-01"); t = S.opening_candle(b, 1.0, 5.0); cut = [np.array(x, copy=True) for x in b]; i = int(np.where(t[:, 0] < 1e8)[0][-1])
        for k in range(1, 4): cut[k][i, 5:] = cut[0][i, 5]                                     # wipe the rest of that day
        self.assertEqual(S.opening_candle(tuple(cut), 1.0, 5.0)[i, 0], t[i, 0])

    def test_a_new_idea_file_is_read(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv") as f:
            f.write("date,stop,result,low,peak,leg\n2025-01-02,20,-20,-20,5,0\n2025-01-02,20,30,-4,30,1\n"); f.flush(); a = S.from_csv(f.name, np.array(["2025-01-02", "2025-01-03"]))
        self.assertEqual((len(a), a[0][0, 1], a[1][0, 1], a[0][1, 0]), (2, -20, 30, E.NO_TRADE))


class NoBestDayRule(unittest.TestCase):
    def test_one_big_day_after_a_loss_passes_where_the_firm_has_no_best_day_rule(self):
        T = np.array([[20., -10, -10, 0, 10, 0], [20., 72, 0, 72, 0, 0]])                          # 25 micros: -$500, then +$3,600; balance $3,100 is smaller than the best day
        i = np.array([[0, 1]])
        for plan, passes in (("mffu_builder_50k", 1), ("lucid_pro_50k", 1), ("lucid_flex_50k", 0)):
            P = E.plans()[plan]; self.assertEqual(int(E.play(P, [T], [1000], [T], [1000], i)[0, 8]), passes, plan)


class Paper(unittest.TestCase):
    def test_the_rules_of_the_paper_test_are_frozen(self):
        with open(os.path.join(ROOT, "knowledge", "payout", "forward_rules.json"), "rb") as f: self.assertEqual(hashlib.sha256(f.read()).hexdigest(), "f5a16380369ce6adab6f2ee17022b19a0530f1b9ca28150ff7c2a85673a01bfc")

    def test_it_runs_on_real_bars(self):
        b = S.since(S.load(), "2025-01-01"); r = json.load(open(F.RULES)); r["start"] = "2025-12-01"; o = F.run(b, r)
        self.assertGreater(o["sessions"], 30); self.assertEqual(len(o["policies"]["mffu_main"]["log"]), o["sessions"]); self.assertEqual(o["strategies"]["orb_100_5g"]["trades"], len(o["strategies"]["orb_100_5g"]["log"]))

    def test_every_plan_says_where_its_rules_come_from(self):
        for k, p in E.plans().items(): self.assertTrue(p["official"] and p["review"] and p["bots"], k)


if __name__ == "__main__": unittest.main()
