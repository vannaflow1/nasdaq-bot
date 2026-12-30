"""One run on 2020 - Jan 2026, video strategy only. See exam_register.py."""
import sys; sys.path[:0] = ["/home/claude/nasdaq-bot", "/home/claude/nasdaq-bot/research/volta6/speed", "/home/claude/nasdaq-bot/research/volta6/viewer_trend"]
import os, numpy as np, pandas as pd
from volta6 import data, registry as G
A, Z = pd.Timestamp("2019-11-01"), pd.Timestamp("2026-02-01")
def bars(market):
    assert market == "NQ"; q = pd.concat([pd.read_parquet(os.path.join(data.KD, "nq_full", f"NQ_1m_{y}.parquet")) for y in range(2019, 2027)]); q["ny"] = pd.to_datetime(q.ts).astype("datetime64[us]") + pd.Timedelta(hours=1); q = q.rename(columns={"sym": "contract"}); q = q[(q.ny >= A) & (q.ny < Z) & (q.ny.dt.dayofweek < 5)].drop(columns="ts").drop_duplicates("ny").sort_values("ny").reset_index(drop=True); return q[["ny"] + [c for c in q if c != "ny"]]
data.bars = bars
import fast as F; from fast import *
POOL = np.flatnonzero(d >= "2020-01-01"); print("sessions", len(POOL), ses[POOL[0]], ses[POOL[-1]], "by year", pd.Series(d[POOL].year).value_counts().sort_index().to_dict())
sig = V.signals(f); BA = "builder_active"; V0 = (1000., 1000., 5, 1.5, 1300., True)
def trades(delay): x = V.run("NQ", b, f, sig, trail=0, delay=delay); return x[x.day >= "2020-01-01"].reset_index(drop=True)
x = trades(1); 
def stat(x, name, cost=None): c = (.71 / x.stop_bp if cost is None else cost / x.stop); n = x.R - c; q = n.groupby(x.day).sum(); print(f"{name:34s} trades {len(x)} net R {n.mean():+.3f} total {n.sum():+.0f} t {q.mean()/q.std()*len(q)**.5:.2f} win {(n>0).mean():.0%} deepest fall {(q.cumsum().cummax().clip(lower=0)-q.cumsum()).max():.0f}R", {int(k): round(v, 2) for k, v in n.groupby(x.day.dt.year).mean().items()}); return n, q
n, q = stat(x, "EDGE, one minute late"); t = q.mean() / q.std() * len(q) ** .5; stat(trades(0), "at once"); stat(x, "2 points flat", 2.0); stat(x, "4 points flat", 4.0); new = x[x.day >= "2024-01-01"].reset_index(drop=True); n24, _ = stat(new, "2024 - Jan 2026"); r = E  # noqa
j = V.judge(x, "NQ"); print("coin direction p", j["coin_p"], "median coin", j["coin_median_gross_R"], "without best 10 days", j["net_without_top10"], "median stop points", x.stop.median())
z = trades(0); T = pack(pd.DataFrame({"signal": z.signal, "side": z.side, "stop": z.stop, "exit": z.day + pd.Timedelta(minutes=955)}))
def acc(pool, sh, hz=63, plan=BA, s=V0, n=8000): return life(T, plan, s, sh, pool, n, 77, hz)
def show(name, o): print(f"{name:34s} pass 1m {(o[:,0]<=21).mean():.0%} paid 1/2/3m {(o[:,1]<=21).mean():.0%} {(o[:,1]<=42).mean():.0%} {(o[:,1]<=63).mean():.0%} | average {o[:,2].mean():+.0f} middle {np.median(o[:,2]):+.0f} bad {np.quantile(o[:,2],.1):+.0f} in profit {(o[:,2]>0).mean():.0%} accounts {o[:,3].mean():.1f}")
main = acc(POOL, .5); show("ACCOUNT, half edge", main); show("full edge", acc(POOL, 1.)); show("no edge", acc(POOL, 0.)); show("half edge, 12 months", acc(POOL, .5, 252)); show("full edge, 12 months", acc(POOL, 1., 252)); show("no edge, 12 months", acc(POOL, 0., 252)); show("inactivity rule on", acc(POOL, .5, plan="mffu_builder_50k"))
for a, z_ in ((2020, 2021), (2022, 2023), (2024, 2026)): pool = np.flatnonzero((d.year >= a) & (d.year <= z_)); y = E.journeys(pool, 6000, 7)[:, :63]; show(f"half edge, days of {a}-{z_}", sim(T, y, np.random.default_rng(8).random(y.shape), E.pack(P[BA]), *V0, mix(T, 5, .5, POOL), mix(T, 1.5, .5, POOL), 0))
ok = [n.mean() > 0 and t >= 2, n24.mean() > 0, (main[:, 1] <= 42).mean() >= .40 and main[:, 2].mean() > 0]; print("LIMITS", ok, "HOLDS" if all(ok) else "FAILS")
G.result("m_exam", "EX2", "edge", {"n": len(x), "net_R": round(float(n.mean()), 4), "t": round(float(t), 2), "net_R_2024on": round(float(n24.mean()), 4)}); G.result("m_exam", "EX2", "account", {"paid_42": round(float((main[:, 1] <= 42).mean()), 3), "avg_3m": round(float(main[:, 2].mean()))})
