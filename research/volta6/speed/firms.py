"""Which plan for the video strategy, and what is spent before the first payout? 2017-2019, half edge, settings chosen on one half of the days and judged on the other. Rules and prices read 30 Dec 2026, mostly on review sites."""
from fast import *
N = ("fee", "tgt", "ml", "ec", "mind", "tr", "buf", "minp", "cap1", "cap2", "split", "fgoal", "fc", "wdays", "wmin", "half", "dlle", "dllf", "m0", "b1", "m1", "b2", "m2")      # tr = funded limit trails open profit
def plan(**k): z = dict(fee=0, tgt=3000, ml=2000, ec=1, mind=1, tr=0, buf=2100, minp=500, cap1=1e9, cap2=1e9, split=.9, fgoal=0, fc=1, wdays=0, wmin=0, half=0, dlle=0, dllf=0, m0=40, b1=1e9, m1=40, b2=1e9, m2=40); z.update(k); return np.array([float(z[n]) for n in N])
FIRMS = {  # price paid now, list price, rules
 "MFFU Builder 50K": (107, 153, dict(cap1=2000, cap2=2000, split=.8, fgoal=500, fc=.5, dlle=1000, dllf=1000)),
 "MFFU Rapid EOD 50K": (165, 275, dict(ec=.3, mind=4, m0=30, m1=30, m2=30)),
 "MFFU Rapid 50K": (125, 209, dict(ec=.5, mind=2, tr=1)),
 "Lucid Pro 50K": (127, 180, dict(cap1=2000, cap2=2500, fgoal=500, fc=.4)),
 "Lucid Flex 50K": (90, 128, dict(ec=.4, buf=0, minp=500, cap1=2000, cap2=2000, wdays=5, wmin=150, half=1, m0=20, b1=1000, m1=30, b2=2000, m2=40)),
 "Tradeify Select Daily 50K": (122, 174, dict(ec=.4, mind=3, minp=250, cap1=1250, cap2=1250, dllf=1000, m0=20, b1=1500, m1=30, b2=3000, m2=40)),
 "Tradeify Select Flex 50K": (122, 174, dict(ec=.4, mind=3, buf=0, minp=250, cap1=2500, cap2=2500, wdays=5, wmin=150, half=1, m0=20, b1=1500, m1=30, b2=3000, m2=40)),
 "MFFU Builder 25K": (63, 105, dict(tgt=1500, ml=1000, buf=1100, minp=250, cap1=1000, cap2=1000, split=.8, fgoal=250, fc=.5, dlle=600, dllf=600, m0=20, m1=20, m2=20)),
 "MFFU Rapid EOD 25K": (97, 162, dict(tgt=1500, ml=1000, ec=.3, mind=4, buf=1100, minp=500, m0=20, m1=20, m2=20)),
 "Lucid Pro 25K": (82, 123, dict(tgt=1250, ml=1000, buf=1100, minp=500, cap1=1000, cap2=1500, fgoal=250, fc=.4, m0=20, m1=20, m2=20))}
@njit(parallel=True, cache=True)
def sim2(T, idx, U, p, re, rf, te, tf, cap, gf, q_e, q_f):
    """Columns: first pass day, first payout day, cash, accounts, passes, payouts, lowest cash, fees until the first payout (or all), size of the first payout."""
    fee, tgt, ml, ec, mind, tr, buf, minp, cap1, cap2, split, fgoal, fc, wdays, wmin, half, dlle, dllf, m0, b1, m1, b2, m2 = p; J, HZ = idx.shape; out = np.zeros((J, 9))
    for j in prange(J):
        cash = low = 0.0; acc = pas = paid = 0; fp = fw = 0; spent = fpay = 0.0; funded = False; need = True; bal = pk = best = cyc = 0.0; wins = c = nd = 0; lock = False
        for k in range(HZ):
            if need:
                cash -= fee; acc += 1; need = False; funded = False; bal = pk = best = cyc = 0.0; wins = c = nd = 0; lock = False
                if fw == 0: spent += fee
            low = min(low, cash); side = 0 if U[j, k] < (q_f if funded else q_e) else 1; m = m0
            if funded: m = m2 if bal >= b2 else (m1 if bal >= b1 else m0)
            else: m = m2
            R = rf if funded else re; tg = tf if funded else te; dll = dllf if funded else dlle; fl = 100.0 if lock else min(pk - ml, 100.0); x = 0.0; dead = False; traded = False
            want = cap if funded else min(max(tgt - bal, 50.0), ec * tgt)
            if funded and gf and buf > 0 and c == 0: want = min(want, max(buf + minp - bal, 50.0))
            for a in range(T.shape[2]):
                D, r, lo, pe = T[side, idx[j, k], a, 0], T[side, idx[j, k], a, 1], T[side, idx[j, k], a, 2], T[side, idx[j, k], a, 3]
                if D <= 0 or x >= want - 1e-9: continue
                q = np.floor(min(m, R / (2 * (D + 2.0))))
                if dll > 0: q = min(q, np.floor(max(dll + min(x, 0.0), 0.0) / (2 * (D + 2.0))))
                if q <= 0: continue
                traded = True; lim = tg * D; w_ = (want - x) / (2 * q) + 2.0
                if w_ < lim: lim = w_
                top = min(pe, lim)
                if pe >= lim + .25: r = lim
                if bal + x + 2 * q * (min(lo, r) - 2.0) <= fl: dead = True; break
                if funded and tr > 0:                                     # open profit lifts the floor
                    pk = max(pk, bal + x + 2 * q * max(top, 0.0)); fl = 100.0 if lock else max(fl, min(pk - ml, 100.0))
                    if bal + x + 2 * q * (r - 2.0) <= fl: dead = True; break
                x += 2 * q * (r - 2.0)
            if dead: need = True; continue
            bal += x; cyc += x; best = max(best, x); pk = max(pk, bal); nd += traded
            if not funded:
                if bal >= tgt - 1e-6 and best <= ec * bal + 1e-6 and nd >= mind:
                    pas += 1; funded = True; bal = pk = best = cyc = 0.0; wins = c = nd = 0; lock = False
                    if fp == 0: fp = k + 1
            else:
                if traded and x >= wmin: wins += 1
                w = 0.0
                if half > 0:
                    if wins >= wdays and bal >= 2 * minp and cyc > 0: w = min(cap1, bal / 2)
                elif bal - buf >= minp - 1e-6 and cyc >= max(fgoal, 1.0) and best <= fc * cyc + 1e-6 and nd >= 2 - (fc >= 1): w = min(cap1 if c == 0 else cap2, bal - buf)
                if w > 0:
                    bal -= w; cash += split * .95 * w; paid += 1; c += 1; wins = 0; cyc = best = 0.0; nd = 0
                    if half > 0: lock = True
                    if fw == 0: fw = k + 1; fpay = split * w
                    if c >= 5: need = True
        out[j] = np.array([fp or 9999, fw or 9999, cash, acc, pas, paid, low, spent, fpay], dtype=np.float64)
    return out
if __name__ == "__main__":
    Tv = tables()["viewer"]
    for nm, pl in (("MFFU Builder 50K", "builder_active"), ("Lucid Pro 50K", "lucid_pro_50k")):
        y = E.journeys(ID, 3000, 4); U = np.random.default_rng(1).random(y.shape); a = sim(Tv, y, U, E.pack(P[pl]), 1000., 1000., 5, 1.5, 1300., True, .7, .7, 0); f0, _, k0 = FIRMS[nm]; z = sim2(Tv, y, U, plan(fee=f0, **k0), 1000., 1000., 5, 1.5, 1300., True, .7, .7); print("check", nm, a[:, [1, 2, 3, 4, 5]].mean(0).round(2), z[:, [1, 2, 3, 4, 5]].mean(0).round(2))
    rows = []; TG = (1.5, 2, 3, 5, INF)
    for nm, (price, lst, k) in FIRMS.items():
        u = .5 if "25K" in nm else 1.; p = plan(fee=price, **k); RE = RF = [u * z for z in (300, 500, 700, 1000)]; CAP = [u * z for z in (300, 700, 1000, 1300, 2000)] + [INF]; SET = list(itertools.product(RE, RF, TG, TG, CAP, (False, True)))
        for goal in ("speed", "money"):
            ch = []
            for h in (0, 1):
                yy = E.journeys(HALF[h], 400, 5)[:, :126]; UU = np.random.default_rng(6).random(yy.shape); mx = {t: mix(Tv, t, .5, HALF[h]) for t in TG}; sc = {}
                for s in SET: o = sim2(Tv, yy, UU, p, s[0], s[1], s[2], s[3], s[4], s[5], mx[s[2]], mx[s[3]]); sc[s] = (o[:, 1] <= 42).mean() if goal == "speed" else o[:, 2].mean()
                ax = (RE, RF, TG, TG, CAP); sm = {}
                for s in SET: nb = [sc[s]] + [sc[s[:i] + (A[w],) + s[i + 1:]] for i, A in enumerate(ax) for w in (A.index(s[i]) - 1, A.index(s[i]) + 1) if 0 <= w < len(A)]; sm[s] = np.mean(nb)
                ch.append(max(sm, key=sm.get))
            def go(sh, hz, fee=price, n=6000):
                O = []
                for h in (0, 1): s = ch[h]; pool = HALF[1 - h]; g_ = np.random.default_rng(31); y = np.concatenate([E.journeys(pool, n, 31 + i) for i in range(-(-hz // 252))], 1)[:, :hz]; U = g_.random(y.shape); q = p.copy(); q[0] = fee; O.append(sim2(Tv, y, U, q, *s, mix(Tv, s[2], sh, pool), mix(Tv, s[3], sh, pool)))
                return np.concatenate(O)
            o, y1, l3 = go(.5, 63), go(.5, 252), go(.5, 756); y1l = go(.5, 252, lst); y0 = go(0., 252); z = l3[:, 7]
            rows.append(dict(plan=nm, goal=goal, price=price, paid1m=(o[:, 1] <= 21).mean(), paid2m=(o[:, 1] <= 42).mean(), paid3m=(o[:, 1] <= 63).mean(), net3m=o[:, 2].mean(), year=y1[:, 2].mean(), mid=np.median(y1[:, 2]), bad=np.quantile(y1[:, 2], .1), yr_list=y1l[:, 2].mean(), yr_none=y0[:, 2].mean(), evals_yr=y1[:, 3].mean(), first=np.median(l3[l3[:, 8] > 0, 8]), sp50=np.quantile(z, .5), sp75=np.quantile(z, .75), sp90=np.quantile(z, .9), sp95=np.quantile(z, .95), sp99=np.quantile(z, .99), chosen=ch[0], chosen2=ch[1]))
    D = pd.DataFrame(rows); D.to_pickle("/tmp/firms.pkl"); pd.set_option("display.width", 260, "display.max_columns", 40)
    for goal in ("speed", "money"): d_ = D[D.goal == goal].sort_values("paid2m" if goal == "speed" else "year", ascending=False).drop(columns="goal"); print("\n", goal); print(d_.drop(columns=["chosen", "chosen2"]).round(2).to_string(index=False)); [print(r.plan, r.chosen, r.chosen2) for r in d_.itertuples()]
