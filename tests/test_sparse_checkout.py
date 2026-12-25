"""Jobs that check out only part of the repo (trump, nerd-live, bias, outlook, scoreboard, forecast-retry).

Two things must stay true: (1) their code never touches a left-out folder, and (2) saving their results with
.github/actions_common.sh does not delete or change the left-out files, also when another job saves at the same moment."""
import ast, glob, json, os, re, shutil, subprocess, tempfile, unittest
from _util import ROOT
from test_commit_helper import sh

LEFT_OUT = ("knowledge/prop_search/results_classic_0.csv", "knowledge/data/nq_full/NQ_1m_2020.npz",
            "knowledge/data/chains/QQQ/2026-12-24/1006.csv.gz", "knowledge/data/cl_1m.parquet")
KEPT = ("knowledge/data/archive/NQ_2026-12.csv.gz", "knowledge/data/red_days.csv", "knowledge/bias_log.csv", "brain_preds.csv", "models/m.json")
FORBIDDEN = re.compile(r'prop_search|nq_full|data/chains|"chains"|\.parquet|__import__|importlib')


def workflows():
    """{file name: (sparse patterns, python scripts it runs)} of every workflow with a partial checkout."""
    out = {}
    for p in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")):
        with open(p) as fh: s = fh.read()
        m = re.search(r"sparse-checkout: \|\n((?: {12}\S.*\n)+)", s)
        if m: out[os.path.basename(p)] = ("\n".join(l.strip() for l in m[1].splitlines()), set(re.findall(r"python3? (\S+\.py)", s)))
    return out


def closure(start):
    """The script and every repo module it can import, also from inside functions."""
    seen, todo = set(), [start]
    while todo:
        f = todo.pop()
        if f in seen: continue
        seen.add(f)
        with open(os.path.join(ROOT, f)) as fh: tree = ast.parse(fh.read())
        for n in ast.walk(tree):
            names = [a.name for a in n.names] if isinstance(n, ast.Import) else \
                    [n.module] + [f"{n.module}.{a.name}" for a in n.names] if isinstance(n, ast.ImportFrom) and n.module else []
            for m in names:
                for c in (m.replace(".", "/") + ".py", f"tools/{m}.py"):
                    if os.path.exists(os.path.join(ROOT, c)): todo.append(c)
    return seen


class Code(unittest.TestCase):
    def test_partial_jobs_never_name_a_left_out_folder(self):
        W = workflows(); self.assertGreaterEqual(len(W), 6)
        for wf, (_, scripts) in W.items():
            self.assertTrue(scripts, wf)
            for s in scripts:
                for f in closure(s) - {"tools/watchdog.py"}:           # only its holiday list is imported; it runs in a full checkout
                    with open(os.path.join(ROOT, f)) as fh: hit = FORBIDDEN.search(fh.read())
                    self.assertIsNone(hit, f"{wf} -> {s} -> {f}: {hit and hit[0]}")

    def test_watchdog_itself_keeps_the_full_checkout(self):            # it measures the size of every file
        self.assertNotIn("watchdog.yml", workflows())


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "needs git and bash")
class Save(unittest.TestCase):
    def test_left_out_files_survive_the_save(self):
        patterns = {p for p, _ in workflows().values()}; self.assertEqual(len(patterns), 1)
        d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d, True); git = "git -c user.name=t -c user.email=t@t "
        def put(repo, f, text):
            p = os.path.join(repo, f); os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as fh: fh.write(text)
        def tree(): return dict(reversed(l.split()[2:]) for l in sh("git -C origin.git ls-tree -r main", d).stdout.splitlines())
        sh("git init -q --bare -b main origin.git && git -C origin.git config uploadpack.allowFilter true && "
           "git -C origin.git config uploadpack.allowAnySHA1InWant true && git clone -q origin.git full", d)
        full, job = os.path.join(d, "full"), os.path.join(d, "job"); sh("git checkout -q -b main", full, check=False)
        for f in LEFT_OUT + KEPT: put(full, f, f)
        for f in (".github/actions_common.sh", "tools/status_merge.py", ".gitattributes"):
            os.makedirs(os.path.dirname(os.path.join(full, f)), exist_ok=True); shutil.copy(os.path.join(ROOT, f), os.path.join(full, f))
        put(full, "status.json", json.dumps({"a": 1, "b": 1, "c": 1}, indent=1)); sh(f"git add -A && {git} commit -qm seed && git push -q -u origin main", full)
        # the same steps as actions/checkout@v4 with sparse-checkout-cone-mode: false
        os.makedirs(job); sh(f"git init -q && git remote add origin file://{d}/origin.git && git config core.sparseCheckout true", job)
        with open(os.path.join(job, ".git", "info", "sparse-checkout"), "a") as fh: fh.write("\n" + patterns.pop() + "\n")
        sh("git fetch -q --no-tags --filter=blob:none --depth=1 origin +refs/heads/main:refs/remotes/origin/main && "
           "git checkout -q --force -B main refs/remotes/origin/main", job)
        for f in LEFT_OUT: self.assertFalse(os.path.exists(os.path.join(job, f)), f)
        for f in KEPT: self.assertTrue(os.path.exists(os.path.join(job, f)), f)
        # another job saves first: it changes, adds and removes left-out files and its own status entry
        before = tree(); put(full, LEFT_OUT[0], "changed"); put(full, "knowledge/data/chains/QQQ/new.csv", "new"); os.remove(os.path.join(full, LEFT_OUT[3]))
        put(full, "status.json", json.dumps({"a": "other", "b": 1, "c": 1}, indent=1)); sh(f"git add -A && {git} commit -qm other && git push -q", full)
        middle = tree(); put(job, "status.json", json.dumps({"a": 1, "b": 1, "c": "job"}, indent=1)); put(job, KEPT[2], "row")
        r = sh('bash .github/actions_common.sh "job"', job, check=False); self.assertIn("pushed", r.stdout, r.stdout + r.stderr)
        after = tree()
        self.assertEqual({f for f in set(middle) | set(after) if middle.get(f) != after.get(f)}, {"status.json", KEPT[2]})
        self.assertEqual({f: after.get(f) for f in LEFT_OUT[1:3]}, {f: before[f] for f in LEFT_OUT[1:3]})
        self.assertEqual(json.loads(sh("git -C origin.git show main:status.json", d).stdout), {"a": "other", "b": 1, "c": "job"})


if __name__ == "__main__":
    unittest.main()
