"""Second, separately written version: plain loops for S2 and S3, ranges for the good halves. Same trades, nothing new tested."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); import statistics, numpy as np, pandas as pd, run as R
F_ = R.build(); x = F_[1]; q = R.nq(); m = q.ny.dt.hour * 60 + q.ny.dt.minute; w = q[(m >= 570) & (m < 960)]; rngs = {}
for d, z in w.groupby(w.ny.dt.normalize()):
    if len(z) >= 385: rngs[d] = (z.high.max() - z.low.min()) / z.open.iloc[0] * 1e4
D = sorted(rngs)
def split(vals, net):
    g, r, hist = [], [], []
    for v, n in zip(vals, net):
        if v is None: continue
        if len(hist) >= 50: (g if v > statistics.median(hist[-250:]) else r).append(n)
        hist.append(v)
    return g, r
room = []
for t in x.itertuples(): b = [d for d in D[max(0, np.searchsorted(D, t.day) - 14):np.searchsorted(D, t.day)]]; room.append(sum(rngs[d] for d in b) / 14 / (t.stop / t.price * 1e4) if len(b) == 14 else None)
for n, v in (("S2 loop", room), ("S3 loop", list(x.S3))): g, r = split(v, x.net); print(n, "good %+.3f (%d) rest %+.3f (%d)" % (np.mean(g), len(g), np.mean(r), len(r)))
Gd = R.add(x)
for c in R.SG:
    k = Gd[c] == 1; y = x.net[k]; u = pd.factorize(x.day[k])[0]; e = np.bincount(u, y - y.mean()); se = np.sqrt((e ** 2).sum()) / len(y); print(c, "good half %+.3f, 95%% range %+.2f to %+.2f" % (y.mean(), y.mean() - 1.96 * se, y.mean() + 1.96 * se))
