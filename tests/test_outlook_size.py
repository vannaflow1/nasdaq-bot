import csv, os, tempfile, unittest
import numpy as np, pandas as pd
import _util
import outlook, scoreboard as SB


class DaySizePoints(unittest.TestCase):
    def test_quote_follows_todays_volatility(self):
        calm, wild = outlook.expected_size(2, 28000, [0.01] * 20), outlook.expected_size(2, 28000, [0.02] * 20)
        self.assertEqual(calm, (112, 255, "avg20")); self.assertAlmostEqual(wild[1], 2 * calm[1], delta=1)

    def test_only_the_last_20_good_sessions_count_and_wide_beats_quiet(self):
        self.assertEqual(outlook.expected_size(1, 28000, [0.09] * 5 + [0.01] * 20), outlook.expected_size(1, 28000, [0.01] * 20))
        r = [outlook.expected_size(k, 28000, [0.02] * 20)[1] for k in range(5)]; self.assertEqual(r, sorted(r)); self.assertGreater(r[4], r[0])

    def test_too_little_history_falls_back_and_is_labelled(self):
        self.assertEqual(outlook.expected_size(2, 28000, [0.02] * 5 + [np.nan] * 10), (182, 358, "fixed"))

    def test_new_log_column_does_not_shift_old_rows(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "log.csv"); pd.DataFrame([{"date": "d1", "size": "QUIET", "exp_range_pts": 300}]).to_csv(p, index=False)
            outlook.log_row({"date": "d2", "size": "WIDE", "exp_range_pts": 900, "basis": "avg20"}, p)
            rows = list(csv.DictReader(open(p)))
        self.assertEqual([r["exp_range_pts"] for r in rows], ["300", "900"]); self.assertEqual([r["basis"] for r in rows], ["", "avg20"])

    def test_scoreboard_grades_the_points_of_the_new_formula_on_their_own(self):
        O = pd.DataFrame({"date": ["d1", "d2"], "size": ["QUIET", "WIDE"], "exp_range_pts": [100, 200], "basis": [None, "avg20"]})
        g = SB.outlook_score(O, {"d1": (0, 300, 0, 0), "d2": (0, 220, 0, 0)})
        self.assertEqual((g["n"], g["n_err"]), (2, 1)); self.assertAlmostEqual(g["med_ratio"], 1.1)


if __name__ == "__main__":
    unittest.main()
