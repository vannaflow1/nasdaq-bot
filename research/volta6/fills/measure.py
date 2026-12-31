"""Fills of the FROZEN baseline (viewer-notrail v1) on NQM26 ticks, 16 Mar - 12 Jun 2026. Fill prices only: no result of any trade is printed.
Fixed before the first run. Primary: market orders reach the market 0.5 s after the start of the entry minute / 15:55:00; buy at the ask, sell at the bid known then.
Stop: rests at the exchange, becomes a market order at the first trade at or through the stop; primary fill = the worse of that trade and the opposite quote 0.1 s later. Harsh: 2 s everywhere (stop 0.5 s).
Model = what the baseline assumes: minute's opening price, the stop price itself, opening price of 15:55, plus 0.71 bp. Fees: 0.5 points (about $1 per MNQ round trip)."""
import os, sys, glob, hashlib; os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/nc"); sys.dont_write_bytecode = True
ROOT = "/home/claude/nasdaq-bot"; sys.path[:0] = [ROOT, ROOT + "/research/volta6/viewer_trend"]
import numpy as np, pandas as pd
assert hashlib.sha256(open(ROOT + "/research/volta6/viewer_trend/engine.py", "rb").read()).hexdigest() == "c7f980180551361577248aa32860fb3d4f1e08c689d05a883750a2477de2228e"
from volta6 import data; import engine as V
R = np.dtype([("t", "<i8"), ("o", "<f4"), ("h", "<f4"), ("l", "<f4"), ("c", "<f4"), ("n", "<u4"), ("v", "<u4"), ("bv", "<u4"), ("av", "<u4")]); a = np.memmap("/home/claude/fills/raw/NQM26-CME.scid", R, "r", 56)
us = lambda s: int((pd.Timestamp(s) - pd.Timestamp("1899-12-30")).total_seconds()) * 1000000
i0, i1 = np.searchsorted(a["t"], [us("2026-02-17"), us("2026-06-13")]); a = a[i0:i1]
T = (pd.Timestamp("1899-12-30") + pd.to_timedelta(np.asarray(a["t"]), unit="us")).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None).to_numpy("datetime64[us]"); P, A, B, O = (np.asarray(a[k]).astype(float) for k in ("c", "h", "l", "o"))
print("ticks", len(T), T[0], T[-1], "| price inside quote: single", ((P >= B) & (P <= A))[O == 0].mean().round(3), "bundled", ((P >= B) & (P <= A))[O < 0].mean().round(3), "| bad quotes", int(((A <= B) | (B <= 0)).sum()))
mi = T.astype("datetime64[m]"); s = np.flatnonzero(np.r_[True, mi[1:] != mi[:-1]]); e = np.r_[s[1:], len(T)]
q = pd.DataFrame(dict(ny=pd.to_datetime(mi[s]).astype("datetime64[us]"), open=P[s], high=np.maximum.reduceat(P, s), low=np.minimum.reduceat(P, s), close=P[e - 1], volume=np.add.reduceat(np.asarray(a["v"]).astype(float), s), contract="06-26")); q = q[q.ny.dt.dayofweek < 5].reset_index(drop=True)
def nt(c, lo, hi):
    z = pd.read_csv(f"/mnt/user-data/uploads/plbk_data/raw/nt_hist/NQ_{c}_1min.csv", sep=";", comment="#", parse_dates=["time"]); z["ny"] = (z.time.dt.tz_localize("Europe/Berlin", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None) - pd.Timedelta(minutes=1)).astype("datetime64[us]"); z = z.dropna(subset=["ny"]); td = (z.ny + pd.Timedelta(hours=6)).dt.normalize(); z = z[(td >= lo) & (td < hi) & (z.ny.dt.dayofweek < 5)].drop(columns="time"); z["contract"] = c; return z
z = pd.concat([nt("03-26", "2026-01-05", "2026-03-16"), nt("06-26", "2026-03-16", "2026-06-13")]).drop_duplicates("ny").sort_values("ny").reset_index(drop=True)      # same bars and same roll as the historical test of 30 Dec
w = q[q.ny >= "2026-03-16"].merge(z, on="ny", suffixes=("", "_n")); print("ticks against NinjaTrader minutes:", len(w), "shared; identical open/high/low/close", [round(float((w[k] == w[k + "_n"]).mean()), 4) for k in ("open", "high", "low", "close")]); tick_open = q.set_index("ny").open; q = z[["ny", "open", "high", "low", "close", "volume", "contract"]]
data.bars = lambda m: q; b, f = V.features("NQ"); x = V.run("NQ", b, f, V.signals(f), trail=0, delay=1); x = x[(x.day >= "2026-03-16") & (x.day < "2026-06-13")].reset_index(drop=True)
print("trades", len(x), x.groupby(x.day.dt.to_period("M")).size().to_dict(), "stopped", int((x.how == 0).sum()), "median stop", x.stop.median())
print("entry minute open equal to first tick", (tick_open.reindex(x.entry).to_numpy() == x.price.to_numpy()).mean().round(3)); S = lambda v: np.timedelta64(int(v * 1e6), "us"); last = lambda t: np.searchsorted(T, t, side="right") - 1; rows = []
for r in x.itertuples():
    t = np.datetime64(r.entry, "us"); d = r.side; m = dict(day=r.day, hour=r.entry.hour, side=d, D=r.stop, price=r.price, stopped=r.how == 0, slowquote=float((t + S(.5) - T[last(t + S(.5))]) / S(1)))
    for l in (0.1, .5, 1, 2, 5): k = last(t + S(l)); m[f"in{l}"] = d * ((A[k] if d > 0 else B[k]) - r.price)
    stop = r.price - d * r.stop; i = np.searchsorted(T, t); zt = np.datetime64(r.day + pd.Timedelta(minutes=955), "us"); j = np.searchsorted(T, zt); h = np.flatnonzero(d * (P[i:j] - stop) <= 0); bad = (len(h) > 0) != m["stopped"]; print("DIFFERENT EXIT", r.entry, len(h), r.how) if bad else None; m["stopped"] = len(h) > 0
    m["spread"] = A[last(t + S(.5))] - B[last(t + S(.5))]
    av, bv = a["av"], a["bv"]; k = np.searchsorted(T, t + S(.5)); k += int(np.argmax((np.asarray((av if d > 0 else bv)[k:k + 4000])) > 0)); m["next"] = d * (P[k] - r.price); k = last(t + S(.5)); m["half_in"] = (A[k] - B[k]) / 2
    if len(h):
        k = i + h[0]; m["first"] = -d * (P[k] - stop)
        for l in (.1, .5): n = last(T[k] + S(l)); m[f"st{l}"] = max(m["first"], -d * ((B[n] if d > 0 else A[n]) - stop))
        m["out"], m["outh"] = m["st0.1"], m["st0.5"]
    else:
        n, n2 = last(zt + S(.5)), last(zt + S(2)); m["out"], m["outh"] = (-d * ((B[y] if d > 0 else A[y]) - P[j]) for y in (n, n2)); m["half_out"] = (A[n] - B[n]) / 2; m["jump"] = max(abs(P[j:np.searchsorted(T, zt + S(1))] - P[j]))
    rows.append(m)
y = pd.DataFrame(rows); FEE = .5; y["model"] = .71e-4 * y.price; y["cost"] = y["in0.5"] + y.out + FEE; y["harsh"] = y["in2"] + y.outh + FEE; y["extraR"] = (y.cost - y.model) / y.D; y["extraRh"] = (y.harsh - y.model) / y.D
D = lambda s: f"n {len(s):3d} mean {s.mean():+.2f} (+-{1.96 * s.std() / len(s) ** .5:.2f}) median {s.median():+.2f} 95% {s.quantile(.95):+.2f} worst {s.max():+.2f} best {s.min():+.2f}"
for k in ("spread", "slowquote", "in0.1", "in0.5", "in1", "in2", "in5"): print(f"{k:10s}", D(y[k]))
Q = y[y.stopped]; print("STOP first ", D(Q["first"])); print("STOP 0.1s  ", D(Q["st0.1"])); print("STOP 0.5s  ", D(Q["st0.5"])); print("15:55 exit ", D(y[~y.stopped].out))
print("entry by next real trade", D(y.next)); print("15:55 half spread", D(y[~y.stopped].half_out)); print("15:55 largest move in the first second", D(y[~y.stopped].jump)); y["pure"] = y["in0.5"] + np.where(y.stopped, y.out, y.half_out) + FEE; y["pureh"] = y["in1"] + np.where(y.stopped, y.outh, y.half_out * 2) + FEE; print("WITHOUT CLOSING LUCK: cost", D(y.pure), "| R", round(-((y.pure - y.model) / y.D).mean(), 4), "| harsh", D(y.pureh), "| R", round(-((y.pureh - y.model) / y.D).mean(), 4)); print("COST PER ROUND TRIP, points, fees included"); print(" model     ", D(y.model)); print(" primary   ", D(y.cost)); print(" harsh     ", D(y.harsh)); print("change of the average result against the model, R: primary", round(-y.extraR.mean(), 4), "harsh", round(-y.extraRh.mean(), 4), "| cost in R: model", round((y.model / y.D).mean(), 4), "primary", round((y.cost / y.D).mean(), 4))
print("by hour, entry 0.5 s", y.groupby("hour")["in0.5"].agg(["size", "mean", "max"]).round(2).to_dict("index")); y.to_csv("/home/claude/fills/fills_m26.csv", index=False)
