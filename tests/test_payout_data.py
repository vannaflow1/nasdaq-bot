"""The lock on the sealed years and the order of the stages."""
import copy, os, tempfile, unittest
from _util import ROOT                                            # noqa: F401
from payout import data as D, score as C

B = {"used": {"CONFIRMATION": 0, "FROZEN EXAM": 1}, "ideas": {"a": {"status": "CONFIRMATION", "code_sha256": "x"}, "b": {"status": "FROZEN EXAM", "code_sha256": "x"}, "c": {"status": "EXPLORATION"}, "d": {"status": "FORWARD TEST"}}}


class Lock(unittest.TestCase):
    def test_exploration_ends_in_2019(self):
        for m in D.MARKETS: x = D.bars(m); self.assertEqual((x.ny.dt.year.min(), x.ny.dt.year.max()), (2017, 2019))

    def test_sealed_years_need_status_frozen_code_and_his_yes(self):
        self.assertEqual(D.allowed("CONFIRMATION", "a", B)[0], "2020-01-01")
        for stage, i in (("CONFIRMATION", None), ("CONFIRMATION", "c"), ("CONFIRMATION", "b"), ("FROZEN EXAM", "a"), ("FROZEN EXAM", "b"), ("FORWARD TEST", "d")):
            with self.assertRaises(D.Sealed): D.allowed(stage, i, B)
        b = copy.deepcopy(B); b["ideas"]["b"]["approved_by_yannis"] = "2027-01-01"; self.assertEqual(D.allowed("FROZEN EXAM", "b", b)[1], "2026-01-31")

    def test_no_silent_promotion(self):
        b = copy.deepcopy(B)
        for i, to in (("c", "FROZEN EXAM"), ("c", "APPROVED"), ("a", "FORWARD TEST")):
            with self.assertRaises(ValueError): D.move(b, i, to)
        with self.assertRaises(D.Sealed): D.move(b, "d", "APPROVED")
        D.move(b, "c", "CONFIRMATION"); self.assertEqual(b["used"]["CONFIRMATION"], 1); b["used"]["FROZEN EXAM"] = 5
        with self.assertRaises(D.Sealed): D.move(b, "a", "FROZEN EXAM")

    def test_the_judge_refuses_sealed_trades(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv") as f:
            f.write("date,stop,result,low,peak\n2019-12-30,20,-20,-20,5\n2020-01-02,20,30,-4,30\n"); f.flush()
            with self.assertRaises(D.Sealed): C.idea(f.name, "x")

    def test_the_real_book_is_valid(self):
        for k, e in D.ideas()["ideas"].items(): self.assertIn(e["status"], D.STAGES, k)


if __name__ == "__main__": unittest.main()
