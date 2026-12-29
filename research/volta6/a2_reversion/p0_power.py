"""Before any outcome: does the clock line up between markets, how many events, and which mean effect can be seen (2.49 sd/sqrt n)? Prints spread and counts only, no means."""
from lib import *
for m in ("NQ", "ES", "YM", "RTY", "GC", "CL"):
    b = data.bars(m); q = b.ny.dt.hour * 60 + b.ny.dt.minute; s = b[b.ny.dt.month.isin([1, 7])]; v = s.volume.groupby([s.ny.dt.month, q]).mean()
    print(m, {k: [int(v.get((k, j), 0)) for j in (568, 569, 570, 571)] for k in (1, 7)})
n, r = data.bars("ES"), data.bars("RTY"); j = n.set_index("ny").close.pct_change().rename("a").to_frame().join(r.set_index("ny").close.pct_change().rename("b")).dropna(); j = j[(j.index.hour >= 10) & (j.index.hour < 15)]
print("ES-RTY 1-min corr at lag -1,0,1", [round(j.a.corr(j.b.shift(k)), 3) for k in (-1, 0, 1)])
for A, B in (("RTY", "ES"), ("RTY", "NQ"), ("YM", "ES")):
    for T in (60, 120):
        x = pair(A, B, T); y = x[x.z.abs() >= 1]; print(A, B, T, "n", len(x), "beta", x.beta.describe()[["min", "50%", "max"]].round(2).tolist(), "sd fwd", round(x.fwd.std(), 1), "cost", round(x.cost.mean(), 2), "sees all", round(2.49 * x.fwd.std() / len(x) ** .5, 1), "| z>1 n", len(y), "sees", round(2.49 * y.fwd.std() / max(len(y), 1) ** .5, 1))
for m in ("NQ", "RTY", "GC", "CL"):
    for s in SESS:
        for k in (4, 6): x = fast(m, s, k); print(m, s, "k", k, "n", len(x), "days", x.date.nunique(), "move bp", round(x.move_bp.median(), 1), "sd f30", round(x.f30.std(), 1), "sees", round(2.49 * x.f30.std() / max(len(x), 1) ** .5, 2), "cost", data.COST[m], "missing", round(x.f30.isna().mean(), 3))
for m in ("RTY", "ES", "CL", "ZN"): x = asia(m); y = x[x.z.abs() >= 1]; print(m, "asia n", len(x), "size", round(x.size_bp.median(), 1), "sd fwd", round(x.fwd.std(), 1), "sees", round(2.49 * x.fwd.std() / len(x) ** .5, 1), "| z>1", len(y), "sees", round(2.49 * y.fwd.std() / len(y) ** .5, 1), "cost", data.COST[m])
