from common import *
from numba import njit
@njit(cache=True)
def hit(o, h, l, i, a, s, d):
    out = np.full(len(i), -1)
    for k in range(len(i)):
        p = o[i[k], a[k]] - s[k] * d[k]
        for m in range(a[k], 958):
            if (s[k] > 0 and l[i[k], m] <= p) or (s[k] < 0 and h[i[k], m] >= p): out[k] = m; break
    return out
tab = []
for m, bp in (("NQ", 14), ("GC", 30), ("CL", 120)):
    g = matrices(m, ("open", "high", "low", "close"), src=m, grid=True); tk = data.TICK[m]; O, Hh, L, C = (g[k] for k in ("open", "high", "low", "close")); ok = np.flatnonzero(g["full"] & g["one_contract"]); T = np.arange(180, 926, 5); I, A = (x.ravel() for x in np.meshgrid(ok, T, indexing="ij")); k = g["has"][I, A + 1]; I, A = I[k], A[k] + 1
    dc = np.zeros_like(C); dc[:, 1:] = np.diff(C, axis=1); cs = np.cumsum(np.nan_to_num(dc) ** 2, 1)
    i, a = np.r_[I, I], np.r_[A, A]; s = np.r_[np.ones(len(I)), -np.ones(len(I))]; p0 = O[i, a]; d = p0 * bp / 1e4; q = hit(O, Hh, L, i, a, s, d); w = q >= 0; stopped = w.mean(); i, a, s, p0, d, q = (x[w] for x in (i, a, s, p0, d, q)); raw = p0 - s * d; p = np.where(s > 0, np.floor(raw / tk + 1e-6), np.ceil(raw / tk - 1e-6)) * tk; free = s * (raw - p) / p * 1e4      # p = first tradable price at or beyond the stop; free = what the harness fill at `raw` gives away
    far = np.where(s > 0, p - L[i, q], Hh[i, q] - p) / p * 1e4; gap = np.maximum(s * (p - O[i, q]), 0) * (q > a) / p * 1e4; cl = s * (p - C[i, q]) / p * 1e4; nx = s * (p - O[i, q + 1]) / p * 1e4; rng = (Hh[i, q] - L[i, q]) / p * 1e4; vol = np.sqrt(np.maximum(cs[i, q - 1] - cs[i, q - 61], 0) / 60) / p * 1e4; yr = np.asarray(g["dates"][i].year)
    x = pd.DataFrame(dict(day=i, far=far, gap=gap, close=cl, next=nx, rng=rng, hour=q // 60, vol=pd.qcut(vol, 3, labels=["calm", "middle", "wild"]), minute=q)); x["dup"] = x.duplicated(["day", "minute"])
    f = lambda z: dict(n=len(z), far_median=z.far.median(), far_mean=z.far.mean(), far_p90=z.far.quantile(.9), far_p99=z.far.quantile(.99), gap_share=(z.gap > 0).mean(), gap_mean=z.gap.mean(), close_mean=z.close.mean(), next_mean=z.next.mean())
    r = {k: round(float(v), 3) for k, v in f(x).items()}; r.update(note='correction: tick grid, NQ 2017-2019', off_grid_gift_bp=round(float(free.mean()), 3), days=int(x.day.nunique()), stopped=round(float(stopped), 3), t_close=round(float(clus(cl, i)["t"]), 1), t_next=round(float(clus(nx, i)["t"]), 1), tick_bp=round(float(np.median(data.TICK[m] / p) * 1e4), 2), years={int(y): round(float(far[yr == y].mean()), 2) for y in np.unique(yr)})
    G.result(ME, "A3-H4", f"{m}_stop{bp}", r); print(m, r)
    for key in ("hour", "vol"):
        for v, z in x.groupby(key, observed=True): tab.append(dict(market=m, by=key, value=v, **f(z)))
t = pd.DataFrame(tab).round(2); t.to_csv("h4_by_hour_vol.csv", index=False); print(t.to_string())
