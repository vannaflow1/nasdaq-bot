"""Shared pieces of a4_volatility: walk-forward volatility forecast, day-clustered regression. Everything on day i uses days < i, plus bars up to the decision time."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6 import data, registry as G, harness as H
ME = "a4_volatility"; WARM = 60
_vix = pd.read_csv("/home/claude/nasdaq-bot/knowledge/macro_daily.csv", usecols=["date", "vix"], parse_dates=["date"]).query("date < '2020-01-01'").dropna()

def vix_before(dates):
    """VIX close of the last day strictly before each date."""
    i = np.searchsorted(_vix.date.to_numpy("datetime64[ns]"), pd.DatetimeIndex(dates).to_numpy("datetime64[ns]"), side="left") - 1
    return _vix.vix.to_numpy()[i]

def rv(g, a, b):
    """Realised volatility in bp from 1-minute closes, bars a..b-1 (first return from the open of bar a)."""
    p = np.column_stack([g["o"][:, a], g["c"][:, a:b]]); return np.sqrt((np.diff(np.log(p), axis=1) ** 2).sum(1)) * 1e4

def forecast(y, full, ret, dates, extra=None):
    """Expanding least squares for log(y) on log past day volatility (1, 5, 22 days), yesterday's fall in units of its volatility, log VIX of the evening before.
    Returns forecast (same unit as y) and z = surprise / spread of PAST surprises."""
    L = pd.Series(np.log(full)); X = pd.DataFrame({"c": 1.0, "d1": L.shift(1), "d5": L.rolling(5).mean().shift(1), "d22": L.rolling(22).mean().shift(1),
        "fall": pd.Series(np.clip(-ret / full, 0, None)).fillna(0).shift(1), "vix": np.log(vix_before(dates))})
    if extra is not None: X["extra"] = extra
    X = X.to_numpy(); ly = np.log(y); ok = np.isfinite(X).all(1) & np.isfinite(ly); f = np.full(len(y), np.nan); z = f.copy(); res = []
    for i in range(len(y)):
        if not np.isfinite(X[i]).all(): continue
        k = np.flatnonzero(ok[:i])
        if len(k) < WARM: continue
        w = np.linalg.lstsq(X[k], ly[k], rcond=None)[0]; f[i] = X[i] @ w; e = ly[i] - f[i]
        if len(res) >= 20: z[i] = e / np.std(res)
        if np.isfinite(e): res.append(e)
    return np.exp(f), z

def load(m, start="09:30", end="16:00"):
    b = data.bars(m); g = data.days(m, start, end, b=b); n = g["c"].shape[1]; g["full"] = rv(g, 0, n); g["ret"] = np.log(g["c"][:, -1] / g["prev_close"]) * 1e4
    g["sig"], _ = forecast(g["full"], g["full"], g["ret"], g["dates"]); g["b"] = b; return g

def cols(y, X, day):
    """OLS with standard errors clustered by day: coefficients, t."""
    XtX = np.linalg.pinv(X.T @ X); w = XtX @ X.T @ y; e = y - X @ w; c = pd.factorize(day)[0]; S = np.zeros((c.max() + 1, X.shape[1])); np.add.at(S, c, X * e[:, None]); V = XtX @ (S.T @ S) @ XtX * len(S) / (len(S) - 1)
    return w, w / np.sqrt(np.diag(V))

def tday(x, day): x = np.asarray(x, float); return cols(x, np.ones((len(x), 1)), np.asarray(day))[1][0]      # t of the mean per trade, clustered by day
