import sys, pathlib; ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT), str(ROOT / "research/volta6/viewer_trend")]
import numpy as np, pandas as pd
import engine as E                      # frozen, imported unchanged
from volta6 import data
COST = 0.71
b, f = E.features("NQ")
S = data.days("NQ", need=385 / 390, b=b); SES = pd.DatetimeIndex(S["dates"]); MONTHS = pd.period_range("2017-01", "2019-12", freq="M")
_mv = pd.Series(np.abs(S["c"][:, -1] / S["o"][:, 0] - 1), index=SES).rolling(14).mean().shift(); VOL = pd.qcut(_mv, 3, labels=["calm", "middle", "wild"])
_c = pd.Series(S["c"][:, -1], index=SES); TREND = pd.Series(np.where(_c.shift(1) > _c.shift(21), "up", "down"), index=SES).where(_c.shift(21).notna())

def trades(sig=None, F=None, delay=1):
    F = f if F is None else F; x = E.run("NQ", b, F, E.signals(F) if sig is None else sig, trail=0, delay=delay); x["cost"] = COST / x.stop_bp; x["net"] = x.R - x.cost; x["w"] = 1.0; return x

def daily(x, col="net", mult=1):
    v = x[col] * x.w
    if mult != 1: v = x.w * (x.R - mult * x.cost)
    return v.groupby(x.day).sum().reindex(SES, fill_value=0.0)

def dd(v): e = np.cumsum(np.asarray(v, float)); return float((np.maximum(np.maximum.accumulate(e), 0) - e).max())

def metrics(x, sims=4000):
    v = (x.w * x.net).to_numpy(); d = daily(x); lose = pd.Series(v <= 0).astype(int); run = int(lose.groupby((lose == 0).cumsum()).sum().max())
    m = d.groupby(d.index.to_period("M")).sum().reindex(MONTHS, fill_value=0.0); cnt = x.groupby(x.day.dt.to_period("M")).size().reindex(MONTHS, fill_value=0)
    g = np.random.default_rng(1); n = len(d); a = d.to_numpy(); mc = [dd(a[((g.integers(0, n, n // 20 + 1)[:, None] + np.arange(20)).ravel()[:n]) % n]) for _ in range(sims)]
    top = d.sort_values(ascending=False)
    return dict(n=len(x), per_month=len(x) / 36, exp=float(v.sum() / x.w.sum()), total=float(v.sum()), win=float((v > 0).mean()), avg_win=float(v[v > 0].mean()), avg_loss=float(v[v <= 0].mean()),
        pf=float(v[v > 0].sum() / -v[v <= 0].sum()), dd_trades=dd(v), dd_days=dd(d), dd_mc95=float(np.quantile(mc, .95)), losing_run=run, worst_day=float(d.min()), t_day=float(d[d != 0].mean() / d[d != 0].std() * np.sqrt((d != 0).sum())),
        total_per_dd=float(v.sum() / dd(d)), m_mean=float(m.mean()), m_median=float(m.median()), m_worst=float(m.min()), m_best=float(m.max()), m_pos=float((m > 0).mean()), trades_month_min=int(cnt.min()), trades_month_max=int(cnt.max()),
        years={int(y): round(float(s), 1) for y, s in d.groupby(d.index.year).sum().items()}, vol={k: round(float(s), 1) for k, s in d.groupby(VOL, observed=True).sum().items()}, trend={k: round(float(s), 1) for k, s in d.groupby(TREND).sum().items()},
        total_without_best10days=float(d.sum() - top.head(10).sum()), months=[round(float(z), 2) for z in m])

def paired(x, base, sims=10000):
    a = (daily(x) - daily(base)).to_numpy(); g = np.random.default_rng(3); n = len(a)
    s = np.array([a[((g.integers(0, n, n // 20 + 1)[:, None] + np.arange(20)).ravel()[:n]) % n].sum() for _ in range(sims)])
    return dict(diff=float(a.sum()), lo=float(np.quantile(s, .025)), hi=float(np.quantile(s, .975)), share_above0=float((s > 0).mean()))
