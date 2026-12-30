"""Second version of `base` and `notrail`, written as a plain loop over days, sharing no code with engine.py except the price door. Compares trade by trade."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import math, numpy as np, pandas as pd
from volta6 import data
b = data.bars("NQ").set_index("ny"); r = b.resample("5min", label="right", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
C, HI, LO = r.close.to_numpy(), r.high.to_numpy(), r.low.to_numpy(); T = list(r.index); pos = {t: i for i, t in enumerate(T)}
ema = [C[0]]
for v in C[1:]: ema.append(ema[-1] + (v - ema[-1]) * 2 / 17)
tr = [HI[0] - LO[0]] + [max(HI[i], C[i - 1]) - min(LO[i], C[i - 1]) for i in range(1, len(C))]
days = {d: g for d, g in b.between_time("09:30", "15:59").groupby(b.between_time("09:30", "15:59").index.normalize())}; alld = sorted(days); full = [d for d in alld if len(days[d]) >= 385]
def px(d, t): g = days[d].close; g = g[g.index < d + t]; return g.iloc[-1]
absm = {d: {k: abs(px(d, pd.Timedelta(minutes=570 + k)) / days[d].open.iloc[0] - 1) for k in range(5, 391, 5)} for d in full}
def play(trail):
    res = []
    for n, d in enumerate(full):
        if n < 14: continue
        g = days[d]; O = g.open.iloc[0]; prev = days[alld[alld.index(d) - 1]]; P = prev.close.iloc[-1] if prev.contract.iloc[-1] == g.contract.iloc[-1] else O; armed, trade = True, None
        for ts, m in g.iterrows():
            k = int((ts - d).total_seconds() // 60) - 570
            if k and k % 5 == 0 and ts in pos:                          # a 5-minute bar has just ended
                i = pos[ts]; mean = np.mean([absm[p][k] for p in full[n - 14:n]]); up, dn = max(O, P) * (1 + mean), min(O, P) * (1 - mean); atr = sum(tr[i - 13:i + 1]) / 14
                if trade and trade["in"] and trail:
                    q = trade["best"] - trade["s"] * trail * atr; q = math.floor(q * 4 + 1e-6) / 4 if trade["s"] > 0 else math.ceil(q * 4 - 1e-6) / 4
                    trade["stop"] = max(trade["stop"], q) if trade["s"] > 0 else min(trade["stop"], q)
                if trade is None:
                    if not armed: armed = dn <= C[i] <= up
                    elif 10 <= k < 330:
                        er = abs(C[i] - C[i - 20]) / sum(abs(C[j] - C[j - 1]) for j in range(i - 19, i + 1)); s = 1 if C[i] > ema[i] > ema[i - 3] and C[i] > max(HI[i - 8:i]) and C[i] > up else -1 if C[i] < ema[i] < ema[i - 3] and C[i] < min(LO[i - 8:i]) and C[i] < dn else 0
                        if s and er > .4: trade = {"s": s, "in": False, "sig": ts, "d": math.ceil(2 * atr * 4 - 1e-6) / 4}
            if trade and not trade["in"] and ts > trade["sig"]: trade.update({"in": True, "p": m.open, "stop": m.open - trade["s"] * trade["d"], "best": m.open, "at": ts})
            if trade and trade["in"]:
                s = trade["s"]; out = None
                if k >= 385: out = m.open
                elif s * (m.open - trade["stop"]) <= 0 and ts > trade["at"]: out = m.open
                elif s * ((m.low if s > 0 else m.high) - trade["stop"]) <= 0: out = trade["stop"]
                if out is not None: res.append((trade["sig"], s, trade["d"], s * (out - trade["p"]) / trade["d"])); trade = None; armed = False
                else: trade["best"] = max(trade["best"], m.high) if s > 0 else min(trade["best"], m.low)
    return pd.DataFrame(res, columns=["signal", "side", "stop", "R"])
K = pd.read_pickle("/tmp/viewer_trades.pkl")
for name, tr_ in (("base", 3.5), ("notrail", 0)):
    y = play(tr_); m = K[name][["signal", "side", "stop", "R"]].merge(y, on="signal", how="outer", suffixes=("", "2"), indicator=True); both = m[m._merge == "both"]
    print(name, "first", len(K[name]), "second", len(y), "in both", len(both), "same result", int((abs(both.R - both.R2) < 1e-6).sum()), "gross R", round(K[name].R.mean(), 4), round(y.R.mean(), 4)); print(m[(m._merge != "both") | (abs(m.R - m.R2) > 1e-6)].head(8).to_string())
