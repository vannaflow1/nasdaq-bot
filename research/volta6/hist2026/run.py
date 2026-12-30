"""One-time historical test of the FROZEN video strategy on NQ 1 Feb - 11 Dec 2026. Usage: run.py rehearse (2019, no 2026 data read) | run.py RUN.
Engine imported unchanged (trail=0). 1 Dec 2025 - 31 Jan 2026 only warm up the indicators. Data checks come first; if one fails, no result is computed."""
import os, sys, hashlib
os.environ.update(NUMBA_NUM_THREADS="1", NUMBA_CACHE_DIR="/home/claude/hist26/cache", OMP_NUM_THREADS="1"); sys.dont_write_bytecode = True
ROOT = "/home/claude/nasdaq-bot"; sys.path[:0] = [ROOT, ROOT + "/research/volta6/viewer_trend"]
import numpy as np, pandas as pd
mode = sys.argv[1]; assert mode in ("rehearse", "RUN")
W, A, Z = map(pd.Timestamp, ("2025-12-01", "2026-02-01", "2027-01-01") if mode == "RUN" else ("2018-12-01", "2019-02-01", "2020-01-01"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
assert sha(ROOT + "/research/volta6/viewer_trend/engine.py") == "c7f980180551361577248aa32860fb3d4f1e08c689d05a883750a2477de2228e", "engine changed"
LOCK = "/home/claude/hist26/RUN_DONE"
if mode == "RUN":
    assert not os.path.exists(LOCK), "already run once"; open(LOCK, "w").write("x")
from volta6 import data; import engine as V
def repo(years):
    q = pd.concat([pd.read_parquet(f"{data.KD}/nq_full/NQ_1m_{y}.parquet") for y in years]); q["ny"] = pd.to_datetime(q.ts).astype("datetime64[us]") + pd.Timedelta(hours=1); return q.rename(columns={"sym": "contract"}).drop(columns="ts")
def ninja():
    """NinjaTrader per-contract history: W. Europe time, stamped at the END of the minute. Front contract switches on fixed trade dates (the Monday of expiry week, as in the volume); 03-27 is not needed before 14 Dec."""
    parts = []
    for c, a, z in (("03-26", W, "2026-03-16"), ("06-26", "2026-03-16", "2026-06-15"), ("09-26", "2026-06-15", "2026-09-14"), ("12-26", "2026-09-14", "2026-12-14")):
        d = pd.read_csv(f"/mnt/user-data/uploads/plbk_data/raw/nt_hist/NQ_{c}_1min.csv", sep=";", comment="#", parse_dates=["time"])
        d["ny"] = d.time.dt.tz_localize("Europe/Berlin", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None) - pd.Timedelta(minutes=1)
        d = d.dropna(subset=["ny"]); td = (d.ny + pd.Timedelta(hours=6)).dt.normalize(); d = d[(td >= pd.Timestamp(a)) & (td < pd.Timestamp(z))].drop(columns="time"); d["contract"] = c; parts.append(d)
    return pd.concat(parts)
q = ninja() if mode == "RUN" else repo((2018, 2019))
q = q[(q.ny >= W) & (q.ny < Z) & (q.ny.dt.dayofweek < 5)].drop_duplicates("ny").sort_values("ny").reset_index(drop=True); B0 = q[["ny"] + [c for c in q if c != "ny"]]
if mode == "RUN":
    ov = B0[B0.ny < A].merge(repo((2025, 2026))[["ny", "close"]], on="ny", suffixes=("", "_repo")); df = (ov.close - ov.close_repo).abs()
    print(f"OVERLAP with the repo file, Dec 2025 - Jan 2026: {len(ov)} shared minutes, close identical {(df == 0).mean():.1%}, within 1 point {(df <= 1).mean():.1%}")
    if (df <= 1).mean() < .95: print("DATA CHECK FAILED, no result computed: sources disagree"); sys.exit(2)
m = B0.ny.dt.hour * 60 + B0.ny.dt.minute; bad = []
print("DATA", len(B0), "bars", B0.ny.min(), "to", B0.ny.max())
for name, w in (("winter", B0.ny.dt.month.isin([1, 2, 11, 12])), ("summer", B0.ny.dt.month.isin([5, 6, 7, 8]))):
    v = B0[w].groupby(m[w]).volume.median(); r1 = v.get(570, 0) / max(v.get(569, 1), 1); r0 = v.get(569, 0) / max(v.get(568, 1), 1); print(f"  {name}: volume 09:30/09:29 = {r1:.1f}, 09:29/09:28 = {r0:.1f}")
    if r1 < 2 or r1 < 1.5 * r0: bad.append("clock " + name)
if not ((B0.high >= B0[["open", "close"]].max(axis=1)) & (B0.low <= B0[["open", "close"]].min(axis=1)) & (B0.low > 0)).all(): bad.append("bad bars")
rth = B0[(m >= 570) & (m < 960)]; cnt = rth.groupby(rth.ny.dt.normalize()).size(); j = np.log(rth.close).diff().abs()[rth.ny.diff() == pd.Timedelta(minutes=1)]
print(f"  full sessions by month {(cnt >= 385).groupby(cnt.index.to_period('M').astype(str)).sum().to_dict()}\n  short sessions {[str(x.date()) for x in cnt[cnt < 385].index]}\n  largest 1-minute move {j.max():.2%} at {rth.ny[j.idxmax()]} | contracts {B0.contract.nunique()}")
if bad: print("DATA CHECK FAILED, no result computed:", bad); sys.exit(2)
def go(src):
    data.bars = lambda mk: src; b, f = V.features("NQ"); sig = V.signals(f); T = {}
    for d in (0, 1, 2):
        x = V.run("NQ", b, f, sig, trail=0, delay=d); T[d] = x[x.day >= A].reset_index(drop=True)
    return b, T
def st(R, day): d = pd.Series(np.asarray(R)).groupby(np.asarray(day)).sum(); return f"n {len(R):4d}  {np.mean(R):+.3f}R  t {d.mean() / d.std(ddof=1) * len(d) ** .5:+.2f}"
def show(n, R, d): print(f"{n:52s} {st(R, d.day)}")
b, T = go(B0); x = T[1]
o, h, l = (b[c].to_numpy(float) for c in ("open", "high", "low")); i, e, s, D = x.i.to_numpy(int), x.x.to_numpy(int), x.side.to_numpy(), x.stop.to_numpy(); stopd = (x.how == 0).to_numpy(); worst = np.where(s > 0, h[i] - o[i], o[i] - l[i]); rng = (h - l)[e]
net = x.R - .71 / x.stop_bp; half = worst / 2 / D; slip = stopd * .1 * rng / D
print("\nMAIN"); show("before costs, one minute late", x.R, x); show("PRIMARY: cost 0.71 bp, one minute late", net, x); show("EXECUTION: + half-to-worst entry + 10% stop slip", net - half - slip, x)
print("STRESS")
for k in (0, 2): show(f"entry {'at once' if k == 0 else 'two minutes late'}, 0.71 bp", T[k].R - .71 / T[k].stop_bp, T[k])
show("entry halfway to the minute's worst price", net - half, x); show("entry at the minute's worst price", net - worst / D, x)
for k in (.1, .25): show(f"stops slip {k:.0%} of the minute's range", net - stopd * k * rng / D, x)
for c in (2, 4, 8): show(f"{c} points flat", x.R - c / D, x)
day = net.groupby(x.day).sum(); ses = pd.DatetimeIndex(data.days("NQ", need=385 / 390, b=b)["dates"]); ses = ses[ses >= A]
S = day.reindex(ses).fillna(0).to_numpy(); C = net.groupby(x.day).size().reindex(ses).fillna(0).to_numpy(); print("\ntrades on short days outside the session list", len(x) - int(C.sum()))
g = np.random.default_rng(3); N = len(S); r = []
for _ in range(10000): k = ((g.integers(0, N, N // 20 + 1)[:, None] + np.arange(20)).ravel()[:N]) % N; r.append(S[k].sum() / max(C[k].sum(), 1))
r = np.array(r); print("UNCERTAINTY 95%", np.quantile(r, [.025, .975]).round(3), "80%", np.quantile(r, [.1, .9]).round(3), "se", round(float(r.std()), 3), "share above 0", round(float((r > 0).mean()), 3), "sessions", N)
print("BY MONTH (net R total, trades)", {str(k): (round(float(v.sum()), 1), len(v)) for k, v in net.groupby(x.day.dt.to_period("M"))})
show("long", net[s > 0], x[s > 0]); show("short", net[s < 0], x[s < 0])
eq = day.cumsum(); run = int((net <= 0).astype(int).groupby((net > 0).cumsum()).sum().max()); k5 = max(1, int(len(x) * .05))
print(f"total {net.sum():+.1f}R, win {(net > 0).mean():.0%}, deepest fall {(np.maximum(eq.cummax(), 0) - eq).max():.1f}R, longest losing run {run}, without best 5% {net.sort_values()[:-k5].mean():+.3f}R, without best 10 days {(day.sum() - day.nlargest(10).sum()) / len(x):+.3f}R, stopped {stopd.mean():.0%}, median stop {np.median(D):.1f} points")
g = np.random.default_rng(0); u, c = pd.factorize(x.day); co = np.array([np.where((g.random(len(c)) < .5)[u], x.R, x.R_flip).mean() for _ in range(10000)]); print(f"coin direction: strategy {x.R.mean():+.3f}, coin median {np.median(co):+.3f}, p {(1 + (co >= x.R.mean()).sum()) / 10001:.4f}")
mean = net.mean(); t = day.mean() / day.std(ddof=1) * len(day) ** .5
print("VERDICT", "AGAINST" if mean <= 0 else "SUPPORTS" if t >= 1.65 and (net - half - slip).mean() > 0 else "NEUTRAL (too weak to say)")
if mode == "RUN": pd.DataFrame(dict(signal=x.signal, side=s, entry=x.price, stop_points=D, gross_R=x.R.round(4), net_R=net.round(4))).to_csv(ROOT + "/research/volta6/hist2026/trades_2026.csv", index=False)
