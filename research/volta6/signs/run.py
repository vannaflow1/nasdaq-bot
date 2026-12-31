import sys, os, pathlib, hashlib; ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT), str(ROOT / "research/volta6/viewer_trend")]; sys.dont_write_bytecode = True
import numpy as np, pandas as pd
assert hashlib.sha256((ROOT / "research/volta6/viewer_trend/engine.py").read_bytes()).hexdigest() == "c7f980180551361577248aa32860fb3d4f1e08c689d05a883750a2477de2228e"
from volta6 import data, registry as G; import engine as V
UP = "/mnt/user-data/uploads"; C = "/home/claude/private/signs"; os.makedirs(C, exist_ok=True)
def nt(c, lo, hi):
    z = pd.read_csv(f"{UP}/plbk_data/raw/nt_hist/NQ_{c}_1min.csv", sep=";", comment="#", parse_dates=["time"]); z["ny"] = z.time.dt.tz_localize("Europe/Berlin", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None) - pd.Timedelta(minutes=1); z = z.dropna(subset=["ny"]); td = (z.ny + pd.Timedelta(hours=6)).dt.normalize(); z = z[(td >= lo) & (td < hi)].drop(columns="time"); z["contract"] = c; return z
def nq():
    q = pd.concat([pd.read_parquet(f"{data.KD}/nq_full/NQ_1m_{y}.parquet") for y in range(2014, 2027)]); q["ny"] = pd.to_datetime(q.ts).astype("datetime64[us]") + pd.Timedelta(hours=1); q = q.rename(columns={"sym": "contract"}).drop(columns="ts"); q = q[q.ny < "2026-02-01"]
    n = pd.concat([nt("03-26", "2026-01-31", "2026-03-16"), nt("06-26", "2026-03-16", "2026-06-15"), nt("09-26", "2026-06-15", "2026-09-14"), nt("12-26", "2026-09-14", "2026-12-14")]); n = n[n.ny >= "2026-02-01"]; n["ny"] = n.ny.astype("datetime64[us]")
    q = pd.concat([q, n]); q = q[q.ny.dt.dayofweek < 5].drop_duplicates("ny").sort_values("ny").reset_index(drop=True); return q[["ny", "open", "high", "low", "close", "volume", "contract"]]
def other(m):
    """Day-session closes and opens of ES or YM as a table day x minute. Files: Chicago time, END of the minute."""
    p = f"{C}/{m}.parquet"
    if not os.path.exists(p):
        out = []
        for d in pd.read_csv(f"{UP}/{m}_1min.csv", encoding="utf-8-sig", chunksize=2000000):
            d = d[d.Date >= "2013-12-01"]
            if len(d): d["ny"] = pd.to_datetime(d.Date + " " + d.Time) + pd.Timedelta(minutes=59); k = d.ny.dt.hour * 60 + d.ny.dt.minute - 570; d = d[(k >= 0) & (k < 390)]; out.append(pd.DataFrame({"day": d.ny.dt.normalize(), "k": k[d.index], "o": d.Open.astype(float), "c": d.Close.astype(float)}))
        pd.concat(out).drop_duplicates(["day", "k"]).to_parquet(p)
    d = pd.read_parquet(p); c = d.pivot(index="day", columns="k", values="c").reindex(columns=range(390)); o = d[d.k == 0].set_index("day").o.reindex(c.index); n = c.notna().sum(axis=1); c = c.ffill(axis=1); ok = (n >= 351) & o.notna(); mv = c[ok].div(o[ok], axis=0) - 1; return mv, mv.abs().rolling(14).mean().shift()
def build():
    q = nq(); data.bars = lambda m: q; b, f = V.features("NQ"); sig = V.signals(f); X = {d: V.run("NQ", b, f, sig, trail=0, delay=d) for d in (1, 2)}
    g = data.days("NQ", need=385 / 390, b=b); rg = pd.Series((g["h"].max(1) - g["l"].min(1)) / g["o"][:, 0] * 1e4, index=pd.DatetimeIndex(g["dates"])).rolling(14).mean()
    gx = pd.read_csv(ROOT / "gex_history.csv", parse_dates=["date"]).dropna().drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True); gx["rank"] = gx.iloc[:, 1].rolling(253, min_periods=253).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True)
    ES, YM = other("ES"), other("YM"); F_ = {}
    for d, x in X.items():
        x = x.copy(); x["net"] = x.R - .71 / x.stop_bp; s = x.side.to_numpy(); fs = f.loc[x.signal]; k = fs.k.to_numpy() - 1
        i = gx.date.searchsorted(x.day) - 1; age = (x.day.to_numpy() - gx.date.to_numpy()[np.maximum(i, 0)]) / np.timedelta64(1, "D"); x["S1"] = np.where((i >= 0) & (age <= 5), -gx["rank"].to_numpy()[np.maximum(i, 0)], np.nan)
        j = rg.index.searchsorted(x.day) - 1; x["S2"] = np.where(j >= 0, rg.to_numpy()[np.maximum(j, 0)], np.nan) / x.stop_bp
        x["S3"] = np.where(s > 0, fs.c - fs.up, fs.dn - fs.c) / x.stop
        z = []
        for mv, av in (ES, YM): r = mv.index.get_indexer(x.day); z.append(np.where(r >= 0, s * mv.to_numpy()[np.maximum(r, 0), k] / av.to_numpy()[np.maximum(r, 0), k], np.nan))
        x["S4"] = (z[0] + z[1]) / 2; F_[d] = x
    return F_
SG = ("S1", "S2", "S3", "S4", "ALL"); PER = ((2014, 2016), (2017, 2019), (2020, 2025.99), (2026, 2026.99))
def past(v, n0=50, n1=250):
    """Percentile of each value among the up to 250 values before it."""
    out = np.full(len(v), np.nan)
    for i in range(len(v)):
        if np.isnan(v[i]): continue
        h = v[:i]; h = h[~np.isnan(h)][-n1:]
        if len(h) >= n0: out[i] = (h < v[i]).mean() + (h == v[i]).mean() / 2
    return out
def add(x):
    P = np.column_stack([past(x[c].to_numpy(float)) for c in SG[:4]]); n = (~np.isnan(P)).sum(1); a = np.where(n >= 3, np.nanmean(np.where(n[:, None] > 0, P, 0), 1), np.nan); G_ = {c: np.where(np.isnan(P[:, i]), np.nan, P[:, i] > .5) for i, c in enumerate(SG[:4])}; r = past(a); G_["ALL"] = np.where(np.isnan(r), np.nan, r > .5); return G_
def gap(net, g, day):
    """good minus rest and its t with days as clusters"""
    ok = ~np.isnan(g); y, k, d = net[ok], g[ok] > 0, day[ok]; a, b_ = y[k].mean(), y[~k].mean(); e = np.where(k, (y - a) / k.sum(), -(y - b_) / (~k).sum()); u = pd.factorize(d)[0]; return a, b_, a - b_, (a - b_) / np.sqrt((np.bincount(u, e) ** 2).sum()), int(k.sum()), int((~k).sum())
if __name__ == "__main__":
    F_ = build(); x = F_[1]; per = np.where(x.day < "2017", 0, np.where(x.day < "2020", 1, np.where(x.day < "2026-02-01", 2, 3))); print("TRADES", len(x), "per period", np.bincount(per).tolist(), "(before: 428, 426, 892, 113) | signs available", {c: int(x[c].notna().sum()) for c in SG[:4]})
    print("overlap of the signs (rank correlation)\n", x[list(SG[:4])].corr("spearman").round(2).to_string())
    if sys.argv[1:] != ["RUN"]: sys.exit("data check only, no result shown")
    LOCK = f"{C}/RUN_DONE"; assert not os.path.exists(LOCK), "already run once"; open(LOCK, "w").write("x")
    net, day = x.net.to_numpy(), x.day.to_numpy(); Gd = add(x); G2 = add(F_[2]); n2, d2 = F_[2].net.to_numpy(), F_[2].day.to_numpy(); print(f"\nALL TRADES {net.mean():+.3f}R", [round(float(net[per == i].mean()), 3) for i in range(4)]); T = {}
    for c in SG:
        g = Gd[c]; a, r, d, t, n, m = gap(net, g, day); T[c] = t; P = [gap(net[per == i], g[per == i], day[per == i])[:3] if min((g[per == i] == 1).sum(), (g[per == i] == 0).sum()) > 4 else (np.nan,) * 3 for i in range(4)]; late = gap(n2, G2[c], d2)
        top = pd.Series(net[g == 1]).groupby(day[g == 1]).sum().nlargest(10).index; w = ~np.isin(day, top); no10 = gap(net[w], g[w], day[w])[2]; good = net[g == 1]; dd = good.cumsum(); fall = (np.maximum(np.maximum.accumulate(dd), 0) - dd).max()
        ok = [t >= 2.6, a >= .40, sum(p[2] > 0 for p in P) >= 3, late[2] > 0 and no10 > 0]; print(f"{c:4s} good {a:+.3f}R ({n}) rest {r:+.3f}R ({m}) gap {d:+.3f} t {t:+.2f} | by period good/rest", [f"{p[0]:+.2f}/{p[1]:+.2f}" for p in P], f"| later {late[2]:+.3f} without best 10 days {no10:+.3f} | win {(good > 0).mean():.0%} fall {fall:.0f}R | limits {[bool(o) for o in ok]} {'PASS' if all(ok) else 'FAIL'}")
        G.allowed("m_signs", "SG-1", c); G.result("m_signs", "SG-1", c, {"good_R": round(a, 4), "rest_R": round(r, 4), "t": round(t, 2), "n_good": n, "n_rest": m, "limits": [bool(o) for o in ok]})
    rng = np.random.default_rng(1); yr = pd.DatetimeIndex(day).year.to_numpy(); grp = [np.flatnonzero(yr == y) for y in np.unique(yr)]; best = []
    for _ in range(2000):
        q = np.arange(len(net))
        for k in grp: q[k] = rng.permutation(k)
        best.append(max(gap(net[q], Gd[c], day[q])[3] for c in SG))
    print("SHUFFLE best t", round(max(T.values()), 2), "chance of luck", round(float((1 + (np.array(best) >= max(T.values())).sum()) / 2001), 3), "| 95% of lucky bests below", round(float(np.quantile(best, .95)), 2))
