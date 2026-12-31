"""Run before and after every experiment. Fails if a baseline file changed or the 2017-2019 baseline no longer reproduces. Reads 2017-2019 only."""
import hashlib, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "research/volta6/viewer_trend")]
for line in (pathlib.Path(__file__).parent / "BASELINE.sha256").read_text().split("\n"):
    if line: h, p = line.split(); assert hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h, "CHANGED: " + p
import engine as E
b, f = E.features("NQ"); x = E.run("NQ", b, f, E.signals(f), trail=0, delay=1); net = x.R - .71 / x.stop_bp
assert (len(x), round(float(net.mean()), 4)) == (426, 0.2497), (len(x), net.mean())
print("OK: files unchanged, baseline 426 trades +0.2497R")
