from common import *
from numba import njit
K = 10                                                                   # minutes the limit lives
@njit(cache=True)
def lim(o, h, l, has, i, a, s, d, tick):
    """a = first live minute. Returns filled?, entry price, minutes. Fill only if price trades at least a tick through the limit."""
    n = len(i); out = np.empty((n, 3))
    for k in range(n):
        p = o[i[k], a[k]] - s[k] * d[k]; out[k, 0], out[k, 1], out[k, 2] = 0, o[i[k], a[k] + K], K
        for m in range(a[k], a[k] + K):
            if (s[k] > 0 and l[i[k], m] <= p - tick + 1e-6) or (s[k] < 0 and h[i[k], m] >= p + tick - 1e-6): out[k, 0], out[k, 1], out[k, 2] = 1, p, m - a[k] + 1; break
    return out
def rep(v, day): r = clus(v, day); return round(float(r["mean"]), 3), round(float(r["t"]), 1)
hours = {}
for m in SRC:
    g = matrices(m, ("open", "high", "low", "close"), src=m, grid=True); tick = data.TICK[m]; ok = np.flatnonzero(g["full"] & g["one_contract"]); O, Hh, L, C = g["open"], g["high"], g["low"], g["close"]
    dc = np.zeros_like(C); dc[:, 1:] = np.diff(C, axis=1); dc = np.nan_to_num(dc); cs = np.cumsum(dc ** 2, 1); T = np.arange(180, 926, 5)                          # decision times; bars before T are known, limit live from T+1
    I, A = (x.ravel() for x in np.meshgrid(ok, T, indexing="ij")); sd1 = np.sqrt((cs[I, A - 1] - cs[I, A - 61]) / 60); mv = C[I, A - 1] - C[I, A - 31]; good = (g["has"][I, A + 1]) & (sd1 > 0) & ~np.isnan(mv); I, A, sd1, mv = I[good], A[good], sd1[good], mv[good]
    half = tick                                                          # slippage of a market order: one tick a side, as in the cost model
    for name, f, mom in (("rand_025", .25, 0), ("rand_050", .5, 0), ("rand_100", 1., 0), ("mom_050", .5, 1)):
        if mom: k = np.abs(mv) > sd1 * np.sqrt(30); i, a, s, v = I[k], A[k], np.sign(mv[k]), sd1[k]
        else: i, a, s, v = np.r_[I, I], np.r_[A, A], np.r_[np.ones(len(I)), -np.ones(len(I))], np.r_[sd1, sd1]
        d = np.maximum(np.round(f * v * np.sqrt(K) / tick), 1) * tick; x = lim(O, Hh, L, g["has"], i, a + 1, s, d, tick); p0 = O[i, a + 1]; fill = x[:, 0] == 1
        price = s * (p0 - x[:, 1]) / p0 * 1e4; slip = fill * half / p0 * 1e4; tot = price + slip; end = O[i, a + 61] if a.max() + 61 < 1440 else None; fwd = s * (end / p0 - 1) * 1e4; yr = g["dates"][i].year.to_numpy() if hasattr(g["dates"][i].year, "to_numpy") else np.asarray(g["dates"][i].year)
        cancel = np.where(fill, s * (end - x[:, 1]) / p0 * 1e4 + half / p0 * 1e4, 0) - fwd                                       # unfilled = no trade, against always market
        r = dict(note='correction: tick grid, NQ 2017-2019', n=len(i), days=len(np.unique(i)), offset_bp=round(float(np.median(d / p0) * 1e4), 2), offset_ticks=float(np.median(d / tick)), filled=round(float(fill.mean()), 3), price_saving=rep(price, i), saving_half_tick=rep(price + slip / 2, i), saving_with_slippage=rep(tot, i), se=round(float(clus(tot, i)["se"]), 4), tick_bp=round(float(np.median(tick / p0) * 1e4), 2), when_filled=round(float(price[fill].mean()), 2), when_missed=round(float(price[~fill].mean()), 2),
                 fwd60_market=rep(fwd, i), fwd60_filled=round(float(fwd[fill].mean()), 2), fwd60_missed=round(float(fwd[~fill].mean()), 2), cancel_minus_market=rep(cancel, i), years={int(y): round(float(tot[yr == y].mean()), 3) for y in np.unique(yr)})
        G.result(ME, "A3-H3", f"{m}_{name}", r); print(m, name, r, flush=True); h = a // 60
        for q in range(3, 16): z = h == q; hours[(m, name, q)] = (int(z.sum()), *rep(price[z], i[z]), *rep(tot[z], i[z]), round(float(fill[z].mean()), 2))
q = pd.DataFrame(hours, index=["n", "price_bp", "t_price", "total_bp", "t_total", "filled"]).T; q.index.names = ["market", "variant", "hour"]; q.to_csv("h3_by_hour.csv"); print(q.total_bp.unstack("hour").to_string()); print(q.t_total.unstack("hour").to_string()); print(q.price_bp.unstack("hour").to_string())
