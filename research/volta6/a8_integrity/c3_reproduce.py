"""a8 check 3: published numbers rebuilt from the written rules. Own code; only volta6.data.bars is imported."""
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6.data import bars
VIX = pd.read_csv("/home/claude/nasdaq-bot/knowledge/macro_daily.csv", usecols=["date", "vix"]).query("date < '2020-01-01'").dropna(); VIX = pd.Series(VIX.vix.to_numpy(float), index=pd.DatetimeIndex(VIX.date))
tt = lambda x: float(np.mean(x) / np.std(x, ddof=1) * np.sqrt(len(x)))
def cube(m):
    """date -> 390 x 5 array (o h l c v) for 09:30-15:59, days with at least 351 bars; gaps carry the last close forward."""
    b = bars(m); b = b[(b.ny.dt.time >= pd.Timestamp("09:30").time()) & (b.ny.dt.time < pd.Timestamp("16:00").time())]; out, con = {}, {}
    for d, x in b.groupby(b.ny.dt.normalize()):
        if len(x) < 351: continue
        k = ((x.ny - d).dt.total_seconds() // 60 - 570).astype(int).to_numpy(); a = np.full((390, 5), np.nan); a[k] = x[["open", "high", "low", "close", "volume"]].to_numpy(float); last = a[k[0], 0]
        for i in range(390):
            if np.isnan(a[i, 0]): a[i] = (last, last, last, last, 0)
            last = a[i, 3]
        out[d] = a; con[d] = x.contract.iloc[-1] if "contract" in x else None
    return out, con
C = {m: cube(m) for m in ("ES", "NQ", "RTY", "YM")}
def prev(m, strict=False):
    """Yesterday's 15:59 close; NaN over a roll. Without a contract column: blank on days 6-15 of Mar, Jun, Sep, Dec. strict: also blank when a half day or holiday session lies between."""
    X, con = C[m]; D = list(X); p = {D[0]: np.nan}; every = sorted(set(bars(m).ny.dt.normalize())) if strict else None
    for a, d in zip(D, D[1:]):
        roll = con[a] != con[d] if con[d] is not None else (d.month in (3, 6, 9, 12) and 6 <= d.day <= 15); skip = strict and every.index(d) - every.index(a) > 1; p[d] = np.nan if roll or skip else X[a][389, 3]
    return p

def es_time(m="ES", k=120, cost=1.0, tick=.25, delay=1):
    """With the move 09:30 to minute k, entry open of minute k+delay, stop = forecast volatility of the rest of the day, out at the 15:59 open."""
    X, _ = C[m]; D = list(X); p = prev(m); rv = lambda a, i, j: np.sqrt((np.diff(np.log(np.r_[a[i, 0], a[i:j, 3]])) ** 2).sum()) * 1e4; full = np.array([rv(X[d], 0, 390) for d in D]); L = np.log(full); ret = np.array([np.log(X[d][389, 3] / p[d]) * 1e4 for d in D]); fall = np.nan_to_num(np.maximum(-ret / full, 0)); y = np.array([np.log(rv(X[d], k, 390)) for d in D]); F = []; Y = []; R = []; bp = []; made = 0; day = []
    for i, d in enumerate(D):
        if i < 22: continue
        x = np.array([1, L[i - 1], L[i - 5:i].mean(), L[i - 22:i].mean(), fall[i - 1], np.log(VIX[VIX.index < d].iloc[-1]), np.log(rv(X[d], 0, k))])
        if len(F) >= 60:
            made += 1; s = np.exp(x @ np.linalg.lstsq(np.array(F), np.array(Y), rcond=None)[0]); a = X[d]; side = np.sign(a[k - 1, 3] - a[0, 0])
            if made >= 20 and side:
                st = np.ceil(s * 1e-4 * a[k - 1, 3] / tick - 1e-6) * tick; e = a[k + delay, 0]; r = side * (a[389, 0] - e)
                for j in range(k + delay, 389):
                    if (a[j, 2] <= e - st) if side > 0 else (a[j, 1] >= e + st): r = -st if j == k + delay else min(-st, side * (a[j, 0] - e)); break
                R.append(r / st - cost / (st / e * 1e4)); bp.append(r / e * 1e4); day.append(d)
        F.append(x); Y.append(y[i])
    return pd.DataFrame({"R": R, "bp": bp}, index=pd.DatetimeIndex(day))

def band(m, strict=False, delay=1):
    X, _ = C[m]; D = list(X); p = prev(m, strict); mv = [np.abs(X[d][:, 3] / X[d][0, 0] - 1) for d in D]; T = []
    for i in range(14, len(D)):
        a, pc = X[D[i]], p[D[i]]
        if np.isnan(pc): continue
        s = np.mean(mv[i - 14:i], 0); up, dn = max(a[0, 0], pc) * (1 + s), min(a[0, 0], pc) * (1 - s); vw = np.cumsum(a[:, 1:4].mean(1) * a[:, 4]) / np.maximum(np.cumsum(a[:, 4]), 1); pos = 0
        for q in range(30, 390, 30):
            c, f = a[q - 1, 3], a[min(q + delay, 389), 0]; hi, lo = max(up[q - 1], vw[q - 1]), min(dn[q - 1], vw[q - 1])
            if (pos == 1 and c < hi) or (pos == -1 and c > lo): T.append((D[i], pos * (f / e - 1) * 1e4)); pos = 0
            if pos == 0 and (c > hi or c < lo): pos, e = (1 if c > hi else -1), f
        if pos: T.append((D[i], pos * (a[389, 0] / e - 1) * 1e4))
    return pd.DataFrame(T, columns=["day", "bp"])

def pair(A="NQ", B="RTY", strict=False):
    """Short the overnight leader, long the laggard, 09:31 to 15:59. A leg sized by the 60-day beta of B on A (40 days at least)."""
    pa, pb = prev(A, strict), prev(B, strict); rows = [(d, C[A][0][d][0, 0] / pa[d] - 1, C[B][0][d][0, 0] / pb[d] - 1, C[A][0][d][389, 0] / C[A][0][d][1, 0] - 1, C[B][0][d][389, 0] / C[B][0][d][1, 0] - 1) for d in C[A][0] if d in C[B][0]]; x = pd.DataFrame(rows, columns=["d", "na", "nb", "a", "b"]).dropna().set_index("d"); out = []
    for i in range(40, len(x)):
        z = x.iloc[max(0, i - 60):i]; be = np.cov(z.b, z.a)[0, 1] / z.a.var(); r = x.iloc[i]; out.append((x.index[i], np.sign(r.nb - r.na) * (be * r.a - r.b) * 1e4, .71 * be + 1.6))
    return pd.DataFrame(out, columns=["d", "bp", "cost"]).set_index("d")

if __name__ == "__main__":
    x = es_time(); print(f"(a) ES 11:30: n {len(x)} gross {x.bp.mean():+.2f} bp net {x.R.mean():+.4f}R t {tt(x.R):.2f}   | claimed n 391, +0.126R, t 2.80 (rerun), +0.130R t 2.86 (before the tick fix)")
    x = es_time("YM", cost=1.0, tick=1.0); print(f"    YM 11:30: n {len(x)} net {x.R.mean():+.4f}R t {tt(x.R):.2f}   | claimed 394, +0.031R, 0.65")
    for m, c, w in (("NQ", .71, "588, +6.29, net t 2.72"), ("ES", 1., "397, +3.84, net t 1.36"), ("YM", 1., "364, +2.79, 0.83"), ("RTY", 1.6, "490, +3.92, 1.02")):
        for st in (False, True): x = band(m, st); n = (x.bp - c).groupby(x.day).sum(); print(f"(b) band {m}{' without stale closes' if st else ''}: n {len(x)} gross {x.bp.mean():+.2f} bp net t {tt(n):.2f}   | claimed {w}")
    for st in (False, True): x = pair(strict=st); print(f"(c) hedged NQ-RTY{' without stale closes' if st else ''}: n {len(x)} gross {x.bp.mean():+.2f} t {tt(x.bp):.2f} net {(x.bp - x.cost).mean():+.2f} net t {tt(x.bp - x.cost):.2f}   | claimed 495, +5.41, 2.17")
    # (d) a1: RTY, half-hour moves of usual size or more, by relative volume, held to 15:59
    X = C["RTY"][0]; D = list(X); H = []; Lw = []
    for k in range(30, 330, 30):
        mv = np.array([np.log(X[d][k - 1, 3] / X[d][k - 30, 0]) for d in D]); vo = np.array([X[d][k - 30:k, 4].sum() for d in D])
        for i in range(20, len(D)):
            if abs(mv[i]) < np.abs(mv[i - 20:i]).mean(): continue
            q = vo[i] / vo[i - 20:i].mean(); f = np.sign(mv[i]) * np.log(X[D[i]][389, 0] / X[D[i]][k + 1, 0]) * 1e4
            if q >= 1.3: H.append((D[i], f))
            if q < 1: Lw.append((D[i], f))
    for n, z, w in (("high volume", H, "805, +1.8, 0.69"), ("low volume", Lw, "?, +4.9, 2.41")): z = pd.DataFrame(z, columns=["d", "f"]); e = (z.f - z.f.mean()).groupby(z.d).sum(); print(f"(d) a1 RTY to the end, {n}: n {len(z)} {z.f.mean():+.2f} bp t {z.f.mean() / np.sqrt((e ** 2).sum()) * len(z):.2f}   | claimed {w}")
    # (d2) a2: RTY against ES, residual after 120 minutes, beta from half-hour returns of 40 days, faded beyond 1 z
    J = [d for d in C["RTY"][0] if d in C["ES"][0]]; P = lambda m, d: np.diff(np.log(np.r_[C[m][0][d][0, 0], C[m][0][d][29::30, 3]])); ra, rb = np.array([P("RTY", d) for d in J]), np.array([P("ES", d) for d in J]); mm = lambda m: np.array([C[m][0][d][119, 3] / C[m][0][d][0, 0] - 1 for d in J]); fw = lambda m: np.array([C[m][0][d][389, 0] / C[m][0][d][121, 0] - 1 for d in J]); ma, mb, fa, fb = mm("RTY"), mm("ES"), fw("RTY"), fw("ES"); o = []
    for i in range(40, len(J)):
        s = slice(i - 40, i); be = (ra[s] * rb[s]).sum() / (rb[s] ** 2).sum(); z = (ma[i] - be * mb[i]) / np.std(ma[s] - be * mb[s], ddof=1)
        if abs(z) >= 1: o.append(-np.sign(z) * (fa[i] - be * fb[i]) * 1e4)
    print(f"(d2) a2 RTY/ES 120: n {len(o)} fade {np.mean(o):+.2f} t {tt(o):.2f}   | claimed 102, +0.9, 0.3")
    # is 11:30 one lucky minute? Every 10 minutes, and the paired difference with its neighbours (reviewer's diagnostic, not a new variant to trade)
    S = {k: es_time("ES", k) for k in range(60, 250, 10)}; print("ES net R by entry time:", {f"{(570 + k) // 60}:{(570 + k) % 60:02d}": round(float(v.R.mean()), 3) for k, v in S.items()})
    for k in (90, 100, 110, 130, 140, 150): j = S[120].R.to_frame("a").join(S[k].R.rename("b"), how="inner"); print("  11:30 minus", f"{(570 + k) // 60}:{(570 + k) % 60:02d}", round((j.a - j.b).mean(), 3), "t", round(tt(j.a - j.b), 2), "corr", round(j.a.corr(j.b), 2))
    a = pd.concat([v.R for v in S.values()], axis=1).mean(1); print("  mean of all 19 entry times:", round(a.mean(), 3), "t", round(tt(a), 2))
    x = {m: band(m) for m in ("ES", "YM", "RTY")}; q = pd.concat([(v.bp - c).groupby(v.day).sum() for (m, v), c in zip(x.items(), (1., 1., 1.6))], axis=1, keys=list(x)); q = q[q.index < "2019"]; z = q.fillna(0).mean(1); r = q.fillna(0); r.loc[r.index < "2017-07-28", "RTY"] = np.nan; r = r.mean(1); print("R2-H1 mean of three: as run", round(z.mean(), 2), round(tt(z), 2), "| RTY not counted as 0 before it exists", round(r.mean(), 2), round(tt(r), 2))
