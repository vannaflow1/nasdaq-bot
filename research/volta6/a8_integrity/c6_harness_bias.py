"""a8 check 6: is the harness fair? Coin trades on (i) real bars, (ii) the same bars with the direction of every minute flipped by its own coin (no trend, no reversal possible, same volatility). Both sides taken: a fair harness gives 0 before costs.
Then the R2-H1 limit without stale closes, and what the half days do."""
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from volta6 import data, harness as H
from c3_reproduce import C, band, tt, bars
def both(b, m, share, hm, tick=True):
    g = data.days(m, b=b.assign(volume=1) if "volume" not in b else b); d = g["dates"]; k = (hm[0] - 9) * 60 + hm[1] - 30; f = np.log(g["o"][:, 389] / g["o"][:, k + 1]); s = np.sqrt((pd.Series(f) ** 2).rolling(20).mean().shift(1)).to_numpy() * share * g["c"][:, k - 1]; at = d + pd.Timedelta(hours=hm[0], minutes=hm[1]); r = []
    for sd in (1., -1.): x = H.simulate(b, pd.DataFrame({"signal": at, "side": sd, "stop": s, "exit": d + pd.Timedelta(hours=15, minutes=59)}), 1, data.TICK[m] if tick else None); r.append(x.set_index("day").R)
    return (r[0] + r[1]).dropna() / 2
for m in ("NQ", "ES"):
    b = data.bars(m); q = b.ny.dt.hour * 60 + b.ny.dt.minute; b = b[(q >= 570) & (q < 965)].reset_index(drop=True); new = (b.ny.dt.normalize() != b.ny.dt.normalize().shift()).to_numpy(); O, Hh, L, Cc = (np.log(b[k].to_numpy(float)) for k in ("open", "high", "low", "close")); pc = np.r_[O[0], Cc[:-1]]; pc[new] = O[new]
    for sh in (1., .6, .3):
        res = {hm: both(b, m, sh, hm) for hm in ((10, 30), (12, 0))}; print(m, f"stop {sh} x usual move, both sides, gross R, real bars:", {f"{h}:{n:02d}": (round(v.mean(), 3), round(tt(v), 1)) for (h, n), v in res.items()}, end=" | ")
        z = []
        for i in range(12):
            e = np.random.default_rng(i).choice([-1., 1.], len(b)); dc = e * (Cc - pc); lvl = pd.Series(dc).groupby(np.cumsum(new)).cumsum().to_numpy(); first = pd.Series(O).where(new).ffill().to_numpy(); c2 = first + lvl; p2 = c2 - dc; o2 = p2 + e * (O - pc); u, w = e * (Hh - pc), e * (L - pc); B = b.copy(); B["open"], B["close"], B["high"], B["low"] = (np.round(np.exp(v) / data.TICK[m]) * data.TICK[m] for v in (o2, c2, p2 + np.maximum(u, w), p2 + np.minimum(u, w))); z += [both(B, m, sh, hm).mean() for hm in ((10, 30), (12, 0))]
        print("flipped minutes:", round(np.mean(z), 4), "+-", round(np.std(z) / np.sqrt(len(z)), 4), flush=True)
def lim(st):
    x = {m: band(m, st) for m in ("ES", "YM", "RTY")}; q = pd.concat([(v.bp - c).groupby(v.day).sum() for (m, v), c in zip(x.items(), (1., 1., 1.6))], axis=1); q = q[q.index < "2019"].fillna(0).mean(1); return len(q), round(q.mean(), 2), round(tt(q), 2), {y: round(q[q.index.year == y].mean(), 2) for y in (2017, 2018)}
print("R2-H1 mean of three, limit t 1.5: as run", lim(False), "| days after a half day or holiday left out", lim(True))
