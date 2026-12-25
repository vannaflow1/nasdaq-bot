"""Mistakes in the workflow files that once cost forward-test days or ran unnoticed."""
import glob, os, re, unittest
from _util import ROOT


def read(name):
    with open(os.path.join(ROOT, ".github", "workflows", name)) as fh: return fh.read()


class Workflows(unittest.TestCase):
    def test_no_leading_zero_comparison_in_single_brackets(self):
        # [ "10#0930" -lt 820 ] is an error in bash, only [[ ]] and (( )) understand 10#
        for p in glob.glob(os.path.join(ROOT, ".github", "**", "*"), recursive=True):
            if os.path.isfile(p):
                with open(p) as fh: self.assertIsNone(re.search(r"(?<!\[)\[ [^\]\n]*10#", fh.read()), p)

    def test_jobs_the_forward_tests_need_never_wait_in_the_shared_group(self):
        # 11 Nov 2026: the evening run waited in group 'state', gemini-agent queued behind it, GitHub cancelled the evening
        for w in ("evening", "forecast-retry", "macro", "bar-archive", "families"):
            self.assertRegex(read(w + ".yml"), rf"group: {w}\b")

    def test_evening_crashes_are_not_hidden(self):
        t = read("evening.yml"); self.assertNotIn("|| true", t); self.assertLess(t.index("actions_common.sh"), t.index("::error::crashed"))   # saved first, then red

    def test_one_failed_symbol_keeps_its_history(self):
        import tempfile, pandas as pd, fetch_macro
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.csv"); pd.DataFrame({"date": ["2026-12-22", "2026-12-23"], "vix": [15, 16], "us10y": [4, 5]}).to_csv(p, index=False)
            O = pd.DataFrame({"vix": [15, 16, 17]}, index=pd.to_datetime(["2026-12-22", "2026-12-23", "2026-12-24"]))
            self.assertEqual(fetch_macro.keep_old(O, p), ["us10y"]); self.assertEqual(O.us10y.tolist()[:2], [4, 5]); self.assertTrue(pd.isna(O.us10y.iloc[2]))

    def test_a_crash_of_the_macro_download_is_a_red_run(self): self.assertIn("set -o pipefail", read("macro.yml"))


if __name__ == "__main__":
    unittest.main()
