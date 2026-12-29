"""volta6/harness.py - the one common test. Same fills, costs, statistics and controls for every agent.

    from volta6 import data, harness as H
    b = data.bars("NQ")
    T = pd.DataFrame({"signal": times, "side": +1/-1, "stop": points, "target": points or inf, "exit": times})
    r = H.run("agent1", "A1-H1", "base", "NQ", b, T)        # refuses unregistered variants, writes the numbers into the book
`signal` = the moment at which everything used is known (end of the last bar used). The harness enters at the open of the bar that starts ONE FULL MINUTE later.
`exit` = clock time at which the position is closed at the open of that bar. Stop first when stop and target fall in one minute; a gap through the stop fills at the open."""
import numpy as np, pandas as pd
from numba import njit
from research.core import stats as ST
from . import data, registry


@njit(cache=True)
def _walk(o, h, l, i0, i1, side, stop, target):
    n = len(i0); out = np.full((n, 5), np.nan)                     # result, mae, mfe, bars held, how (0 stop, 1 target, 2 time)
    for k in range(n):
        a, z, s, d, g = i0[k], i1[k], side[k], stop[k], target[k]; p = o[a]; mae = mfe = 0.0; done = False
        for i in range(a, z):
            bad = (l[i] - p) if s > 0 else (p - h[i]); good = (h[i] - p) if s > 0 else (p - l[i])
            if bad <= -d:
                x = min(s * (o[i] - p), -d) if i > a else -d; out[k, 0], out[k, 1], out[k, 2], out[k, 3], out[k, 4] = x, min(mae, x), mfe, i - a + 1, 0; done = True; break
            if good >= g: out[k, 0], out[k, 1], out[k, 2], out[k, 3], out[k, 4] = g, min(mae, bad), g, i - a + 1, 1; done = True; break
            mae = min(mae, bad); mfe = max(mfe, good)
        if not done:
            x = s * (o[z] - p); out[k, 0], out[k, 1], out[k, 2], out[k, 3], out[k, 4] = x, min(mae, x), max(mfe, x), z - a, 2
    return out


def simulate(b, T, delay=1, tick=None):
    """Trades -> one row each: entry time and price, result in points, R and bp before costs. Trades with no bar within 5 minutes of the entry or 30 of the exit, or over a contract change, are dropped and counted."""
    t = b.ny.to_numpy("datetime64[ns]"); T = T.dropna(subset=["signal", "side", "stop"]).copy(); T = T[(T.side != 0) & (T.stop > 0)]; T["target"] = T.get("target", np.inf); T["target"] = T.target.fillna(np.inf)
    if tick:                                                       # orders can only sit on the price grid: round stop and target AWAY from the entry (fault found by agent 3 on 29 Dec 2026)
        T["stop"] = np.ceil(T.stop / tick - 1e-6) * tick; T["target"] = np.ceil(T.target / tick - 1e-6) * tick
    want = T.signal.to_numpy("datetime64[ns]") + np.timedelta64(delay, "m"); ex = T.exit.to_numpy("datetime64[ns]"); a = np.searchsorted(t, want); z = np.searchsorted(t, ex); n = len(t)
    ok = (z < n) & (a < z); a2, z2 = np.minimum(a, n - 1), np.minimum(z, n - 1); ok &= (t[a2] - want) <= np.timedelta64(5, "m"); ok &= (t[z2] - ex) <= np.timedelta64(30, "m")
    if "contract" in b: c = b.contract.to_numpy(str); ok &= c[a2] == c[z2]
    T, a, z = T[ok], a[ok], z[ok]; r = _walk(b.open.to_numpy(float), b.high.to_numpy(float), b.low.to_numpy(float), a, z, T.side.to_numpy(float), T.stop.to_numpy(float), T.target.to_numpy(float)); p = b.open.to_numpy(float)[a]
    out = T.reset_index(drop=True).assign(entry=t[a], price=p, points=r[:, 0], mae=r[:, 1] / T.stop.to_numpy(float), mfe=r[:, 2] / T.stop.to_numpy(float), held=r[:, 3], how=r[:, 4]); out["R"] = out.points / out.stop; out["bp"] = out.points / out.price * 1e4; out["stop_bp"] = out.stop / out.price * 1e4
    out["day"] = pd.to_datetime(out.signal).dt.normalize(); out.attrs["dropped"] = int((~ok).sum()); return out


def _day(x, R): return pd.Series(np.asarray(R)).groupby(x.day.to_numpy()).sum()


def _t(s): return float(s.mean() / s.std(ddof=1) * np.sqrt(len(s))) if len(s) > 2 and s.std(ddof=1) > 0 else 0.0


def report(x, market, b=None, T=None, sims=2000, seed=0):
    """All numbers of one variant. With `b` and `T` also the like-for-like luck test: direction by coin per day, same times, stops and targets."""
    c = data.COST[market]; cr = c / x.stop_bp; net = x.R - cr; hard = x.R - 2 * cr; dn = _day(x, net); eq = dn.cumsum(); dd = float((eq.cummax().clip(lower=0) - eq).max()); w = net > 0; y = pd.to_datetime(x.day).dt.year; yrs = len(dn.index.year.unique()) or 1
    span = max((x.day.max() - x.day.min()).days / 365.25, 0.5); ann = np.sqrt(len(dn) / span); down = np.sqrt((dn.clip(upper=0) ** 2).mean()); lose = (~w).astype(int); run = int(lose.groupby(w.cumsum()).sum().max()) if len(x) else 0
    o = {"market": market, "n": len(x), "days": len(dn), "dropped": x.attrs.get("dropped"), "per_year": round(len(x) / span), "gross_R": x.R.mean(), "net_R": net.mean(), "hard_R": hard.mean(), "gross_bp": x.bp.mean(), "t_net": _t(dn), "t_gross": _t(_day(x, x.R)),
         "median_stop_bp": x.stop_bp.median(), "cost_R": cr.mean(), "breakeven_bp": x.R.mean() / (1 / x.stop_bp).mean(), "win": w.mean(), "avg_win": net[w].mean(), "avg_loss": net[~w].mean(), "pf": net[w].sum() / max(-net[~w].sum(), 1e-9), "sharpe": dn.mean() / dn.std() * ann if dn.std() else 0, "sortino": dn.mean() / down * ann if down else 0,
         "maxdd_R": dd, "recovery": dn.sum() / dd if dd else np.inf, "losing_run": run, "held_min": x.held.median(), "stopped": (x.how == 0).mean(), "target_hit": (x.how == 1).mean(), "mae": x.mae.mean(), "mfe": x.mfe.mean(), "top10days_share": dn.nlargest(10).sum() / dn.sum() if dn.sum() > 0 else None,
         "net_without_top10": dn.drop(dn.nlargest(10).index).sum() / len(x), "by_year": {int(k): [round(float(v), 3), int(m)] for k, v, m in zip(*(lambda g: (g.mean().index, g.mean(), g.size()))(net.groupby(y)))}, "long_R": net[x.side > 0].mean(), "short_R": net[x.side < 0].mean(), **{f"sees_net_R_at_t{lim}": (lim + 0.84) * dn.std() / np.sqrt(max(len(dn), 1)) * len(dn) / max(len(x), 1) for lim in (2.5, 3.5)}}
    if len(dn) >= 60: q = ST.boot_mean(dn.to_numpy(), alternative="greater", reps=1999, seed=seed); o["boot_p"] = q["p"]; k = len(dn) / len(x); o["net_R_90"] = [q["lo90"] * k, q["hi90"] * k]
    if b is not None and len(x) > 30:
        f = T.copy(); f["side"] = -f.side; F = simulate(b, f, 1, data.TICK[market]); F["k"] = F.signal.astype("int64"); X = x.assign(k=x.signal.astype("int64")); m = X.merge(F[["k", "R"]].drop_duplicates("k"), on="k", suffixes=("", "_flip")); A, B = _day(m, m.R).to_numpy(), _day(m, m.R_flip).to_numpy()
        g = np.random.default_rng(seed).random((sims, len(A))) < 0.5; s = np.where(g, A, B).mean(1); o["coin_p"] = float((1 + (s >= A.mean()).sum()) / (1 + sims)); o["flip_gross_R"] = m.R_flip.mean(); late = simulate(b, T, 2, data.TICK[market]); o["net_one_min_later"] = (late.R - c / late.stop_bp).mean()
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in o.items()}


def trades_needed(edge, limit=2.5, spread=1.0, power=0.84):
    """How many trades a true net edge of `edge` R needs to pass `limit` in 80% of cases. Ask this BEFORE registering a test: +0.08R at a spread of 1R needs about 1,750."""
    return int(np.ceil(((limit + power) * spread / edge) ** 2))


def gate(r, tried=1, neighbours=None):
    """Gate 1 of Volta 5, unchanged. `neighbours` = net R of the settings next to it."""
    need = 3.5 if tried > 20 else 2.5; y = [v[0] for v in r["by_year"].values()]
    c = {"300 trades": r["n"] >= 300, "net >= 0.05R": r["net_R"] >= 0.05, f"t >= {need}": r["t_net"] >= need, "years": sum(v > 0 for v in y) >= min(2, len(y)), "better than coin": r.get("coin_p", 1) <= 0.05, "one minute later still positive": r.get("net_one_min_later", -1) > 0}
    if neighbours is not None: c["neighbours positive"] = all(v > 0 for v in neighbours)
    return {"passes": all(c.values()), **c}


def run(agent, hid, variant, market, b, T, sims=2000):
    registry.allowed(agent, hid, variant); data.check(pd.to_datetime(T.signal), market); x = simulate(b, T, 1, data.TICK[market])
    if len(x) < 30: r = {"market": market, "n": len(x), "note": "fewer than 30 trades"}
    else: r = report(x, market, b, T, sims)
    registry.result(agent, hid, variant, r); r["trades"] = x; return r


def show(r):
    if "net_R" not in r: return f"n {r['n']} (too few)"
    return f"n {r['n']} gross {r['gross_R']:+.3f}R net {r['net_R']:+.3f}R (hard {r['hard_R']:+.3f}) t {r['t_net']:.2f} coin p {r.get('coin_p', 1):.3f} stop {r['median_stop_bp']:.0f}bp win {r['win']:.0%} PF {r['pf']:.2f} DD {r['maxdd_R']:.0f}R later {r.get('net_one_min_later', 0):+.3f} years {r['by_year']}"
