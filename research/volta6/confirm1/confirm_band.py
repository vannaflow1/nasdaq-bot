"""Confirmation 1 of 10: published noise band, UNCHANGED, on ES and YM, 2019-2021. Frozen 30 Dec 2026 before any price of these years was opened.
python confirm_band.py ES_1min.csv YM_1min.csv    |    python confirm_band.py selftest"""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6 import data
COST = {"ES": 1.0, "YM": 1.0}; A, B = pd.Timestamp("2018-12-01"), pd.Timestamp("2022-01-01")
def load(path):                                                  # raw stamps: Chicago, END of the minute. Cut to the permitted years while reading
    out = []
    for ch in pd.read_csv(path, chunksize=400_000):
        ch.columns = [c.lower() for c in ch.columns]; y = ch["date"].astype(str).str[:10]; k = (y >= "2018-11-30") & (y < "2022-01-01")
        if k.any(): out.append(ch[k])
        if y.iloc[0] >= "2022-01-01": break
    d = pd.concat(out); d["ny"] = pd.to_datetime(d.date.astype(str).str[:10] + " " + d.time.astype(str)) + pd.Timedelta(minutes=59)
    d = d[(d.ny >= A) & (d.ny < B) & (d.ny.dt.dayofweek < 5)]; return d[["ny", "open", "high", "low", "close", "volume"]].drop_duplicates("ny").sort_values("ny").reset_index(drop=True)
def band(g, look=14, delay=1):                                   # copied from research/volta6/round2/run.py
    O, H_, L, C, V, pc = (g[k] for k in ("o", "h", "l", "c", "v", "prev_close")); tp = (H_ + L + C) / 3; vw = np.cumsum(tp * V, 1) / np.maximum(np.cumsum(V, 1), 1); mv = np.abs(C / O[:, :1] - 1); out = []
    for i in range(look, len(O)):
        if not np.isfinite(pc[i]): continue
        s = mv[i - look:i].mean(0); hi, lo = max(O[i, 0], pc[i]), min(O[i, 0], pc[i]); pos = 0; ep = 0
        for m in list(range(30, 390, 30)) + [389 - delay]:
            c = C[i, m - 1]; ub, lb, v = hi * (1 + s[m - 1]), lo * (1 - s[m - 1]), vw[i, m - 1]; last = m == 389 - delay; f = O[i, m + delay]
            if pos and (last or (pos > 0 and c < max(ub, v)) or (pos < 0 and c > min(lb, v))): out.append((g["dates"][i], pos, pos * (f / ep - 1) * 1e4)); pos = 0
            if not pos and not last:
                pos = 1 if c > max(ub, v) else -1 if c < min(lb, v) else 0
                if pos: ep = f
    return pd.DataFrame(out, columns=["day", "side", "bp"])
t = lambda s: float(s.mean() / s.std(ddof=1) * len(s) ** .5)
def show(n, x, cost, dates):
    net = x.bp - cost; N = net.groupby(x.day).sum().reindex(dates).fillna(0); yr = net.groupby(pd.DatetimeIndex(x.day).year).mean().round(2).to_dict()
    print(f"{n}: trades {len(x)}, gross {x.bp.mean():+.2f} bp, net {net.mean():+.2f}, double cost {(x.bp - 2 * cost).mean():+.2f}, t of days {t(N):.2f}, long {net[x.side > 0].mean():+.2f}, short {net[x.side < 0].mean():+.2f}, years {yr}"); return N, yr
if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        g = data.days("NQ"); x = band(g); show("NQ 2017-2019 (known)", x, .71, pd.DatetimeIndex(g["dates"][14:])); sys.exit()
    D = {}; Y = {}
    for m, p in zip(("ES", "YM"), sys.argv[1:3]):
        b = load(p); g = data.days(m, b=b); x = band(g); x = x[x.day >= "2019-01-01"]; d = pd.DatetimeIndex(g["dates"]); D[m], Y[m] = show(m, x, COST[m], d[d >= "2019-01-01"]); print("   sessions", len(D[m]))
    q = pd.concat(D, axis=1).dropna().mean(1); q2 = q.groupby(q.index.year).mean(); print(f"MEAN OF BOTH: {q.mean():+.2f} bp a day, t {t(q):.2f}, years {q2.round(2).to_dict()}")
    ok = {"mean net above 0 with t >= 1.5": q.mean() > 0 and t(q) >= 1.5, "both markets net above 0": all(v.mean() > 0 for v in D.values()), "at least 2 of 3 years above 0": (q2 > 0).sum() >= 2}
    print(ok, "CONFIRMED (payout gate next)" if all(ok.values()) else "DROPPED")
