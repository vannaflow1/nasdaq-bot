"""Shared for lines 2 and 3. Prices only from the cut files (open years)."""
import sys, pathlib, os; ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT), str(ROOT / "research/volta6/round2"), str(ROOT / "research/volta6/a4_volatility")]
import numpy as np, pandas as pd
from volta6 import data, harness as H, registry as G
IDX = {"ES": (1.2, .25), "YM": (1.2, 1.0), "RTY": (2.2, .10)}                     # cost in bp at the dearer firm, tick
FX = {"6E": (1.5, .00005), "6B": (1.5, .0001), "6J": (1.5, .0000005), "6A": (1.7, .00005)}
def bars(m):
    if m in data.SPAN: return data.bars(m)
    d = pd.read_parquet(f"/home/claude/private/{m}.parquet"); assert d.ny.min() >= pd.Timestamp("2017-01-01") and d.ny.max() < pd.Timestamp("2019-01-01"); return d[d.ny.dt.dayofweek < 5].reset_index(drop=True)
def t(s): s = pd.Series(s); return float(s.mean() / s.std(ddof=1) * len(s) ** .5)
def candle(m, b=None, g=None, tgt=10.0, skip=False, delay=1, minutes=5):
    """First 5-minute candle 09:30-09:34: its direction, stop at its far end, target 10R, out 15:55. Entry at the open `delay` minutes after 09:35."""
    b = bars(m) if b is None else b; g = data.days(m, need=.9, b=b) if g is None else g; d = pd.DatetimeIndex(g["dates"]); c, o, h, l = (g[k] for k in "cohl"); k = minutes
    s = np.sign(c[:, k - 1] - o[:, 0]); p = o[:, k + delay]; far = np.where(s > 0, p - l[:, :k].min(1), h[:, :k].max(1) - p); ok = (s != 0) & (far > 0)
    if skip:
        r = pd.Series(h.max(1) - l.min(1)).rolling(14).mean().shift(1).to_numpy(); gap = np.abs(o[:, 0] - g["prev_close"]) / r; rk = pd.Series(gap).rolling(252, min_periods=60).rank(pct=True).to_numpy(); ok &= rk > 1 / 3
    T = pd.DataFrame({"signal": d + pd.Timedelta(minutes=570 + k), "side": s, "stop": far, "target": tgt * far, "exit": d + pd.Timedelta(minutes=955)})[ok]; return b, d, T
