import contextlib, io, json, os, tempfile, unittest
from datetime import date, datetime
from unittest import mock
from _util import ROOT
import nasdaq_bot as NB, plan, playbook, volta_level as VL

DAY = date(2026, 12, 22)


class RiskReachesThePlan(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.dir = t.name; self.status = os.path.join(t.name, "status.json")

    def test_half_size_survives_the_evening_level_update(self):
        """The 19 Nov - 23 Dec bug: volta_level.py ran after the risk level was saved and overwrote it."""
        fake = dict(papers=1, tests=1, searched=1, validated=0, best_val_ev=None, exam_passed=0, powers=0, brain_upgrades=0, live_winners=0, xp=50, level=2)
        for risk in ("ELEVATED", "HIGH"):
            with mock.patch.object(NB, "STATUS", self.status), mock.patch.object(VL, "STATUS", self.status), \
                 mock.patch.object(VL, "LOG", os.path.join(self.dir, "level.csv")), mock.patch.object(VL, "stats", lambda: dict(fake)), \
                 contextlib.redirect_stdout(io.StringIO()):
                NB.write_status(risk=playbook.risk_status(risk, DAY, "evening")); VL.main()
            st = json.load(open(self.status)); d = plan.plan_data(st, DAY)
            self.assertIsInstance(st["level"], list)                              # /level still has Volta's XP text
            self.assertEqual((d["level"], d["mult"], d["event_day"]), (risk, 0.5, risk == "HIGH"))

    def test_normal_day_keeps_full_size(self):
        for risk in ("LOW", "NORMAL"):
            d = plan.plan_data({"risk": playbook.risk_status(risk, DAY, "morning")}, DAY); self.assertEqual((d["level"], d["mult"]), (risk, 1.0))

    def test_missing_stale_or_broken_risk_halves_the_size_and_says_so(self):
        for st in ({}, {"level": ["VOLTA LEVEL 16"]}, {"risk": ["text"]}, {"risk": {"day": str(DAY), "level": "BANANA"}},
                   {"risk": playbook.risk_status("NORMAL", date(2026, 12, 21), "evening")}):
            d = plan.plan_data(st, DAY); self.assertEqual((d["level"], d["mult"]), ("UNKNOWN", 0.5), st); self.assertIn("no valid risk level", d["why"][0])

    def test_the_bot_never_writes_the_key_that_volta_level_owns(self):
        self.assertNotIn('"level": level', open(os.path.join(ROOT, "nasdaq_bot.py"), encoding="utf-8").read())

    def _main(self, hhmm, by):
        json.dump({"risk": playbook.risk_status("HIGH", DAY, by)}, open(self.status, "w")); state = os.path.join(self.dir, "state.json"); out = io.StringIO()
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None): return datetime(2026, 12, 22, *hhmm, tzinfo=tz)
        import spx_morning, volta_book
        with mock.patch.object(plan, "STATUS", self.status), mock.patch.object(plan, "STATE", state), mock.patch.object(plan, "datetime", Clock), \
             mock.patch.object(spx_morning, "adjust", lambda: None), mock.patch.object(volta_book, "armed_line", lambda: ""), \
             mock.patch.dict(os.environ, {"DISCORD_WEBHOOK": ""}), mock.patch("sys.argv", ["plan.py"]), contextlib.redirect_stdout(out):
            plan.main()
        return os.path.exists(state), out.getvalue()

    def test_plan_waits_for_the_morning_level_but_not_past_the_cutoff(self):
        done, txt = self._main((8, 4), "evening"); self.assertFalse(done); self.assertIn("waiting", txt)
        self.assertTrue(self._main((8, 16), "evening")[0])

    def test_plan_posts_at_once_when_the_morning_level_is_there(self):
        self.assertTrue(self._main((8, 4), "morning")[0])
        self.assertEqual(json.load(open(self.status))["plan_data"]["mult"], 0.5)


if __name__ == "__main__":
    unittest.main()
