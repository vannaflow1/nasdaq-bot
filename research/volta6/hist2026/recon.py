"""Cost accounting for the FROZEN video strategy on periods already opened for it. No new test, no parameter change."""
import os, sys
os.environ.update(NUMBA_NUM_THREADS="1", NUMBA_CACHE_DIR="/home/claude/hist26/cache"); sys.dont_write_bytecode = True
ROOT = "/home/claude/nasdaq-bot"; sys.path[:0] = [ROOT, ROOT + "/research/volta6/viewer_trend"]
import numpy as np, pandas as pd
from volta6 import data; import engine as V
def load(years, a, z):
    q = pd.concat([pd.read_parquet(f"{data.KD}/nq_full/NQ_1m_{y}.parquet") for y in years]); q["ny"] = pd.to_datetime(q.ts).astype("datetime64[us]") + pd.Timedelta(hours=1); q = q.rename(columns={"sym": "contract"})
    q = q[(q.ny >= a) & (q.ny < z) & (q.ny.dt.dayofweek < 5)].drop(columns="ts").drop_duplicates("ny").sort_values("ny").reset_index(drop=True); return q[["ny"] + [c for c in q if c != "ny"]]
for name, years, a, z, start in (("2020 - Jan 2026", range(2019, 2027), "2019-11-01", "2026-02-01", "2020-01-01"), ("2017 - 2019", range(2017, 2020), "2017-01-01", "2020-01-01", "2017-01-01")):
    src = load(years, pd.Timestamp(a), pd.Timestamp(z)); data.bars = lambda mk: src; b, f = V.features("NQ"); sig = V.signals(f); T = {}
    for d in (0, 1, 2):
        y = V.run("NQ", b, f, sig, trail=0, delay=d); T[d] = y[y.day >= start].reset_index(drop=True)
    x = T[1]; o, h, l = (b[c].to_numpy(float) for c in ("open", "high", "low")); i, e, s, D = x.i.to_numpy(int), x.x.to_numpy(int), x.side.to_numpy(), x.stop.to_numpy()
    worst = np.where(s > 0, h[i] - o[i], o[i] - l[i]); rng = (h - l)[e]; stopd = (x.how == 0).to_numpy()
    total = .71 / x.stop_bp; fee = .5 / D; half = worst / 2 / D; slip = stopd * .1 * rng / D; net = x.R - total; adj = net - half - slip
    print(f"\n== {name}: {len(x)} trades, median stop {np.median(D):.1f} points, 0.71 bp = {np.median(.71 / x.stop_bp * D):.2f} points (median)")
    print(f"gross {x.R.mean():+.4f} | fees $1 (0.5 pt) -{fee.mean():.4f} | rest of 0.71 bp (slippage) -{(total - fee).mean():.4f} | MEASURED-CONVENTION net {net.mean():+.4f}")
    print(f"delay: at once {(T[0].R - .71 / T[0].stop_bp).mean():+.4f}, 1 min {net.mean():+.4f}, 2 min {(T[2].R - .71 / T[2].stop_bp).mean():+.4f}")
    print(f"extra entry (half to worst) -{half.mean():.4f} | stop slip 10% -{slip.mean():.4f} | EXECUTION-ADJUSTED {adj.mean():+.4f}")
    top = net.sort_values(ascending=False)
    for p in (.01, .03): k = int(len(x) * p); print(f"missed-fill scenario: best {p:.0%} of trades never filled -> {top.iloc[k:].mean():+.4f} (from {net.mean():+.4f})")
    day = adj.groupby(x.day).sum(); ses = pd.DatetimeIndex(data.days("NQ", need=385 / 390, b=b)["dates"]); ses = ses[ses >= start]
    C = x.groupby("day").size().reindex(ses).fillna(0).to_numpy(); g = np.random.default_rng(3); N = len(ses)
    for n_, v in (("net", net), ("execution-adjusted", adj)):
        S = v.groupby(x.day).sum().reindex(ses).fillna(0).to_numpy(); r = []
        for _ in range(10000): k = ((g.integers(0, N, N // 20 + 1)[:, None] + np.arange(20)).ravel()[:N]) % N; r.append(S[k].sum() / C[k].sum())
        print(f"uncertainty {n_}: 95% {np.quantile(r, [.025, .975]).round(3)} 80% {np.quantile(r, [.1, .9]).round(3)} se {np.std(r):.3f}")
