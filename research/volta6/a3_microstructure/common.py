"""Shared pieces for a3_microstructure. Everything normalised only by the PAST of the same clock slot."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6 import data, registry as G, harness as H
ME = "a3_microstructure"
SRC = {"NQ": "NQ_flow", "GC": "GC", "CL": "CL"}
BLOCKS = {"NQ": [570, 630, 690, 750], "GC": [480, 540, 600, 660, 720], "CL": [540, 600, 660, 720]}   # start minute, 60 long
N = 1440

def matrices(m, cols=("open", "high", "low", "close", "buy", "sell", "volume"), src=None, grid=False):
    """Day x minute matrices of the whole calendar day; prices ffilled inside the day, flow 0 where no bar."""
    b = data.bars(src or SRC.get(m, m)); d = b.ny.dt.normalize(); mod = (b.ny.dt.hour * 60 + b.ny.dt.minute).to_numpy()
    days = np.sort(d.unique()); i = np.searchsorted(days, d.to_numpy()); g = {"dates": pd.DatetimeIndex(days)}
    for c in cols:
        if grid and c in ("open", "high", "low", "close"): b[c] = np.round(b[c].to_numpy(float) / data.TICK[m]) * data.TICK[m]      # float32 prices back on the tick grid
        a = np.full((len(days), N), np.nan); a[i, mod] = b[c].to_numpy(float); g[c] = a
    g["has"] = ~np.isnan(g["close"])
    cc = pd.DataFrame(g["close"]).ffill(axis=1).to_numpy(); g["close"] = cc
    for c in ("open", "high", "low"): g[c] = np.where(g["has"], g[c], cc)
    for c in cols:
        if c not in ("open", "high", "low", "close"): g[c] = np.nan_to_num(g[c])
    k = pd.Series(b.contract.to_numpy()).groupby(i); g["one_contract"] = (k.nunique() == 1).to_numpy()
    g["full"] = g["has"][:, 570:959].mean(1) >= .9                       # drops holidays and half days
    return g

def past_z(x, win=60, need=40):
    """(x - past mean)/past sd, past = the `win` days before."""
    s = pd.Series(x); r = s.shift(1).rolling(win, min_periods=need); return ((s - r.mean()) / r.std()).to_numpy()

def past_scale(x, win=60, need=40):
    s = pd.Series(x); return (s / s.shift(1).rolling(win, min_periods=need).std()).to_numpy()

def clus(v, day):
    """mean and t with days as the unit (cluster-robust)."""
    v = np.asarray(v, float); ok = ~np.isnan(v); v = v[ok]; day = np.asarray(day)[ok]; n = len(v)
    if n < 10: return dict(n=n, days=len(set(day)), mean=np.nan, se=np.nan, t=np.nan)
    m = v.mean(); e = pd.Series(v - m).groupby(day).sum().to_numpy(); k = len(e); se = np.sqrt((e ** 2).sum() * k / (k - 1)) / n
    return dict(n=n, days=k, mean=m, se=se, t=m / se)

def blocks(m):
    """One row per day and 60-minute block: flow share z, price move in own past sd, zone, later path index."""
    g = matrices(m); ok = g["full"] & g["one_contract"]; out = []
    for k, a in enumerate(BLOCKS[m]):
        z = a + 60; net = (g["buy"] - g["sell"])[:, a:z].sum(1); vol = g["volume"][:, a:z].sum(1); F = net / np.maximum(vol, 1); F[~ok] = np.nan
        r = (g["close"][:, z - 1] / g["open"][:, a] - 1) * 1e4; r[~ok] = np.nan
        out.append(pd.DataFrame(dict(i=np.arange(len(F)), day=g["dates"], block=k, end=z, F=F, Fz=past_z(F), r=r, rz=past_scale(r),
            hi=g["high"][:, a:z].max(1), lo=g["low"][:, a:z].min(1), rest=(g["open"][:, 959] / g["open"][:, z + 1] - 1) * 1e4)))
    return g, pd.concat(out).dropna().sort_values(["i", "block"]).reset_index(drop=True)
