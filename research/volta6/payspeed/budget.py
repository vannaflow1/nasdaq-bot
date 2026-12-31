"""What does a fixed purse do in one year? Buying stops when the next fee can't be paid from purse + payouts. Same plan as run.py, no choice made here. s=0.5: 25K accounts."""
import re, sys, pathlib; src = open(pathlib.Path(__file__).with_name("run.py")).read().split("B = dict();")[0]; HERE = pathlib.Path(__file__)
src = src.replace("pathlib.Path(__file__)", "HERE").replace("2000.0", "ML").replace("buf + 500.0", "buf + MP").replace(">= 500 - 1e-6", ">= MP - 1e-6").replace("def play(T, idx, U, PL, Q):", "def play(T, idx, U, PL, Q, purse):").replace("elif he[i] == 0", "elif cash + purse >= p[1] and he[i] == 0")
def make(s): g = {"HERE": HERE, "ML": 2000. * s, "MP": 500. * s, "__name__": "x"}; exec(compile(src, "sim", "exec"), g); return g
import numpy as np
for name, s, kw in (("Builder 50K", 1., {}), ("Builder 25K", .5, dict(fee=63, tgt=1500, dll=600, mmax=20, buf=1100, cap1=1000, cap2=1000, goal1=250, goal2=250, ebet=500, fbet=500, daycap=650))):
    g = make(s); F, PE, T0 = g["F"], g["PE"], g["T"]; PL = np.array([g["plan"](**kw)])
    for lab, sh, add in (("no edge", 0., 0.), ("+0.075R", .3, 0.), ("+0.25R", 1., 0.), ("+0.40R invented", 1., .15), ("+0.60R invented", 1., .35)):
        T = T0.copy(); T[..., 1] += add * T[..., 0]; O = []
        for h in (0, 1):
            pool = F.HALF[h]; y = PE.journeys(pool, 20000, 91)[:, :252]; U = np.random.default_rng(92).random(y.shape); Q = np.array([[F.mix(T0, 5, sh, pool), F.mix(T0, 1.5, sh, pool)]]); O.append(g["play"](T, y, U, PL, Q, 600.))
        o = np.concatenate(O); c = o[:, 1]; print(f"{name} {lab:16s} purse 600: no payout in the year {(o[:, 3] == 0).mean():.0%}, ends the year below zero {(c < 0).mean():.0%}, middle {np.median(c):+.0f}, bad {np.quantile(c, .1):+.0f}, good {np.quantile(c, .9):+.0f}, first payout in 42 sessions {(o[:, 0] <= 42).mean():.0%}, evaluations {o[:, 2].mean():.1f}")
