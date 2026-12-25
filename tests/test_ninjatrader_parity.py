import json, os, re, shutil, subprocess, sys, unittest
from _util import ROOT
import families as F

NT = os.path.join(ROOT, "ninjatrader"); CS = open(os.path.join(NT, "VoltaBandBreakout.cs"), encoding="utf-8").read()


class NinjaTraderScript(unittest.TestCase):
    def test_settings_in_the_script_are_the_frozen_variants(self):
        fams = {f["id"]: f for f in json.load(open(os.path.join(ROOT, "knowledge", "families.json")))}
        const = lambda n: float(re.search(rf"const (?:int|double) {n} = ([0-9.]+);", CS).group(1))
        rows = dict(zip(("F10", "F13"), re.findall(r"EveryMinutes = (\d+); TargetR = ([0-9.]+); MaxTrades = (\d+); OnlyAfterLoss = (true|false);", CS)))
        self.assertEqual(len(rows), 2)
        for fid, (every, target, trades, after_loss) in rows.items():
            sp = F.variants(fams[fid])[int(fams[fid]["forward_variant"])]["sleeve"][0]; e = sp["entry"]
            self.assertEqual((int(every), float(target), int(trades), after_loss == "true"),
                             (int(e["every_min"]), float(sp["target"]["R"]), sp["max_trades"], sp["reentry"] == "after_stop"), fid)
            self.assertEqual((const("BandMult"), const("Lookback"), const("StopShare")), (float(e["mult"]), e["lookback"], sp["stop"]["range"]), fid)
            self.assertEqual((e["from"], e["to"], sp["exit"]), ("09:00", "14:30", "14:59")); self.assertIsNone(sp.get("manage"))
        self.assertEqual((const("FirstCheck"), const("LastCheck"), const("ExitMinute")), (30, 360, 389))

    @unittest.skipUnless(shutil.which("mcs") and shutil.which("mono") and shutil.which("bash"), "no C# compiler (Mono) on this machine")
    def test_same_trades_as_simulate_day_and_all_guards(self):
        r = subprocess.run(["bash", os.path.join(NT, "test", "run.sh")], capture_output=True, text=True, timeout=600, env=dict(os.environ, PYTHON=sys.executable))
        self.assertEqual(r.returncode, 0, r.stdout[-4000:] + r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
