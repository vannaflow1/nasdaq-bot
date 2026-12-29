import sys; sys.path[:0] = ["/home/claude/nasdaq-bot", "/home/claude/nasdaq-bot/research/volta6/a4_volatility"]
import numpy as np, pandas as pd, importlib.util
from volta6 import data, registry as G, harness as H
ME = "m_round2"; A = "/home/claude/nasdaq-bot/research/volta6/"
def imp(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
a4 = imp("a4", A + "a4_volatility/common.py"); a2 = imp("a2", A + "a2_reversion/lib.py")
def t(s): return float(s.mean() / s.std(ddof=1) * np.sqrt(len(s))) if len(s) > 2 else 0.0
def book(h, v, gross, cost, day, **k):
    """gross = bp per trade."""
    G.allowed(ME, h, v); g = pd.Series(np.asarray(gross, float)); n = g - cost; d = pd.DatetimeIndex(day); D, N = g.groupby(d).sum(), n.groupby(d).sum()
    r = dict(n=len(g), days=len(D), gross_bp=g.mean(), net_bp=n.mean(), t_gross=t(D), t_net=t(N), sees_bp=2.49 * N.std() / np.sqrt(len(N)) * len(N) / len(g), by_year={int(y): round(float(x), 2) for y, x in n.groupby(d.year).mean().items()}, without_best10_net_bp=float(N.drop(N.nlargest(10).index).sum() / len(g)), **k)
    r = {a: round(float(b), 3) if isinstance(b, (float, np.floating)) else b for a, b in r.items()}; G.result(ME, h, v, r); print(h, v, r, flush=True); return N

def band(g, look=14, delay=1):
    """Published noise band (tools/paper_replication.py), but filled one full minute after each look."""
    O, H_, L, C, V, pc = (g[k] for k in ("o", "h", "l", "c", "v", "prev_close")); tp = (H_ + L + C) / 3; vw = np.cumsum(tp * V, 1) / np.maximum(np.cumsum(V, 1), 1); mv = np.abs(C / O[:, :1] - 1); out = []
    for i in range(look, len(O)):
        if not np.isfinite(pc[i]): continue
        s = mv[i - look:i].mean(0); hi, lo = max(O[i, 0], pc[i]), min(O[i, 0], pc[i]); pos = 0; ep = k0 = 0
        for m in list(range(30, 390, 30)) + [389 - delay]:
            c = C[i, m - 1]; ub, lb, v = hi * (1 + s[m - 1]), lo * (1 - s[m - 1]), vw[i, m - 1]; last = m == 389 - delay; f = O[i, m + delay]
            if pos and (last or (pos > 0 and c < max(ub, v)) or (pos < 0 and c > min(lb, v))): out.append((g["dates"][i], pos, pos * (f / ep - 1) * 1e4)); pos = 0
            if not pos and not last:
                pos = 1 if c > max(ub, v) else -1 if c < min(lb, v) else 0
                if pos: ep = f
    return pd.DataFrame(out, columns=["day", "side", "bp"])

DAY = {}
if __name__ == "__main__":
    g = {m: data.days(m) for m in ("ES", "YM", "RTY", "NQ")}
    for m in ("ES", "YM", "RTY", "NQ"): x = band(g[m]); DAY["band_" + m] = book("R2-H1", "band_" + m, x.bp, data.COST[m], x.day, long_bp=x.bp[x.side > 0].mean(), short_bp=x.bp[x.side < 0].mean())
    q = pd.concat([DAY["band_" + m] for m in ("ES", "YM", "RTY")], axis=1).fillna(0).loc[lambda z: z.index < "2019"]; book("R2-H1", "band_ES_YM_RTY_mean", q.mean(1), 0, q.index, note="net of cost, sum of the day's trades, averaged over the three")
    def late(m, k):
        x = a4.load(m); d = x["dates"]; s, _ = a4.forecast(a4.rv(x, k, 390), x["full"], x["ret"], d, np.log(a4.rv(x, 0, k))); px = x["c"][:, k - 1]; s[:np.flatnonzero(np.isfinite(s))[19]] = np.nan
        return x["b"], pd.DataFrame({"signal": d + pd.Timedelta(minutes=570 + k), "side": np.sign(px - x["o"][:, 0]), "stop": s * 1e-4 * px, "target": np.inf, "exit": d + pd.Timedelta(hours=15, minutes=59)})
    for v, k in (("ES_1030", 60), ("ES_1100", 90), ("ES_1130_rerun", 120), ("ES_1200", 150), ("ES_1230", 180), ("ES_1300", 210), ("ES_1330", 240)):
        b, T = late("ES", k); r = H.run(ME, "R2-H2", v, "ES", b, T); print(v, H.show(r), flush=True); z = r["trades"]; DAY[v] = pd.Series((z.R - data.COST["ES"] / z.stop_bp).to_numpy(), index=z.day)
    b, T = late("YM", 120); r = H.run(ME, "R2-H2", "YM_1130", "YM", b, T); print("YM_1130", H.show(r), H.gate(r, 25)); z = r["trades"]; DAY["YM_1130"] = pd.Series((z.R - 1 / z.stop_bp).to_numpy(), index=z.day); L = []
    for k in (60, 90, 120, 150, 180, 210, 240): b, T = late("YM", k); z = H.simulate(b, T, 1, 1.0); L.append(pd.Series((z.R - 1 / z.stop_bp).to_numpy(), index=z.day))
    q = pd.concat(L, axis=1).mean(1); G.allowed(ME, "R2-H2", "YM_all_times_mean"); w = dict(n=len(q), net_R=round(q.mean(), 4), t=round(t(q), 2), each=[round(s.mean(), 3) for s in L], by_year={int(y): round(s, 3) for y, s in q.groupby(q.index.year).mean().items()}); G.result(ME, "R2-H2", "YM_all_times_mean", w); print("YM_all_times_mean", w)
    P = []
    for A1, B1 in (("RTY", "ES"), ("RTY", "YM"), ("NQ", "ES"), ("NQ", "YM")):
        f = lambda m: pd.DataFrame({"co": g[m]["o"][:, 0] / g[m]["prev_close"] - 1, "oc": g[m]["o"][:, 389] / g[m]["o"][:, 1] - 1}, index=g[m]["dates"]); a, c = f(A1), f(B1); j = a.join(c, lsuffix="_a", rsuffix="_b", how="inner").dropna()
        be = (j.oc_a.rolling(60, min_periods=40).cov(j.oc_b) / j.oc_b.rolling(60, min_periods=40).var()).shift(1); j = j[be.notna()]; be = be[be.notna()]; s = -np.sign(j.co_a - j.co_b); P.append(book("R2-H3", f"{A1}_{B1}", s * (j.oc_a - be * j.oc_b) * 1e4, (data.COST[A1] + be.abs() * data.COST[B1]).reset_index(drop=True), j.index, beta=be.mean()))
    q = pd.concat(P, axis=1).mean(1); book("R2-H3", "mean_of_pairs", q, 0, q.index, note="net of cost")
    vix = pd.read_csv("/home/claude/nasdaq-bot/knowledge/macro_daily.csv", usecols=["date", "vix"]); vix = vix[vix.date.astype(str) < "2020-01-01"].dropna(); vd, vv = pd.DatetimeIndex(vix.date), vix.vix.to_numpy(float); low = []
    for m in ("ES", "YM", "NQ", "GC"):
        x = a2.fast(m, "day", 4).dropna(subset=["f60"]); hi = vv[np.searchsorted(vd, pd.DatetimeIndex(x.date), side="left") - 1] >= 20; y = x[hi]; book("R2-H4", m + "_vix20", -y.f60, data.COST[m], y.date, after30=-y.f30.mean(), after_fall=-y.f60[y.dir < 0].mean(), after_rise=-y.f60[y.dir > 0].mean())
        if m != "GC": y = x[~hi]; low.append((-y.f60 - data.COST[m]).groupby(y.date).sum())
    q = pd.concat(low, axis=1).mean(1); book("R2-H4", "ES_YM_NQ_mean_vix_below20", q, 0, q.index, note="net of cost, per day")
    pd.concat(DAY, axis=1).to_parquet("/home/claude/private/round2_days.parquet")
