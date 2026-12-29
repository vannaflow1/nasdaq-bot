"""a6_literature: shared helpers. Prices only through volta6.data."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6 import data, registry as G, harness as H
ME = "a6_literature"


def at(d, h, m): return d + pd.Timedelta(hours=h, minutes=m)


def px(b, times, col="open", tol=5):
    """Price of the first bar at or after each time, NaN if none within tol minutes."""
    t = b.ny.to_numpy("datetime64[ns]"); w = pd.DatetimeIndex(times).to_numpy("datetime64[ns]"); i = np.searchsorted(t, w); j = np.minimum(i, len(t) - 1)
    return np.where((i < len(t)) & ((t[j] - w) <= np.timedelta64(tol, "m")), b[col].to_numpy(float)[j], np.nan)


def ols(x, y):
    """Slope with heteroskedasticity-robust (HC1) t, plus R2."""
    k = np.isfinite(x) & np.isfinite(y); x, y = np.asarray(x)[k], np.asarray(y)[k]; X = np.c_[np.ones(len(x)), x]; inv = np.linalg.inv(X.T @ X); b = inv @ X.T @ y; e = y - X @ b
    V = inv @ (X.T * e ** 2) @ X @ inv * len(x) / (len(x) - 2); return {"n": len(x), "slope": float(b[1]), "t": float(b[1] / np.sqrt(V[1, 1])), "r2": float(1 - e.var() / y.var()), "bp_per_sd": float(b[1] * x.std() * 1e4)}


def mean(bp, days=None):
    """Mean in bp with a t clustered by day (one number per day when several events fall on one)."""
    s = pd.Series(np.asarray(bp, float)); k = s.notna(); s = s[k]
    if days is None: return {"n": len(s), "bp": float(s.mean()), "t": float(s.mean() / s.std() * np.sqrt(len(s)))}
    e = s - s.mean(); u = e.groupby(np.asarray(days)[k.to_numpy()]).sum(); se = np.sqrt((u ** 2).sum()) / len(s); return {"n": len(s), "bp": float(s.mean()), "t": float(s.mean() / se)}


def book(h, v, r): r = {k: (round(x, 4) if isinstance(x, float) else x) for k, x in r.items()}; G.result(ME, h, v, r); print(h, v, r, flush=True); return r


def strat(h, v, m, b, T): r = H.run(ME, h, v, m, b, T); print(h, v, H.show(r), "| gross bp", r.get("gross_bp"), "80% power R", r.get("smallest_edge_seen_80pct"), "\n    gate", H.gate(r, G.tried(ME)) if "net_R" in r else "-", flush=True); return r
