from common import *
def resid(f, r, win=120, need=60):
    fz, rz = past_z(f), past_z(r); q = pd.DataFrame(dict(f=fz, r=rz)); o = np.full(len(f), np.nan)
    for i in range(len(f)):
        p = q.iloc[max(0, i - win):i].dropna()
        if len(p) >= need and not np.isnan(fz[i] + rz[i]): B = np.polyfit(p.r, p.f, 1); o[i] = fz[i] - B[0] * rz[i] - B[1]
    return o, rz
def ols(y, X):
    X = np.column_stack([np.ones(len(y)), X]); A = np.linalg.inv(X.T @ X); b = A @ X.T @ y; e = y - X @ b; V = A @ (X.T * e ** 2) @ X @ A * len(y) / (len(y) - X.shape[1]); return b, b / np.sqrt(np.diag(V))
def go(name, x, rz, y, dates):
    k = ~np.isnan(x + rz + y); x, rz, y, yr = x[k] / np.std(x[k]), rz[k], y[k], dates[k].year; b, t = ols(y, x); b2, t2 = ols(y, np.column_stack([x, rz])); q = np.quantile(x, [.2, .8]); T, B = y[x >= q[1]], y[x <= q[0]]
    r = dict(n=int(k.sum()), slope_bp=b[1], t=t[1], slope_given_move=b2[1], t_given_move=t2[1], top5th=T.mean(), bottom5th=B.mean(), t_top_bottom=(T.mean() - B.mean()) / np.sqrt(T.var() / len(T) + B.var() / len(B)), seen80=2.8 * abs(b[1] / t[1])); r = {a: round(float(v), 2) if a != "n" else v for a, v in r.items()}
    r["years"] = {int(z): round(float(ols(y[yr == z], x[yr == z])[0][1]), 1) for z in np.unique(yr)}; G.result(ME, "A3-H2", name, r); print(name, r)
for m, a in (("NQ", 570), ("GC", 500), ("CL", 540)):
    cols = ("open", "high", "low", "close", "buy", "sell", "volume") + (("buy_s1", "sell_s1", "buy_s10", "sell_s10") if m == "NQ" else ()); g = matrices(m, cols); ok = g["full"] & g["one_contract"]; idx = np.flatnonzero(ok); W = slice(a, 720)
    vol = g["volume"][idx][:, W].sum(1); r = (g["close"][idx, 719] / g["open"][idx, a] - 1) * 1e4; y = (g["open"][idx, 959] / g["open"][idx, 721] - 1) * 1e4; d = g["dates"][idx]
    for nm, suf in (("all", ""), ("size1", "_s1"), ("size10", "_s10")) if m == "NQ" else (("all", ""),):
        F = (g["buy" + suf][idx][:, W].sum(1) - g["sell" + suf][idx][:, W].sum(1)) / vol; x, rz = resid(F, r); go(f"{m}_{nm}", x, rz, y, d)
b = data.days("NQ"); t = data.bars("TICK5"); w = t[t.ny.dt.hour < 12]; f = w.groupby(w.ny.dt.normalize()).close.mean().reindex(b["dates"]).to_numpy(); r = (b["c"][:, 149] / b["o"][:, 0] - 1) * 1e4; y = (b["o"][:, 389] / b["o"][:, 151] - 1) * 1e4; x, rz = resid(f, r); go("NQ_breadth", x, rz, y, b["dates"])
