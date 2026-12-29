"""Shared pieces of a1_momentum: session matrices, relative volume, day-clustered statistics."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6 import data, registry as G, harness as H
ME = "a1_momentum"
SESS = {"ES": ("09:30", "16:00"), "YM": ("09:30", "16:00"), "RTY": ("09:30", "16:00"), "NQ": ("09:30", "16:00"), "GC": ("08:20", "13:30"), "CL": ("09:00", "14:30")}


def past(x, n=20):
    """Mean of the previous n rows (today excluded), column by column."""
    return pd.DataFrame(x).shift(1).rolling(n, min_periods=n).mean().to_numpy()


def clustered(x, day):
    """Mean per observation and its t with the day as cluster."""
    x = np.asarray(x, float); day = np.asarray(day); m = x.mean(); s = pd.Series(x - m).groupby(day).sum().to_numpy(); k = len(s); se = np.sqrt((s ** 2).sum() * k / (k - 1)) / len(x)
    return m, m / se, se, k


def ols(y, X, day):
    """OLS with day-clustered errors: coefficients and t."""
    XtX = np.linalg.inv(X.T @ X); b = XtX @ X.T @ y; u = y - X @ b; S = pd.DataFrame(X * u[:, None]).groupby(np.asarray(day)).sum().to_numpy(); V = XtX @ (S.T @ S) @ XtX * len(S) / (len(S) - 1)
    return b, b / np.sqrt(np.diag(V))


def panel(m, w=30, b=None):
    """One row per half-hour checkpoint: move of the last w minutes, its size z and volume rv against the same clock minutes of the past 20 days, later moves in bp."""
    g = data.days(m, *SESS[m], b=b); o, c, v = g["o"], g["c"], g["v"]; n = c.shape[1]; R = []
    for k in range(30, n - 60, 30):                                   # k = bars completed; entry = open of bar k+1
        if k < w: continue
        mv = np.log(c[:, k - 1] / o[:, k - w]) * 1e4; z = mv / past(np.abs(mv)[:, None])[:, 0]; vol = v[:, k - w:k].sum(1); rv = vol / past(vol[:, None])[:, 0]
        h = w // 2; v1, v2 = v[:, k - w:k - h].sum(1), v[:, k - h:k].sum(1); rv1, rv2 = v1 / past(v1[:, None])[:, 0], v2 / past(v2[:, None])[:, 0]; e = o[:, k + 1]
        R.append(pd.DataFrame({"day": g["dates"], "k": k, "mv": mv, "z": z, "rv": rv, "rv1": rv1, "rv2": rv2, "f60": np.log(o[:, min(k + 61, n - 1)] / e) * 1e4, "fend": np.log(o[:, n - 1] / e) * 1e4, "rem": n - 1 - k}))
    return pd.concat(R).dropna().sort_values(["day", "k"]).reset_index(drop=True)
