"""Data checks and what the test can see. No signal is compared with a later return here."""
from feats import *
d = dates(); print("days", len(d), pd.Series(d.year).value_counts().to_dict())
# clock alignment: 5-minute changes against NQ, shifted by whole 5-minute bars
def five(m):
    b = bars(m); b = b[(b.ny.dt.hour * 60 + b.ny.dt.minute).between(570, 959)]; s = b.set_index("ny")
    if m == "TICK5": return s.high.clip(-1500, 1500).add(s.low.clip(-1500, 1500)) / 2
    c = s.close if m.endswith("5") else s.close.resample("5min").last().dropna(); r = np.log(c).diff(); r[c.index.to_series().diff() != pd.Timedelta(minutes=5)] = np.nan; return r
n = five("NQ")
for m in ("ES", "YM", "RTY", "ZN", "GC", "VX5", "TICK5"):
    x = five(m); print(m, "corr with NQ, shift -1/0/+1 bar:", [round(n.corr(x.shift(k)), 3) for k in (-1, 0, 1)])
b = bars("VX5"); s = b[b.ny.dt.dayofweek < 5]; v = s.groupby(s.ny.dt.strftime("%H:%M")).volume.mean(); print("VX volume", v[["09:20", "09:25", "09:30", "09:35", "15:55", "16:10"]].round(0).to_dict())
for a, z1 in (("09:30", "10:30"), ("09:30", "12:00")): print("VX change missing", a, z1, np.isnan(chg("VX5", at(d, a), at(d, z1))).mean().round(3), "TICK", np.isnan(tick(at(d, a), at(d, z1))).mean().round(3))
p = pd.DatetimeIndex(np.r_[[pd.NaT], d[:-1]]); print("VX overnight missing", np.isnan(chg("VX5", at(p, "16:00"), at(d, "09:30"))).mean().round(3))
# spread of the later return -> smallest visible effect (80% power, 5% two-sided)
for m in ("NQ", "RTY"):
    for t in ("09:35", "10:30", "12:00", "13:30"):
        f = fwd(m, at(d, t), at(d, "15:59")); f = f[np.isfinite(f)]; print(m, t, "-> 15:59 n", len(f), "sd bp", f.std().round(1), "| mean visible", (2.8 * f.std() / np.sqrt(len(f))).round(1), "| half against half", (5.6 * f.std() / np.sqrt(len(f))).round(1))
# minute-exact: change of NQ over [stamp+k, stamp+k+5) against the 5-minute bar; the best k must be 0 if stamps are bar starts
q = bars("NQ").set_index("ny").close; q = np.log(q[~q.index.duplicated()])
for m in ("VX5", "TICK5"):
    x = five(m); out = {}
    for k in range(-5, 6):
        t = x.index + pd.Timedelta(minutes=k - 1); r = q.reindex(t + pd.Timedelta(minutes=5)).to_numpy() - q.reindex(t).to_numpy(); out[k] = round(float(pd.Series(r).corr(pd.Series(x.to_numpy()))), 3)
    print(m, "corr by minute offset of NQ window", out)
b = bars("TICK5"); print(b.groupby(b.ny.dt.strftime("%H:%M")).agg(o=("open", "median"), rng=("high", "median"), lo=("low", "median")).iloc[[0, 1, 2, 40, -3, -2, -1]])
