"""Shared price access and past-only feature building for agent a5_crossmarket.
px(m, T) = last price known at clock time T; for 5-minute markets only bars whose END (stamp + 5 min) is <= T count."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6 import data

ME = "a5_crossmarket"
_B = {}


def bars(m):
    if m not in _B: _B[m] = data.bars(m)
    return _B[m]


def at(dates, hm): return dates + pd.Timedelta(hours=int(hm[:2]), minutes=int(hm[3:]))


def px(m, when, stale=30):
    """Last close known at each time, plus its contract. NaN if the last bar ended more than `stale` minutes before, or `when` is missing."""
    b = bars(m); L = np.timedelta64(5 if m.endswith("5") else 1, "m"); end = b.ny.to_numpy("datetime64[ns]") + L; w = pd.DatetimeIndex(when).to_numpy("datetime64[ns]")
    i = np.searchsorted(end, w, side="right") - 1; ok = i >= 0; i = np.maximum(i, 0); ok &= (w - end[i]) <= np.timedelta64(stale, "m")
    p = np.where(ok, b.close.to_numpy(float)[i], np.nan); return p, (b.contract.to_numpy(str)[i] if "contract" in b else None)


def chg(m, t0, t1):
    """Log change t0 -> t1 in bp; NaN over a contract change."""
    a, ca = px(m, t0); z, cz = px(m, t1); r = np.log(z / a) * 1e4
    return np.where(ca == cz, r, np.nan) if ca is not None else r


def tick(t0, t1):
    """Mean of (high+low+close)/3 of the TICK5 bars that start at or after t0 and end at or before t1. Bad prints clipped at +-1500."""
    b = bars("TICK5"); v = b[["high", "low", "close"]].clip(-1500, 1500).mean(axis=1).to_numpy(); s = b.ny.to_numpy("datetime64[ns]"); cs = np.r_[0, np.cumsum(v)]
    i = np.searchsorted(s, pd.DatetimeIndex(t0).to_numpy("datetime64[ns]")); j = np.searchsorted(s + np.timedelta64(5, "m"), pd.DatetimeIndex(t1).to_numpy("datetime64[ns]"), side="right")
    n = j - i; need = (pd.DatetimeIndex(t1) - pd.DatetimeIndex(t0)).total_seconds().to_numpy() / 300 * 0.8; return np.where(n >= need, (cs[j] - cs[i]) / np.maximum(n, 1), np.nan)


def opn(m, when):
    """Open of the first bar at or after `when` (at most 5 minutes late), with contract: what the harness fills at."""
    b = bars(m); s = b.ny.to_numpy("datetime64[ns]"); w = pd.DatetimeIndex(when).to_numpy("datetime64[ns]"); i = np.searchsorted(s, w); ok = i < len(s); i = np.minimum(i, len(s) - 1); ok &= (s[i] - w) <= np.timedelta64(5, "m")
    return np.where(ok, b.open.to_numpy(float)[i], np.nan)


def fwd(m, t, texit): return np.log(opn(m, texit) / opn(m, t + pd.Timedelta(minutes=1))) * 1e4


def z(x, w=60, need=30):
    """Value over the spread (root mean square) of the PRIOR w days."""
    s = pd.Series(x); return (s / np.sqrt((s ** 2).rolling(w, min_periods=need).mean().shift(1))).to_numpy()


def resid(y, x, w=60, need=30):
    """y minus past-only beta (no intercept) times x, over the root mean square of the prior residuals."""
    y, x = pd.Series(y), pd.Series(x); ok = y.notna() & x.notna(); y, x = y.where(ok), x.where(ok)
    b = ((x * y).rolling(w, min_periods=need).sum() / (x * x).rolling(w, min_periods=need).sum()).shift(1); return z((y - b * x).to_numpy(), w, need), b.to_numpy()


def ols(y, X, day):
    """OLS with intercept, errors clustered by day. Returns coefficients, t, n."""
    X = np.column_stack([np.ones(len(y))] + list(X)); ok = np.isfinite(y) & np.isfinite(X).all(1); y, X, day = y[ok], X[ok], np.asarray(day)[ok]
    I = np.linalg.inv(X.T @ X); b = I @ X.T @ y; e = (y - X @ b)[:, None] * X; S = pd.DataFrame(e).groupby(pd.factorize(day)[0]).sum().to_numpy(); G = len(S)
    V = I @ (S.T @ S) @ I * G / (G - 1); return b, b / np.sqrt(np.diag(V)), len(y)


def dates():
    """Full NQ cash days, known half days out."""
    return data.days("NQ", b=bars("NQ"))["dates"]
