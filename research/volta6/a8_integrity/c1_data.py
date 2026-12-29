"""a8 check 1: data faults and look-ahead in volta6.data. No signal is judged here."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6 import data
B = {m: data.bars(m) for m in ("NQ", "ES", "YM", "RTY", "NQ_flow", "GC", "CL", "ZN")}
for m, b in B.items(): print(m, b.ny.min(), b.ny.max(), "first/last price", b.close.iloc[0], b.close.iloc[-1], "high<low", int((b.high < b.low).sum()), "open/close outside", int(((b.open > b.high + 1e-3) | (b.open < b.low - 1e-3) | (b.close > b.high + 1e-3) | (b.close < b.low - 1e-3)).sum()))
print("\ndays(): dropped days, back-filled minutes, stale prev_close")
for m in ("NQ", "ES", "YM", "RTY", "GC", "CL", "NQ_flow"):
    b = B[m]; q = b.ny.dt.hour * 60 + b.ny.dt.minute; w = b[(q >= 570) & (q < 960)]; mm = (q[w.index] - 570).to_numpy(); d = w.ny.dt.normalize(); cnt = d.value_counts().sort_index(); first = pd.Series(mm).groupby(d.to_numpy()).min(); g = data.days(m, b=b); keep = g["dates"]; allday = cnt.index
    pos = allday.get_indexer(keep); stale = [str(keep[i].date()) for i in range(1, len(keep)) if pos[i] - pos[i - 1] > 1 and np.isfinite(g["prev_close"][i])]
    miss = 390 - cnt.reindex(keep); print(m, "days with bars", len(cnt), "kept", len(keep), "| dropped", [str(x.date()) + ":" + str(cnt[x]) for x in allday.difference(keep)][:24], "| kept days whose first bar is late (bfill look-ahead)", int((first.reindex(keep) > 0).sum()), "| missing minutes per kept day mean/max", round(miss.mean(), 2), int(miss.max()), "| prev_close NaN", int(np.isnan(g["prev_close"]).sum()), "| prev_close skips a dropped day", len(stale), stale[:12])
print("\nclock: 1-min corr with NQ at lag -1,0,1 by half year and max roll-type gap outside the blanked window")
n = np.log(B["NQ"].set_index("ny").close).diff()
for m in ("ES", "YM", "RTY", "NQ_flow"):
    x = np.log(B[m].set_index("ny").close).diff(); j = pd.concat([n, x], axis=1, keys=["a", "b"]).dropna(); j = j[(j.index.hour >= 10) & (j.index.hour < 15)]; print(m, {f"{y}H{1 + h}": [round(j.a[k].corr(j.b.shift(s)[k]), 2) for s in (-1, 0, 1)] for y in (2017, 2018, 2019) for h in (0, 1) for k in [(j.index.year == y) & ((j.index.month > 6) == h)] if k.sum() > 999})
gn = data.days("NQ", b=B["NQ"]); raw = lambda g: pd.Series(np.r_[np.nan, np.log(g["o"][1:, 0] / g["c"][:-1, -1])] * 1e4, index=g["dates"])
for m in ("ES", "YM", "RTY"):
    g = data.days(m, b=B[m]); r = raw(g); r5 = pd.Series(g["prev_close"], index=g["dates"]); z = pd.concat([r, raw(gn).where(np.isfinite(gn["prev_close"])), r5.isna()], axis=1, keys=["m", "nq", "blank"]).dropna(); e = z.m - z.nq * (z.m * z.nq).sum() / (z.nq ** 2).sum(); print(m, "largest unexplained overnight gaps bp (blanked?)", [(str(i.date()), round(e[i], 0), bool(z.blank[i])) for i in e.abs().nlargest(10).index])
print("\nNQ repo contract against NQ_flow")
a = B["NQ"].groupby(B["NQ"].ny.dt.normalize()).contract.agg(["first", "last", "nunique"]); f = B["NQ_flow"].groupby(B["NQ_flow"].ny.dt.normalize()).contract.agg(["first", "last", "nunique"]); print("days with 2 contracts", int((a["nunique"] > 1).sum()), int((f["nunique"] > 1).sum())); print("rolls NQ", [(str(i.date()), c) for i, c in a["last"][a["last"] != a["last"].shift()].items()]); print("rolls flow", [(str(i.date()), c) for i, c in f["last"][f["last"] != f["last"].shift()].items()])
p = B["NQ"].merge(B["NQ_flow"], on="ny", suffixes=("", "_f")); s = p.close - p.close_f; print("minutes", len(p), "same close", round((s.abs() < .01).mean(), 4), "same volume", round((p.volume == p.volume_f).mean(), 4)); print("buy+sell=volume", round(((B["NQ_flow"].buy + B["NQ_flow"].sell) / B["NQ_flow"].volume).describe()[["min", "50%", "max"]].tolist()[1], 3))
print("\nVIX timing: corr of VIX change on row date D with NQ close-to-close of D-1, D, D+1")
v = pd.read_csv("/home/claude/nasdaq-bot/knowledge/macro_daily.csv", usecols=["date", "vix"]).query("date < '2020-01-01' and date >= '2016-12-15'").dropna(); v = v.set_index(pd.DatetimeIndex(v.date)).vix; r = pd.Series(np.log(gn["c"][:, -1] / gn["prev_close"]), index=gn["dates"]); dv = np.log(v).diff().reindex(r.index); print([round(dv.corr(r.shift(k)), 2) for k in (1, 0, -1)], "VIX 5 Feb 2018", v["2018-02-05"], "VIX 24 Dec 2018", v["2018-12-24"])
