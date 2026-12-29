"""Shared pieces of a2_reversion: calendar cut, pair residuals, two-leg simulator, fast-move events, Asia overextension."""
import os, sys; ROOT = "/home/claude/nasdaq-bot"; sys.path.insert(0, ROOT)
import numpy as np, pandas as pd
from volta6 import data, registry as G, harness as H
ME = "a2_reversion"


def t(x): x = np.asarray(x, float); return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) > 2 else 0.0


def slope(z, y):
    """OLS of y on z with White errors: slope (bp per 1 z) and t."""
    x = z - z.mean(); b = (x * y).sum() / (x * x).sum(); e = y - y.mean() - b * x; return float(b), float(b / np.sqrt((x * x * e * e).sum()) * (x * x).sum())


def two_leg(entA, exA, entB, exB, beta, side, cA, cB):
    """Side * (1 unit of A minus beta units of B), in bp of A's value. Returns gross and net of both legs' round trips."""
    g = side * ((exA / entA - 1) - beta * (exB / entB - 1)) * 1e4; return g, g - cA - np.abs(beta) * cB


def pair(A, B, T, look=40, exit_min=389):
    """One row per day. Residual of 09:30 to 09:30+T minutes, beta and size from the 40 days BEFORE. Entry at the open of minute T+1, exit at the open of 15:59."""
    a, b = data.days(A), data.days(B); D = a["dates"].intersection(b["dates"]); ia, ib = a["dates"].get_indexer(D), b["dates"].get_indexer(D)
    P = lambda g, i: np.c_[g["o"][i, 0], g["c"][i][:, 29::30]]
    ra, rb = np.diff(np.log(P(a, ia)), axis=1), np.diff(np.log(P(b, ib)), axis=1); ma = a["c"][ia, T - 1] / a["o"][ia, 0] - 1; mb = b["c"][ib, T - 1] / b["o"][ib, 0] - 1; rows = []
    for k in range(look, len(D)):
        s = slice(k - look, k); be = (ra[s] * rb[s]).sum() / (rb[s] ** 2).sum(); past = ma[s] - be * mb[s]; rows.append((D[k], be, (ma[k] - be * mb[k]) / past.std(ddof=1), past.std(ddof=1) * 1e4))
    x = pd.DataFrame(rows, columns=["date", "beta", "z", "size_bp"]); j = np.arange(look, len(D))
    for n, g, i in (("A", a, ia), ("B", b, ib)): x["ent" + n] = g["o"][i[j], T + 1]; x["ex" + n] = g["o"][i[j], exit_min]
    x["fwd"] = two_leg(x.entA, x.exA, x.entB, x.exB, x.beta, 1, 0, 0)[0]; x["cost"] = data.COST[A] + x.beta * data.COST[B]; return x


def grid(m):
    """Minute grid of whole days (minute 0 = 00:00). Open and close as [days, 1440], NaN where no bar, plus contract numbers."""
    b = data.bars(m); d = b.ny.dt.normalize(); D = pd.DatetimeIndex(d.unique()); i = D.get_indexer(d); q = (b.ny.dt.hour * 60 + b.ny.dt.minute).to_numpy(); o = np.full((len(D), 1440), np.nan); c = o.copy(); k = np.full((len(D), 1440), -1); v = np.zeros_like(o)
    o[i, q], c[i, q], v[i, q] = b.open, b.close, b.volume
    if "contract" in b: k[i, q] = pd.factorize(b.contract)[0]
    return D, o, c, v, k


def scheduled(D):
    """True at [day, minute] if a scheduled number falls in the 10 minutes before or the 30 after: the red calendar (before 2020) and the usual clock times."""
    e = pd.read_csv(os.path.join(ROOT, "knowledge/data/econ_events_red.csv"), usecols=["release_ts_utc"]); s = pd.to_datetime(e.release_ts_utc, errors="coerce").dropna(); s = s[(s >= data.FIRST) & (s < data.LAST)]; ny = s.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    M = np.zeros((len(D), 1440), bool)
    for x in ny:
        i = D.get_indexer([x.normalize()])[0]; q = x.hour * 60 + x.minute
        if i >= 0: M[i, max(q - 30, 0):q + 11] = True
    for q in (510, 600, 630, 840): M[:, q:q + 11] = True           # 08:30, 10:00, 10:30, 14:00: event ends inside the ten minutes after
    return M


SESS = {"day": [(570 + 5, 900)], "thin": [(0, 175), (300, 480), (18 * 60 + 5, 1430)]}   # 03:00-05:00 is left to the London job


def fast(m, sess, k, look=20, hs=(5, 15, 30, 60), cool=30):
    """5-minute moves above k x the median 5-minute move of the same half hour over the 20 days before. Forward return AGAINST the move from the open one full minute later."""
    D, o, c, v, con = grid(m); mv = np.full_like(c, np.nan); mv[:, 5:] = c[:, 5:] / c[:, :-5] - 1; mv[:, 5:][con[:, 5:] != con[:, :-5]] = np.nan; news = scheduled(D); hb = np.arange(1440) // 30; med = np.full((len(D), 48), np.nan)
    for h in range(48):
        w = np.abs(mv[:, hb == h])
        for i in range(look, len(D)):
            z = w[i - look:i]; z = z[np.isfinite(z)]
            if len(z) > 200: med[i, h] = np.median(z)
    rows = []; tick = data.TICK[m]
    for i in range(look, len(D)):
        for lo, hi in SESS[sess]:
            last = -99
            for q in range(lo, hi):
                if q - last < cool or not np.isfinite(mv[i, q]) or news[i, q]: continue
                nm = max(med[i, hb[q]], 2 * tick / c[i, q]) if np.isfinite(med[i, hb[q]]) else np.nan
                if abs(mv[i, q]) < k * nm or np.isnan(nm): continue
                e = q + 2; last = q                                    # bar q ends at q+1 (signal); entry one full minute later = open of q+2
                if e + max(hs) >= 1440 or not np.isfinite(o[i, e]): continue
                f = []
                for u in hs:
                    r = np.nan
                    for y in range(e + u, min(e + u + 5, 1440)):
                        if np.isfinite(o[i, y]) and con[i, y] == con[i, e]: r = -np.sign(mv[i, q]) * (o[i, y] / o[i, e] - 1) * 1e4; break
                    f.append(r)
                rows.append((D[i], q, np.sign(mv[i, q]), abs(mv[i, q]) * 1e4, abs(mv[i, q]) / nm, *f))
    return pd.DataFrame(rows, columns=["date", "q", "dir", "move_bp", "k"] + [f"f{u}" for u in hs])


def asia(m, look=40, start=18 * 60, sig=120, exit_q=630):
    """Move 18:00 (evening before) to 02:00, in units of its own size over the 40 nights before; forward = open 02:01 to open 10:30. Mondays have no evening data and roll nights are dropped."""
    D, o, c, v, con = grid(m); F = lambda a: pd.DataFrame(a).ffill(axis=1).to_numpy(); C = F(c); O = pd.DataFrame(o).bfill(axis=1, limit=5).to_numpy(); rows = []
    for i in range(1, len(D)):
        if (D[i] - D[i - 1]).days != 1: continue
        x = D[i]
        if m in ("RTY", "ES", "YM") and x.month % 3 == 0 and 6 <= x.day <= 15: continue
        if m == "ZN" and x.month % 3 in (2, 0) and (x.day >= 24 or x.day <= 3): continue
        p = pd.Series(o[i - 1, start:start + 30]).dropna()
        if not len(p) or np.isnan(C[i, sig - 1]) or np.isnan(O[i, sig + 1]) or np.isnan(O[i, exit_q]): continue
        if con[i - 1].max() != con[i].max() or con[i, 600] != con[i - 1, start:start + 30].max(): continue
        rows.append((x, C[i, sig - 1] / p.iloc[0] - 1, (O[i, exit_q] / O[i, sig + 1] - 1) * 1e4))
    x = pd.DataFrame(rows, columns=["date", "mv", "fwd"]); x["size_bp"] = x.mv.rolling(look).std().shift(1) * 1e4; x["z"] = x.mv * 1e4 / x.size_bp; return x.dropna().reset_index(drop=True)
