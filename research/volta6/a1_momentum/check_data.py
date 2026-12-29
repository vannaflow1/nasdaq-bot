"""Clock and volume sanity (no returns): share of volume at the known opening minutes, winter and summer, and effect sizes the tests can see."""
from common import *
for m in ("ES", "RTY", "YM", "GC", "CL"):
    b = data.bars(m); mod = b.ny.dt.hour * 60 + b.ny.dt.minute
    for nm, q in (("winter", b.ny.dt.month.isin([1, 2, 12])), ("summer", b.ny.dt.month.isin([6, 7, 8]))):
        s = b[q].volume.groupby(mod[q]).mean(); s = s[(s.index > 480) & (s.index < 960)]; r = s / s.shift(1); print(m, nm, "largest jumps", [f"{i//60:02d}:{i%60:02d}" for i in r.nlargest(4).index], end=" | ")
    p = panel(m, b=b); e = p[(p.z.abs() >= 1) & (p.rv >= 1.3)]; lo = p[(p.z.abs() >= 1) & (p.rv < 1)]
    # detectable size = 2.49 x standard error, from the spread only (sign of the forward move randomised)
    rng = np.random.default_rng(0); d = []
    for x in (e, lo):
        for f in ("f60", "fend"): d.append(round(2.49 * np.median([clustered(x[f] * rng.choice([-1, 1], len(x)), x.day)[2] for _ in range(50)]), 1))
    print("\n   checkpoints", len(p), "high-volume moves", len(e), "low-volume", len(lo), "days", p.day.nunique(), "corr(|z|,rv)", round(p.z.abs().corr(p.rv), 2), "| visible bp: high 60m/end, low 60m/end", d, "| rv by half year", p.groupby([p.day.dt.year, p.day.dt.month > 6]).rv.mean().round(2).tolist())
