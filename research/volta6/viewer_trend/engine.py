"""Own rebuild of the viewer's intraday trend rule from its description. Prices only through volta6.data (2017-2019)."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from numba import njit
from volta6 import data, harness as H


def five(b):
    """5-minute bars from minute bars, stamped with their END."""
    e = b.ny.dt.floor("5min") + pd.Timedelta(minutes=5); g = b.groupby(e.to_numpy()); f = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last()}); f.index.name = "end"; return f


def features(market, look=14):
    b = data.bars(market); f = five(b); c = f.c; pc = c.shift()
    f["ema"] = c.ewm(span=16, adjust=False).mean(); f["atr"] = np.maximum(f.h - f.l, np.maximum((f.h - pc).abs(), (f.l - pc).abs())).rolling(14).mean()
    f["er"] = (c - c.shift(20)).abs() / c.diff().abs().rolling(20).sum()
    g = data.days(market, need=385 / 390, b=b); O = g["o"][:, 0]; mv = pd.DataFrame(np.abs(g["c"] / O[:, None] - 1)); m = mv.rolling(look).mean().shift().to_numpy()      # 14 EARLIER full sessions
    P = g["prev_close"]; P = np.where(np.isfinite(P), P, O); hi, lo = np.maximum(O, P), np.minimum(O, P)
    t = f.index; day = t.normalize(); k = ((t - day).total_seconds() // 60).astype(int) - 570; i = g["dates"].get_indexer(day); ok = (i >= 0) & (k >= 5) & (k <= 390); up = np.full(len(f), np.nan); dn = up.copy()
    up[ok] = hi[i[ok]] * (1 + m[i[ok], k[ok] - 1]); dn[ok] = lo[i[ok]] * (1 - m[i[ok], k[ok] - 1]); f["up"], f["dn"], f["k"] = up, dn, k
    return b, f


def signals(f, brk=8, er=0.40, band=True, ma=True, use_break=True):
    hh, ll = f.h.rolling(brk).max().shift(), f.l.rolling(brk).min().shift(); w = (f.k >= 10) & (f.k < 330) & f.up.notna() & f.atr.gt(0); L, S = w.copy(), w.copy()
    if ma: L &= (f.c > f.ema) & (f.ema > f.ema.shift(3)); S &= (f.c < f.ema) & (f.ema < f.ema.shift(3))
    if use_break: L &= f.c > hh; S &= f.c < ll
    if er: L &= f.er > er; S &= f.er > er
    if band: L &= f.c > f.up; S &= f.c < f.dn
    L, S = L & ~S, S & ~L; return L.astype(int).to_numpy() - S.astype(int).to_numpy()


@njit(cache=True)
def _trade(o, h, l, mod, a5, i, z, s, d, trail, tick):
    """One trade from minute bar i, out at the open of bar z. Stop moves only when a 5-minute bar is complete. Returns result, mae, mfe, exit bar, how."""
    p = o[i]; stop = p - s * d; best = p; mae = mfe = 0.0
    for j in range(i, z):
        if trail > 0 and j > i and mod[j] // 5 != mod[j - 1] // 5 and a5[j] > 0:
            x = best - s * trail * a5[j]; x = np.floor(x / tick + 1e-6) * tick if s > 0 else np.ceil(x / tick - 1e-6) * tick
            if s * (x - stop) > 0: stop = x
        bad = l[j] if s > 0 else h[j]; good = h[j] if s > 0 else l[j]
        if s * (o[j] - stop) <= 0 and j > i: r = s * (o[j] - p); return r, min(mae, r), mfe, j, 0
        if s * (bad - stop) <= 0: r = s * (stop - p); return r, min(mae, r), mfe, j, 0
        if s * (good - best) > 0: best = good
        mae = min(mae, s * (bad - p)); mfe = max(mfe, s * (good - p))
    r = s * (o[z] - p); return r, min(mae, r), max(mfe, r), z, 2


@njit(cache=True)
def _go(o, h, l, mod, a5, sig, at, endbar, inside, dayno, dist, trail, tick, rearm):
    """at = minute bar of the entry for each 5-minute bar (-1: none), endbar = minute bar of the 15:55 exit of that day."""
    out = []; busy = -1; armed = True; last = -1
    for q in range(len(sig)):
        if dayno[q] != last: last = dayno[q]; armed = True; busy = -1
        if at[q] < 0: continue
        if at[q] <= busy: continue                               # still in a trade when this bar ends
        if not armed:
            if inside[q] or not rearm: armed = True
            if rearm: continue
        if sig[q] == 0 or endbar[q] <= at[q]: continue
        d = np.ceil(dist[q] / tick - 1e-6) * tick; r = _trade(o, h, l, mod, a5, at[q], endbar[q], sig[q], d, trail, tick); out.append((float(q), float(at[q]), d, r[0], r[1], r[2], float(r[3]), float(r[4]))); busy = r[3]; armed = False
    return out


def run(market, b, f, sig, trail=3.5, delay=1, band=True, stopx=2.0):
    """All trades of one variant as the harness wants them, plus R_flip = same entry, opposite side, same exits."""
    tick = data.TICK[market]; t = b.ny.to_numpy("datetime64[ns]"); n = len(t); end = f.index.to_numpy("datetime64[ns]"); want = end + np.timedelta64(delay, "m"); a = np.searchsorted(t, want); a = np.where((a < n) & (t[np.minimum(a, n - 1)] - want <= np.timedelta64(1, "m")), a, -1)
    day = f.index.normalize(); out = (day + pd.Timedelta(minutes=955)).to_numpy("datetime64[ns]"); z = np.searchsorted(t, out); z = np.where((z < n) & (t[np.minimum(z, n - 1)] - out <= np.timedelta64(5, "m")), z, -1); k = f.k.to_numpy(); a = np.where((k >= 5) & (k <= 390), a, -1)
    o, h, l = (b[c].to_numpy(float) for c in ("open", "high", "low")); mod = (b.ny.dt.hour * 60 + b.ny.dt.minute).to_numpy(); e = np.searchsorted(end, b.ny.dt.floor("5min").to_numpy("datetime64[ns]"), side="right") - 1; a5 = np.where(e >= 0, f.atr.to_numpy()[np.maximum(e, 0)], 0.0); a5 = np.nan_to_num(a5)
    c = f.c.to_numpy(); inside = (c <= f.up.to_numpy()) & (c >= f.dn.to_numpy()); dn = pd.factorize(day)[0]
    R = _go(o, h, l, mod, a5, sig, a, z, inside, dn, np.nan_to_num(stopx * f.atr.to_numpy()), trail, tick, band); q = np.array([r[0] for r in R], int); x = pd.DataFrame(R, columns=["q", "i", "stop", "points", "mae", "mfe", "x", "how"]); i = x.i.to_numpy(int)
    fl = [_trade(o, h, l, mod, a5, i[j], z[q[j]], -sig[q[j]], x.stop[j], trail, tick)[0] for j in range(len(x))]
    x = x.assign(signal=f.index[q], side=sig[q], price=o[i], entry=t[i], held=x.x - x.i, R=x.points / x.stop, R_flip=np.array(fl) / x.stop); x["bp"] = x.points / x.price * 1e4; x["stop_bp"] = x.stop / x.price * 1e4; x["mae"] /= x.stop; x["mfe"] /= x.stop; x["day"] = x.signal.dt.normalize(); x.attrs["dropped"] = 0; return x


def judge(x, market, late=None, sims=5000):
    r = H.report(x, market); r["total_net_R"] = round(float((x.R - data.COST[market] / x.stop_bp).sum()), 1); r["gross_total_R"] = round(float(x.R.sum()), 1); r["points_cost_05"] = round(float((x.points - 0.72).div(x.stop).mean()), 4) if market == "NQ" else None
    A, B = H._day(x, x.R).to_numpy(), H._day(x, x.R_flip).to_numpy(); g = np.random.default_rng(0); s = np.array([np.where(g.random(len(A)) < .5, A, B).mean() for _ in range(sims)]); r["coin_p"] = round(float((1 + (s >= A.mean()).sum()) / (1 + sims)), 4)
    a, bb = x.R.to_numpy(), x.R_flip.to_numpy(); s = np.array([np.where(g.random(len(a)) < .5, a, bb).sum() for _ in range(sims)]); r["coin_trade_p"] = round(float((1 + (s >= a.sum()).sum()) / (1 + sims)), 4); r["coin_median_gross_R"] = round(float(np.median(s)), 1); r["flip_gross_R"] = round(float(bb.mean()), 4)
    if late is not None: r["net_one_min_later"] = round(float((late.R - data.COST[market] / late.stop_bp).mean()), 4)
    return r
