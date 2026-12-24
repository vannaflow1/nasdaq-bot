import json, os, unittest
from datetime import date
import numpy as np
import _util
import eval_decision as ED, prop_sim as PS

PLANS = PS.plans(True)


class Calculator(unittest.TestCase):
    def curves(self, **kw):
        return {"date": "2026-12-20", "extra_comm_pts": ED.EXTRA_COMM_PTS, "rules": ED.rules_key(PLANS), "median_stop": 76.0, **kw}

    def test_curves_go_stale_by_their_own_date_cost_model_and_rules(self):
        today = date(2026, 12, 24)
        self.assertFalse(ED.is_stale(self.curves(), PLANS, today))
        for bad in (dict(date="2026-10-23"), dict(extra_comm_pts=0), dict(rules="old")): self.assertTrue(ED.is_stale(self.curves(**bad), PLANS, today), bad)
        self.assertTrue(ED.is_stale({}, PLANS, today))

    def test_a_changed_firm_rule_changes_the_fingerprint_but_a_note_does_not(self):
        P = {k: dict(v) for k, v in PLANS.items()}; P["lucid_flex_50k"]["source"] = "x"; self.assertEqual(ED.rules_key(P), ED.rules_key(PLANS))
        P["lucid_flex_50k"]["eval_consistency"] = 0.5; self.assertNotEqual(ED.rules_key(P), ED.rules_key(PLANS))

    def test_stop_size_is_todays_not_the_2022_average(self):
        s = ED.current_stop(); self.assertIsNotNone(s); self.assertTrue(30 < s < 400, s)

    def test_flex_needs_40_percent_consistency(self):
        for p in ("lucid_flex_25k", "lucid_flex_50k"): self.assertEqual(PLANS[p]["eval_consistency"], 0.4)

    def test_flex_payout_moves_the_floor_to_the_locked_level_in_both_simulators(self):
        P = dict(PLANS["lucid_flex_50k"]); size = lambda phase, profit, buf: 1
        a = PS.Account(P); a.phase = "funded"; pts = [125.0] * 5                       # 5 days of +$250 -> $1,250, payout 50% = $625
        for x in pts: got = a.step(x, 0.0, size)
        self.assertAlmostEqual(got, 625 * P["split"] * PS.PAYOUT_RELIABILITY); self.assertEqual((a.bal, a.floor), (50625, 50100))
        n = int(P["target"] / 250); days = np.array([125.0] * n + pts + [-275.0])        # then -$550: only the raised floor makes this a blow-up
        r = PS.run_account(days, np.minimum(days, 0), 0, P, size); self.assertEqual((r["end"], len(r["payouts"])), ("blown", 1))
        Q = dict(P); Q.pop("payout_locks_mll"); self.assertEqual(PS.run_account(days, np.minimum(days, 0), 0, Q, size)["end"], "timeout")


if __name__ == "__main__":
    unittest.main()
