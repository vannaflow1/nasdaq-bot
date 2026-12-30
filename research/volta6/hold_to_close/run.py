"""Redo of the old search's entries the right way: no target, out at 15:55, stops scaled to the day's range. Registered before the run (30 Dec 2026). NQ 2017-2019 only."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import itertools, numpy as np, pandas as pd
from volta6 import data, harness as H, registry as G
ME = "m_hold"; TIMES = (571, 585, 600, 630, 660, 690, 750, 840, 870); STOP = (.1, .2, .35); LV = ("yday", "night", "or5", "or15", "or30"); WIN = ((570, 690), (570, 900))
SIDE = ("overnight", "gap", "yesterday", "trend20", "night_side", "since_open"); NAMES = [f"{s}@{t}x{q}" for s in SIDE for t in TIMES for q in STOP if not (s == "since_open" and t < 585)] + [f"break_{l}@{w[1]}x{q}" for l in LV for w in WIN for q in STOP]
if __name__ == "__main__":
    G.register(ME, "HC-H1", mechanism="Large orders are worked over the day, so a side that is right early pays most at the close; the old search cut every winner at 3R", hypothesis="Some of the old entries earn at least +0.05R after costs when winners run to 15:55", instrument="NQ", dataset="volta6.data", sample_period="2017-2019",
      entry="6 directions at 9 times (09:31-14:30), or a close beyond yesterday's, the night's or the first 5/15/30 minutes' range until 11:30 or 15:00, first break only; in one full minute later", exit="stop 0.1, 0.2 or 0.35 of the mean day range of the last 14 sessions, otherwise 15:55, no target", known_at_decision="bars up to the signal, past sessions", baseline="the same trades with a coin per day",
      costs="0.71 bp, hard case double", variants=NAMES, sample_unit="day", test="t over days; whole-search test: largest t of all variants against 1,000 searches with a coin per day", multiple_testing=f"{len(NAMES)} variants: gate 1 needs t 3.5 and the whole-search p below 0.05", validation="2020-2021 only if something passes", rejection="whole-search p above 0.05", forward_plan="paper test")
    b = data.bars("NQ"); g = data.days("NQ"); d = pd.DatetimeIndex(g["dates"]); o, h, l, c = (g[k] for k in "ohlc"); n = len(d); O = o[:, 0]; pc = g["prev_close"]; last = c[:, -1]; rg = pd.Series(h.max(1) - l.min(1)).rolling(14).mean().shift().to_numpy(); prev = lambda x: np.r_[np.nan, x[:-1]]
    m = b.ny.dt.hour * 60 + b.ny.dt.minute; day = b.ny.dt.normalize(); nb = b[m < 570]; nd = day[m < 570]; q = nb.groupby(nd); NH, NL, NO = (x.reindex(d).to_numpy() for x in (q.high.max(), q.low.min(), q.open.first())); roll = ~np.isfinite(pc)
    base = {"overnight": np.sign(O - NO), "gap": np.sign(O - pc), "yesterday": np.sign(prev(last) - prev(O)), "trend20": np.sign(pd.Series(np.log(last / O)).rolling(20).sum().shift().to_numpy()), "night_side": np.sign((O - NL) / (NH - NL) - .5)}; days_all = {}
    def go(name, sig, side, q):
        T = pd.DataFrame({"signal": sig, "side": side, "stop": q * rg, "exit": d + pd.Timedelta(minutes=955)}).dropna(); T = T[T.side != 0]; x = H.simulate(b, T, 1, .25); F = H.simulate(b, T.assign(side=-T.side), 1, .25); r = H.report(x, "NQ"); G.result(ME, "HC-H1", name, r); cost = .71
        A = (x.R - cost / x.stop_bp).groupby(x.day).sum().reindex(d).to_numpy(); B = (F.R - cost / F.stop_bp).groupby(F.day).sum().reindex(d).to_numpy(); days_all[name] = (A, B); return dict(name=name, n=r["n"], net=r["net_R"], hard=r["hard_R"], t=r["t_net"], win=r["win"], dd=r["maxdd_R"], years=r["by_year"])
    out = []
    for s in SIDE:
        for t in TIMES:
            if s == "since_open" and t < 585: continue
            k = t - 570; side = np.sign(c[:, k - 1] - O) if s == "since_open" else base[s]
            for q in STOP: out.append(go(f"{s}@{t}x{q}", d + pd.Timedelta(minutes=t), side, q))
    for lv in LV:
        s0 = {"yday": 0, "night": 0, "or5": 5, "or15": 15, "or30": 30}[lv]; up, dn = {"yday": (np.where(roll, np.nan, prev(h.max(1))), np.where(roll, np.nan, prev(l.min(1)))), "night": (NH, NL)}.get(lv, (h[:, :max(s0, 1)].max(1), l[:, :max(s0, 1)].min(1)))
        for w in WIN:
            e = w[1] - 570; z = c[:, s0:e]; a = np.where(z > up[:, None], 1, np.where(z < dn[:, None], -1, 0)); hit = (a != 0).any(1); i = (a != 0).argmax(1); side = np.where(hit, a[np.arange(n), i], 0); sig = d + pd.to_timedelta(570 + s0 + i + 1, unit="m")
            for q in STOP: out.append(go(f"break_{lv}@{w[1]}x{q}", sig, side, q))
    D = pd.DataFrame(out).sort_values("t", ascending=False); print(D.head(15).to_string(index=False)); print("positive after costs", (D.net > 0).mean().round(2), "median", D.net.median().round(3))
    A = np.stack([days_all[k][0] for k in days_all]); B = np.stack([days_all[k][1] for k in days_all]); ok = np.isfinite(A) & np.isfinite(B); A0, B0 = np.where(ok, A, 0), np.where(ok, B, 0); N = ok.sum(1); rng = np.random.default_rng(0)
    def T_(X): mu = X.sum(1) / N; sd = np.sqrt((X ** 2).sum(1) / N - mu ** 2); return mu / sd * np.sqrt(N)
    real = T_(A0).max(); null = np.array([T_(np.where(rng.random(n) < .5, A0, B0)).max() for _ in range(1000)]); print("largest t", real.round(2), "lucky searches: median", np.median(null).round(2), "95%", np.quantile(null, .95).round(2), "whole-search p", ((null >= real).sum() + 1) / 1001)
