import json; import sys, pathlib; ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT), str(ROOT / "research/volta6/freq"), str(ROOT / "research/volta6/speed")]
from lib import *; from volta6 import registry as G
SIG = E.signals(f)
def ver(stopx, delay=1): x = E.run("NQ", b, f, SIG, trail=0, delay=delay, stopx=stopx); x["cost"] = COST / x.stop_bp; x["net"] = x.R - x.cost; x["w"] = 1.0; return x
B = {k: ver(2.0, k) for k in (1, 2)}; sd = daily(B[1]).std(); rows = {}
def boot(a, sims=10000):
    g = np.random.default_rng(3); n = len(a); s = np.array([a[((g.integers(0, n, n // 20 + 1)[:, None] + np.arange(20)).ravel()[:n]) % n].sum() for _ in range(sims)]); return [float(np.quantile(s, .025)), float(np.quantile(s, .975)), float((s > 0).mean())]
base = metrics(B[1]); rows["original"] = {**base, "stop_pts_med": float(B[1].stop.median()), "stop_bp_med": float(B[1].stop_bp.median()), "stopped": float((B[1].how == 0).mean())}
for name, sx in (("stop15", 1.5), ("stop25", 2.5), ("stop30", 3.0)):
    G.allowed("m_phase2", "P2-L1", name); x = ver(sx); late = ver(sx, 2); m = metrics(x); k = sd / daily(x).std(); D0 = daily(B[1]); D = daily(x) * k; df = (D - D0).to_numpy(); q = boot(df)
    yb = D0.groupby(D0.index.year).sum(); yv = D.groupby(D.index.year).sum()
    sc = lambda v, r: float((v * (r.std() / v.std())).sum() - r.sum())
    ch = {"total_per_dd_higher": m["total_per_dd"] > base["total_per_dd"], "t_higher": m["t_day"] > base["t_day"], "2_of_3_years": int((yv > yb).sum()) >= 2, "one_minute_later": sc(daily(late), daily(B[2])) > 0, "double_cost": sc(daily(x, mult=2), daily(B[1], mult=2)) > 0, "bootstrap_90": q[2] >= .9}
    m.update(scaled_total=float(D.sum()), scaled_dd=dd(D), scaled_years={int(a): round(float(v), 1) for a, v in yv.items()}, scale=float(k), diff=float(df.sum()), diff_range=q, later_total=float(late.net.sum()), later_base=float(B[2].net.sum()), stop_pts_med=float(x.stop.median()), stop_bp_med=float(x.stop_bp.median()), stopped=float((x.how == 0).mean()), without_best5pct=float(x.net.sort_values().iloc[:-(len(x) // 20)].mean()), checks=ch, verdict="INTERESTING" if all(ch.values()) else "REJECTED")
    rows[name] = m; G.result("m_phase2", "P2-L1", name, {a: v for a, v in m.items() if a != "months"})
G.verdict("m_phase2", "P2-L1", "INCONCLUSIVE" if any(rows[n].get("verdict") == "INTERESTING" for n in rows) else "FAILED", "exploratory 2017-2019: " + str({n: rows[n].get("verdict") for n in rows if n != "original"}))
for n, r in rows.items(): print(n, json.dumps({a: (round(v, 3) if isinstance(v, float) else v) for a, v in r.items() if a != "months"}, default=str))
json.dump(rows, open("out_line1.json", "w"), indent=0, default=str)
import fast as F
V0 = (1000., 1000., 5, 1.5, 1300., True)
for n, sx in (("original", 2.0), ("stop15", 1.5), ("stop25", 2.5), ("stop30", 3.0)):
    z = ver(sx, 1); T = F.pack(pd.DataFrame({"signal": z.signal, "side": z.side, "stop": z.stop, "exit": z.day + pd.Timedelta(minutes=955)}), 1)
    for sh in (.5, 0.):
        a = F.life(T, "builder_active", V0, sh, F.ID, 8000, 77, 252); q = F.life(T, "builder_active", V0, sh, F.ID, 8000, 77, 63)
        print(f"ACCOUNT {n:9s} edge share {sh}: paid in 42 {(q[:,1]<=42).mean():.0%} | year average {a[:,2].mean():+.0f} middle {np.median(a[:,2]):+.0f} bad {np.quantile(a[:,2],.1):+.0f} evaluations {a[:,3].mean():.0f}")
