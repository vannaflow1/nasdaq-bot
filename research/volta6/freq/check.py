"""Second version, written as a plain loop with its own bars, band, signals, exits. Compares net R per variant with out_*.json."""
import json, pathlib, numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[3]
d = pd.concat([pd.read_parquet(ROOT / f"knowledge/data/nq_full/NQ_1m_{y}.parquet") for y in (2017, 2018, 2019)])
d["ny"] = pd.to_datetime(d.ts) + pd.Timedelta(hours=1); d = d[(d.ny.dt.year.isin([2017, 2018, 2019])) & (d.ny.dt.dayofweek < 5)].drop_duplicates("ny").sort_values("ny").set_index("ny")
five = d.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); five.index += pd.Timedelta(minutes=5)
c = five.close; prev = c.shift()
ema = c.ewm(span=16, adjust=False).mean(); tr = pd.concat([five.high - five.low, (five.high - prev).abs(), (five.low - prev).abs()], axis=1).max(axis=1); atr = tr.rolling(14).mean()
er = (c - c.shift(20)).abs() / c.diff().abs().rolling(20).sum(); hh = five.high.shift().rolling(8).max(); ll = five.low.shift().rolling(8).min()
band = {}; moves = []; last = None; bars_of = {}
for day, g in d.groupby(d.index.normalize()):
    bars_of[day] = g
    w = g.between_time("09:30", "15:59")
    if not len(w): continue
    contract = w.sym.iloc[-1]
    if len(w) >= 385:                                   # same full-session limit as data.days
        full = w.close.reindex(pd.date_range(day + pd.Timedelta("09:30:00"), periods=390, freq="min")).ffill().bfill()
        O = w.open.reindex(full.index).iloc[0]; O = full.iloc[0] if np.isnan(O) else O
        if len(moves) >= 14:
            P = O if last is None or last[1] != contract else last[0]; m = np.mean(moves[-14:], axis=0); band[day] = (max(O, P) * (1 + m), min(O, P) * (1 - m))
        moves.append(np.abs(full.to_numpy() / O - 1))
    last = (w.close.iloc[-1], contract)
def run(brk=True, erlim=.40, cutoff=330, delay=1, add=None):
    out = []; adds = []
    for day, (up, dn) in band.items():
        g = bars_of[day]; T = g.index; O, H, L = g.open.to_numpy(), g.high.to_numpy(), g.low.to_numpy()
        def minute(ts, tol):
            i = T.searchsorted(ts); return i if i < len(T) and T[i] - ts <= pd.Timedelta(minutes=tol) else None
        z = minute(day + pd.Timedelta("15:55:00"), 5)
        def trade(i, s, dist):
            p = O[i]; stop = p - s * dist
            for j in range(i, z):
                if j > i and s * (O[j] - stop) <= 0: return s * (O[j] - p), j
                if s * ((L[j] if s > 0 else H[j]) - stop) <= 0: return -dist, j
            return s * (O[z] - p), z
        first = None; busy = -1; armed = True; re = False; added = False
        for ts, row in five.loc[day + pd.Timedelta("09:35:00"): day + pd.Timedelta("16:00:00")].iterrows():
            k = int((ts - day).total_seconds() // 60) - 570; a = minute(ts + pd.Timedelta(minutes=delay), 1)
            if a is None: continue
            u, v = up[k - 1], dn[k - 1]; inside = v <= row.close <= u; s = 0
            if 10 <= k < cutoff and er[ts] > erlim and atr[ts] > 0:
                L_ = row.close > ema[ts] > ema.shift(3)[ts] if False else (row.close > ema[ts] and ema[ts] > E3[ts] and (not brk or row.close > hh[ts]) and row.close > u)
                S_ = row.close < ema[ts] and ema[ts] < E3[ts] and (not brk or row.close < ll[ts]) and row.close < v
                s = 1 if L_ and not S_ else -1 if S_ and not L_ else 0
            if add and first and not added and a < first[2] and ts > first[0]:
                if inside: re = True
                elif s == first[1] and z is not None and z > a and (re if add == "rearm" else ts - first[0] >= pd.Timedelta(minutes=30)):
                    dist = np.ceil(2 * atr[ts] / .25 - 1e-6) * .25; pts, _ = trade(a, s, dist); adds.append(pts / dist - .71 / (dist / O[a] * 1e4)); added = True
            if a <= busy: continue
            if not armed:
                if inside: armed = True
                continue
            if s == 0 or z is None or z <= a: continue
            dist = np.ceil(2 * atr[ts] / .25 - 1e-6) * .25; pts, xb = trade(a, s, dist); out.append(pts / dist - .71 / (dist / O[a] * 1e4)); busy = xb; armed = False
            first = (ts, s, xb); re = False; added = False
    return out, adds
E3 = ema.shift(3)
J = {}
for n in ("F-E1", "F-E2", "F-E3", "F-E4"): J.update(json.load(open(pathlib.Path(__file__).parent / f"out_{n}.json")))
for name, kw in {"base": {}, "no_break": dict(brk=False), "er30": dict(erlim=.3), "cut1530": dict(cutoff=360)}.items():
    r, _ = run(**kw); print(f"{name:12s} second version {len(r)} trades {sum(r):+.1f}R | first {J[name]['n']} {J[name]['total']:+.1f}R")
for name, rule in (("add_rearm", "rearm"), ("add_later30", "later30")):
    _, a = run(add=rule); print(f"{name:12s} second version {len(a)} add-ons {sum(a):+.1f}R | first {J[name]['addons']} {J[name]['addon_alone']['total']:+.1f}R")
