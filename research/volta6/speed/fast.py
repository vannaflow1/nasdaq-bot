"""Speed policies for the two finds. Frozen entries, account-aware exits. 2017-2019 only."""
import sys; sys.path[:0] = ["/home/claude/nasdaq-bot", "/home/claude/nasdaq-bot/research/volta6/viewer_trend"]
import copy, itertools, numpy as np, pandas as pd
from numba import njit, prange
import engine as V
from volta6 import data, harness as H, registry as G
from payout import engine as E, strategies as S
LEVEL, COST, K = 28128.0, 2.0, 4
b, f = V.features("NQ"); g = data.days("NQ"); d = pd.DatetimeIndex(g["dates"]); ND = len(d); ses = np.array([str(x.date()) for x in d]); ID = np.arange(120, ND); HALF = [ID[(ID // 20) % 2 == h] for h in (0, 1)]
def pack(T, delay=0):
    """Trades -> [2 (real, flipped), days, K, (distance, result, low, peak)] in points at today's level."""
    out = np.zeros((2, ND, K, 4)); T = T.sort_values("signal").reset_index(drop=True); T["day"] = T.signal.dt.normalize()
    for s in (0, 1):
        x = H.simulate(b, T.assign(side=T.side * (1 - 2 * s)), delay, .25); i = d.get_indexer(x.day); k = x.groupby("day").cumcount().to_numpy(); ok = (i >= 0) & (k < K); z = LEVEL / x.price; out[s, i[ok], k[ok]] = np.c_[x.stop * z, x.points * z, x.mae * x.stop * z, (x.mfe * x.stop * z).clip(lower=0)][ok]
    return out
def tables():
    n5 = pd.Timedelta(minutes=575); c, o, h, l = (g[k] for k in "cohl"); side = np.sign(c[:, 4] - o[:, 0]); p = o[:, 5]; far = np.where(side > 0, p - l[:, :5].min(1), h[:, :5].max(1) - p); gr = S.gap_rank((o, h, l, c, g["v"], g["prev_close"], ses)); keep = ~(gr <= 1 / 3)
    out = {"candle": pack(pd.DataFrame({"signal": d + n5, "side": side, "stop": far, "exit": d + pd.Timedelta(minutes=955)})[keep & (far > 0)])}; sig = V.signals(f)
    for name, rearm in (("viewer", True), ("viewer_reentry", False)): x = V.run("NQ", b, f, sig, trail=0, delay=0, band=rearm); out[name] = pack(pd.DataFrame({"signal": x.signal, "side": x.side, "stop": x.stop, "exit": x.day + pd.Timedelta(minutes=955)}))
    return out
def raw(T, tgt, pool=ID):
    """Net R per trade with a target, real and flipped."""
    r = [];
    for s in (0, 1): t = T[s][pool].reshape(-1, 4); t = t[t[:, 0] > 0]; x = np.where(t[:, 3] >= tgt * t[:, 0] + .25, tgt * t[:, 0], t[:, 1]); r.append((x - COST) / t[:, 0])
    return r
def mix(T, tgt, share, pool):
    """Chance of the real direction so that the average net R is `share` of the measured one."""
    a, z = (x.mean() for x in raw(T, tgt, pool)); return float(np.clip((share * a - z) / (a - z), 0, 1)) if a > z else 1.0

@njit(parallel=True, cache=True)
def sim(T, idx, U, p, re, rf, te, tf, cap, goal, q_e, q_f, flags):
    """One account after the other. Returns [first pass day, first payout day, cash at the end, accounts, passes, payouts, lowest cash, funded lost before a payout]."""
    tgt, ml, ec, kind, fee, cap1, cap2, split, fgoal, fc, wmin, wdays, mmax, t0, b1, t1, b2, t2, dll, _, idle_max = p; J, HZ = idx.shape; out = np.zeros((J, 8))
    for j in prange(J):
        cash = 0.0; low = 0.0; acc = pas = paid = lost = 0; fp = fw = 0; funded = False; need = True; bal = pk = best = cyc = 0.0; wins = c = nd = idle = 0; lock = False
        for k in range(HZ):
            if need: cash -= fee; acc += 1; need = False; funded = False; bal = pk = best = cyc = 0.0; wins = c = nd = idle = 0; lock = False
            low = min(low, cash); side = 0 if U[j, k] < (q_f if funded else q_e) else 1; m = mmax
            if funded: m = t2 if bal >= b2 else (t1 if bal >= b1 else t0)
            R = rf if funded else re; tg = tf if funded else te; fl = 100.0 if lock else min(pk - ml, 100.0); x = 0.0; dead = False; traded = False; spent = 0.0
            if funded: want = cap                                          # day cap in dollars
            else: want = min(tgt - bal, ec * tgt) if goal else 1e12        # close at the goal; with a best-day rule never more than its share
            if funded and goal and kind == 1 and c == 0: want = min(want, max(ml + 600 - bal, 50.0))
            for a in range(T.shape[2]):
                D, r, lo, pe = T[side, idx[j, k], a, 0], T[side, idx[j, k], a, 1], T[side, idx[j, k], a, 2], T[side, idx[j, k], a, 3]
                if D <= 0 or x >= want - 1e-9: continue
                q = np.floor(min(m, R / (2 * (D + 2.0))))
                if dll > 0: q = min(q, np.floor(max(dll + min(x, 0.0), 0.0) / (2 * (D + 2.0))))
                if q <= 0: continue
                traded = True; lim = tg * D; need_pts = (want - x) / (2 * q) + 2.0
                if need_pts < lim: lim = need_pts
                if pe >= lim + .25: r = lim
                if bal + x + 2 * q * (min(lo, r) - 2.0) <= fl: dead = True; break
                x += 2 * q * (r - 2.0)
            idle = 0 if traded else idle + 1
            if dead or (funded and idle_max > 0 and idle >= idle_max):
                if funded and c == 0: lost += 1
                need = True; continue
            bal += x; cyc += x; best = max(best, x); pk = max(pk, bal); nd += traded
            if not funded:
                if bal >= tgt - 1e-6 and best <= ec * bal + 1e-6:
                    pas += 1; funded = True; bal = pk = best = cyc = 0.0; wins = c = nd = idle = 0; lock = False
                    if fp == 0: fp = k + 1
            else:
                if traded and x >= wmin: wins += 1
                w = 0.0; buf = ml + 100
                if kind == 0:
                    if wins >= wdays and bal >= 1000 and cyc > 0: w = min(cap1, bal / 2)
                elif bal - buf >= 500 - 1e-6 and cyc >= fgoal and best <= fc * cyc + 1e-6 and nd >= 2: w = min(cap1 if c == 0 else cap2, bal - buf)
                if w > 0:
                    bal -= w; cash += split * .95 * w; paid += 1; c += 1; wins = 0; cyc = best = 0.0; nd = 0
                    if kind == 0: lock = True
                    if fw == 0: fw = k + 1
                    if c >= 5: need = True
        out[j] = np.array([fp or 999, fw or 999, cash, acc, pas, paid, low, lost], dtype=np.float64)
    return out
P = E.plans(); P["builder_active"] = {**copy.deepcopy(P["mffu_builder_50k"]), "idle_sessions": 0}; PLANS = ("lucid_flex_25k", "lucid_pro_25k", "lucid_flex_50k", "lucid_pro_50k", "mffu_builder_50k", "builder_active"); INF = 1e6
def life(T, plan, s, share, pool, n, seed, hz=63):
    re, rf, te, tf, cap, goal = s; y = E.journeys(pool, n, seed)[:, :hz]; U = np.random.default_rng(seed + 1).random(y.shape); return sim(T, y, U, E.pack(P[plan]), re, rf, te, tf, cap, goal, mix(T, te, share, pool), mix(T, tf, share, pool), 0)
