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

    def test_a_crash_of_the_macro_download_is_a_red_run(self): self.assertIn("set -o pipefail", read("macro.yml"))


if __name__ == "__main__":
    unittest.main()
