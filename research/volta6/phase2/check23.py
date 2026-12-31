"""Plain-loop second version from the cut files, no project code."""
import numpy as np, pandas as pd
P = "/home/claude/private/"
def days(m):
    d = pd.read_parquet(P + m + ".parquet").set_index("ny"); d = d[d.index.dayofweek < 5]
    for k, w in d.groupby(d.index.normalize()):
        w = w.between_time("09:30", "15:59")
        if len(w) >= 351: yield k, w
def hm(k, s): return k + pd.Timedelta(s + ":00")
tot = {}
for m, cost, tick in (("ES", 1.2, .25), ("YM", 1.2, 1.), ("RTY", 2.2, .1)):
    out = {}
    for k, w in days(m):
        f = w[w.index < hm(k, "09:35")]; r = w[w.index >= hm(k, "09:36")]; r = r[r.index < hm(k, "15:55")]; x = w[w.index >= hm(k, "15:55")]
        if not len(f) or not len(r) or not len(x) or f.index[0] != hm(k, "09:30"): continue
        s = np.sign(f.close.iloc[-1] - f.open.iloc[0]); p = r.open.iloc[0]; far = p - f.low.min() if s > 0 else f.high.max() - p
        if s == 0 or far <= 0: continue
        st = np.ceil(max(far, 20 * cost * 1e-4 * p) / tick - 1e-6) * tick; res = None
        for j, (o, h, l) in enumerate(zip(r.open, r.high, r.low)):
            if j and s * (o - p) <= -st: res = s * (o - p); break
            if (p - l if s > 0 else h - p) >= st: res = -st; break
            if (h - p if s > 0 else p - l) >= 10 * st + tick - 1e-9: res = 10 * st; break
        if res is None: res = s * (x.open.iloc[0] - p)
        out[k] = res / st - cost / (st / p * 1e4)
    tot[m] = pd.Series(out); print(m, len(out), round(np.mean(list(out.values())), 3))
print("pooled", round(pd.DataFrame(tot).mean(axis=1).mean(), 4))
for m, cost in (("6E", 1.5), ("6J", 1.5)):
    hist = []; last = None; n = 0; tr = []
    for k, w in days(m):
        q = w.reindex(pd.date_range(hm(k, "09:30"), periods=390, freq="min")); c = q.close.ffill().bfill(); o = q.open.fillna(c); h = q.high.fillna(c); l = q.low.fillna(c); v = q.volume.fillna(0); vw = (((h + l + c) / 3 * v).cumsum() / v.cumsum().clip(lower=1)).to_numpy(); c, o = c.to_numpy(), o.to_numpy(); O = o[0]
        roll = k.month % 3 == 0 and 6 <= k.day <= 15
        if len(hist) >= 14 and last is not None and not roll:
            mv = np.mean(hist[-14:], 0); hi, lo = max(O, last), min(O, last); pos = 0
            for i in list(range(30, 390, 30)) + [388]:
                ub, lb = hi * (1 + mv[i - 1]), lo * (1 - mv[i - 1]); fill = o[i + 1]; px = c[i - 1]
                if pos and (i == 388 or (pos > 0 and px < max(ub, vw[i - 1])) or (pos < 0 and px > min(lb, vw[i - 1]))): tr.append(pos * (fill / ep - 1) * 1e4); pos = 0
                if not pos and i != 388:
                    pos = 1 if px > max(ub, vw[i - 1]) else -1 if px < min(lb, vw[i - 1]) else 0
                    if pos: ep = fill
        hist.append(np.abs(c / O - 1)); last = w.close.iloc[-1]
    print(m, "trades", len(tr), "gross", round(np.mean(tr), 2), "net", round(np.mean(tr) - cost, 2))
