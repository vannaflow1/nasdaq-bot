"""a8 check 4: known edges planted into REAL bars, then the untouched harness and gate 1.
Signal: a coin per day, known at 10:30 (so the true edge before planting is zero and the day-to-day noise is the real one). From the 10:31 open to 15:59 a constant drift is added to every price of the day.
The drift is a fixed share of the day's stop; the share is calibrated once so that the mean GROSS result of the trade is the wanted R.   usage: c4_plant.py MARKET stopshare reps [share of days traded]"""
import sys, warnings, json; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6 import data, harness as H
H.ST.boot_mean = lambda *a, **k: {"p": 1.0, "lo90": 0.0, "hi90": 0.0}      # only speeds up: the gate does not use it
m, sh, reps = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); part = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
b = data.bars(m); cols = ["ny", "open", "high", "low", "close"] + (["contract"] if "contract" in b else []); q = b.ny.dt.hour * 60 + b.ny.dt.minute; b = b[(q >= 570) & (q < 965)][cols].reset_index(drop=True)
g = data.days(m, b=b.assign(volume=1)); d = g["dates"]; later = np.log(g["o"][:, 389] / g["o"][:, 61]); size = np.sqrt((pd.Series(later) ** 2).rolling(20).mean().shift(1)).to_numpy(); ok = np.isfinite(size); d, size, px = d[ok], size[ok], g["c"][ok, 59]; stop = sh * size      # 1 = usual move of the rest of the day
i0 = np.searchsorted(b.ny.to_numpy(), (d + pd.Timedelta(hours=10, minutes=31)).to_numpy()); i1 = np.searchsorted(b.ny.to_numpy(), (d + pd.Timedelta(hours=15, minutes=59)).to_numpy()); P = b[["open", "high", "low", "close"]].to_numpy(float); c = data.COST[m]
def world(side, k):
    lv = np.zeros(len(b))
    for a, z, s, w in zip(i0, i1, side, stop): lv[a:z + 1] = s * k * w * np.arange(z - a + 1) / (z - a)      # flat again next day: only day trades are tested
    B = b.copy(); B[["open", "high", "low", "close"]] = np.round(P * np.exp(lv)[:, None] / data.TICK[m]) * data.TICK[m]; return B      # back on the tick grid: off it, exact touches of a stop are missed and every stop looks better
def trades(side): return pd.DataFrame({"signal": d + pd.Timedelta(hours=10, minutes=30), "side": side, "stop": stop * px, "target": np.inf, "exit": d + pd.Timedelta(hours=15, minutes=59)})
def gross(k, n=12): r = np.random.default_rng(99); return np.mean([H.simulate(world(s, k), trades(s), 1, data.TICK[m]).R.mean() for s in (x for _ in range(n // 2) for y in [r.choice([-1., 1.], len(d))] for x in (y, -y))])
g0 = gross(0.); ks = {0.0: 0.0}
for R in (.08, .12, .20):
    lo, hi = 0., 1.
    for _ in range(9): mid = (lo + hi) / 2; lo, hi = (mid, hi) if gross(mid) < R else (lo, mid)
    ks[R] = (lo + hi) / 2
print(f"{m} stop {np.median(stop) * 1e4:.0f} bp ({sh} x usual move), days {len(d)}, traded share {part}, cost {np.mean(c / (stop * 1e4)):.3f}R, coin trades without plant {g0:+.3f}R (counted inside the true gross below)", flush=True)
for R, k in ks.items():
    rng = np.random.default_rng(7); out = []
    for _ in range(reps):
        s = rng.choice([-1., 1.], len(d)); B = world(s, k); T = trades(np.where(rng.random(len(d)) < part, s, 0.)); x = H.simulate(B, T, 1, data.TICK[m]); r = H.report(x, m, B, T, 400); e = H.gate(r, 1); f = H.gate(r, 30); raw = (np.log(g["o"][ok][:, 389] / g["o"][ok][:, 61]) * s + k * stop) * 1e4; raw = raw[T.side.to_numpy() != 0]
        tr = raw.mean() / raw.std(ddof=1) * np.sqrt(len(raw)); w = {a: v for a, v in e.items() if a != "passes" and not a.startswith("t >=")}
        out.append((e["passes"], f["passes"], r["t_net"] >= 2.5, r["t_net"] >= 3.5, r["t_net"], r["net_R"], raw.mean() >= 3 * c and tr >= 2, all(w.values()), r["net_without_top10"] > 0, r["n"], raw.mean(), r["net_R"] >= .05, w["years"], w["better than coin"]))
    o = np.array(out, float).mean(0); print(f"  true gross {R:+.2f}R (raw {o[10]:+.1f} bp): n {o[9]:.0f} mean net {o[5]:+.3f} mean t {o[4]:.2f} | GATE t2.5 {o[0]:.0%}  t3.5 {o[1]:.0%} | t alone {o[2]:.0%} {o[3]:.0%} | all but t {o[7]:.0%} (net {o[11]:.0%} years {o[12]:.0%} coin {o[13]:.0%}) | raw look 3x cost and t2 {o[6]:.0%} | still positive without best 10 days {o[8]:.0%}", flush=True)
