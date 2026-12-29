"""No new looks: already registered numbers rebuilt with the harness's own fill code (wide stop, never hit), a planted effect, and the upper bounds used in the report."""
from common import *
def via(b, m, q, f):
    t0 = pd.Timedelta(SESS[m][0] + ":00"); sig = q.day + t0 + pd.to_timedelta(q.k, unit="m"); end = q.day + pd.Timedelta(SESS[m][1] + ":00") - pd.Timedelta(minutes=1); ex = np.minimum(sig + pd.Timedelta(minutes=61), end) if f == "f60" else end
    return H.simulate(b, pd.DataFrame({"signal": sig, "side": np.sign(q.mv), "stop": 1e6, "exit": ex}))
for m in ("ES", "RTY", "GC", "CL"):
    b = data.bars(m); p = panel(m, b=b); q = p[(p.z.abs() >= 1) & (p.rv >= 1.3)]
    for f in ("f60", "fend"): x = via(b, m, q, f); a = clustered(np.sign(q.mv) * q[f], q.day); print(m, f, f"study {a[0]:+.2f} harness fills {x.bp.mean():+.2f} (dropped {x.attrs['dropped']}) | 95% upper bound {a[0]+1.645*a[2]:+.1f} bp, sd {p[f].std():.0f}")
b = data.bars("RTY"); p = panel("RTY", b=b); q = p[(p.z.abs() >= 1) & (p.rv < 1)]; x = via(b, "RTY", q, "fend"); y = np.sign(q.mv) * q.fend; print("RTY quiet end, harness", round(x.bp.mean(), 2), "study", round(y.mean(), 2), "without the 10 best days", round((y.sum() - y.groupby(q.day).sum().nlargest(10).sum()) / len(y), 2), "long", round(y[q.mv > 0].mean(), 1), "short", round(y[q.mv < 0].mean(), 1), "years", y.groupby(q.day.dt.year).mean().round(1).to_dict())
# planted: push prices 6 bp along after every high-volume move in RTY, spread over the next 60 minutes, then rerun the whole path
pp = panel("RTY", b=b); q = pp[(pp.z.abs() >= 1) & (pp.rv >= 1.3)]; q = q[~q.duplicated("day")]; t = b.ny.to_numpy("datetime64[ns]"); add = np.zeros(len(b))
for s, sg in zip((q.day + pd.Timedelta("09:30:00") + pd.to_timedelta(q.k, unit="m")).to_numpy("datetime64[ns]"), np.sign(q.mv)):
    i = np.searchsorted(t, s + np.timedelta64(1, "m")); add[i:i + 60] += sg * 6e-4 / 60
lv = np.exp(np.r_[0, np.cumsum(add)[:-1]]); B = b.copy(); B[["open", "high", "low", "close"]] = B[["open", "high", "low", "close"]].mul(lv, axis=0)
p2 = panel("RTY", b=B).merge(q[["day", "k"]]); p1 = pp.merge(q[["day", "k"]]); print("planted +6 bp, found", round((np.sign(p2.mv) * p2.f60).mean() - (np.sign(p1.mv) * p1.f60).mean(), 2))
