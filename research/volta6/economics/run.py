import sys, pathlib, itertools, importlib.util, json; H_ = pathlib.Path(__file__).resolve().parent; ROOT = H_.parents[2]; sys.path[:0] = [str(ROOT)]; sys.dont_write_bytecode = True
import numpy as np, pandas as pd; from numba import njit, prange
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
SG = load("signs_run", H_.parent / "signs/run.py"); from volta6 import data, harness as H; from payout.engine import journeys; V = SG.V
q = SG.nq(); data.bars = lambda m: q; b, f = V.features("NQ"); x = V.run("NQ", b, f, V.signals(f), trail=0, delay=1); T1 = pd.DataFrame({"signal": x.signal, "side": x.side, "stop": x.stop, "exit": x.day + pd.Timedelta(minutes=955)}); g = data.days("NQ", b=b); D = pd.DatetimeIndex(g["dates"]); D = D[D >= x.day.min()]; ND = len(D)
def tab(K=4):
    out = np.zeros((2, ND, K, 4))
    for s, k_ in enumerate((1, -1)):
        z = H.simulate(b, T1.assign(side=T1.side * k_), 1, .25); i = D.get_indexer(z.day); k = z.groupby("day").cumcount().to_numpy(); ok = (i >= 0) & (k < K); u = 28128. / z.price; out[s, i[ok], k[ok]] = np.c_[z.stop * u, z.points * u, z.mae * z.stop * u, (z.mfe * z.stop * u).clip(lower=0)][ok]
    return out
@njit(parallel=True, cache=False)
def sim(T, idx, U, P, qe, qf, seed):
    """P = slots, max evaluations at once, purchases a month, bet evaluation, bet funded, reinvest, purse, fee first two, fee later, token trade cost (0 = 7-day rule closes), share of payouts refused.
    Out: first payout session, net, evaluations, passes, payouts, own money used at most, fees, funded accounts that paid, funded closed for inactivity, funded lost."""
    slots, emax, pmonth, be, bf, rein, purse, f1, f2, token, refuse = P; J, HZ = idx.shape; n = int(slots); out = np.zeros((J, 10))
    for j in prange(J):
        np.random.seed(seed + j); inc = fees = own = 0.; fw = 999; ev = ps = pay = paidacc = idlec = lost = 0; bought = 0; has = np.zeros(n); fu = np.zeros(n); s = np.zeros((n, 7))      # bal peak best cycle payouts days idle
        for k in range(HZ):
            if k % 21 == 0: bought = 0
            for i in range(n):
                if has[i] == 0:
                    fee = f1 if ev < 2 else f2; run = 0
                    for m in range(n): run += int(has[m] > 0 and fu[m] == 0)
                    if bought < pmonth and run < emax and fees + fee <= purse + (inc if rein > 0 else 0.): has[i] = 1; fu[i] = 0; s[i] = 0.; fees += fee; ev += 1; bought += 1; own = max(own, fees - inc if rein > 0 else fees)
            for i in range(n):
                if has[i] == 0: continue
                fund = fu[i] > 0; a_ = s[i]; tr = T[0 if U[j, k] < (qf if fund else qe) else 1, idx[j, k]]; bal = a_[0]; fl = min(a_[1] - 1000., 100.); X = 0.; dead = traded = False; tg = 1.5 if fund else 5.; want = 650. if fund else max(1500. - bal, 25.); bet = bf if fund else be
                if fund and a_[4] == 0: want = min(want, max(1350. - bal, 25.))
                for a in range(tr.shape[0]):
                    d, r, lo, pe = tr[a]
                    if d <= 0 or X >= want - 1e-9: continue
                    m = min(np.floor(min(20., bet / (2 * (d + 2.)))), np.floor(max(600. + min(X, 0.), 0.) / (2 * (d + 2.))))
                    if m <= 0: continue
                    traded = True; lim = min(tg * d, (want - X) / (2 * m) + 2.)
                    if pe >= lim + .25: r = lim
                    if bal + X + 2 * m * (min(lo, r) - 2.) <= fl: dead = True; break
                    X += 2 * m * (r - 2.)
                if dead: has[i] = 0; lost += int(fund); continue
                a_[6] = 0 if traded else a_[6] + 1
                if fund and a_[6] >= 5:
                    if token > 0: X -= token; a_[6] = 0
                    else: has[i] = 0; idlec += 1; continue
                a_[0] += X; a_[3] += X; a_[2] = max(a_[2], X); a_[1] = max(a_[1], a_[0]); a_[5] += traded
                if not fund:
                    if a_[0] >= 1500 - 1e-6: fu[i] = 1; s[i] = 0.; ps += 1
                elif a_[0] - 1100 >= 250 - 1e-6 and a_[3] >= 250 and a_[2] <= .5 * a_[3] + 1e-6 and a_[5] >= 2:
                    w = min(1000., a_[0] - 1100.); a_[0] -= w; got = .8 * w if np.random.random() >= refuse else 0.; inc += got; pay += int(got > 0); paidacc += int(a_[4] == 0); a_[4] += 1; a_[2] = a_[3] = a_[5] = 0.
                    if fw == 999 and got > 0: fw = k + 1
                    if a_[4] >= 5: has[i] = 0
        out[j] = np.array([fw, inc - fees, ev, ps, pay, own, fees, paidacc, idlec, lost])
    return out
def meanR(T, s, pool, tg): t = T[s][pool].reshape(-1, 4); t = t[t[:, 0] > 0]; return ((np.where(t[:, 3] >= tg * t[:, 0] + .25, tg * t[:, 0], t[:, 1]) - 2.) / t[:, 0]).mean()
def mix(T, tg, sh, pool): a, z = meanR(T, 0, pool, tg), meanR(T, 1, pool, tg); return float(np.clip((sh * a - z) / (a - z), 0, 1)) if a > z else 1.
T = tab(); ALL = np.arange(ND); HALF = [ALL[(ALL // 20) % 2 == h] for h in (0, 1)]; ACC = {"one": (1, 1), "two together": (2, 2), "two staggered": (2, 1)}; MON = (1, 2, 3, 99); BE = (200., 350., 500., 600.); BF = (200., 350., 500.); REI = (1, 0)
SET = list(itertools.product(ACC, MON, BE, BF, REI))
def par(s, purse=600., f1=63., f2=73.5, token=0., refuse=0.): a, m, e, u, r = s; return np.array([*ACC[a], m, e, u, r, purse, f1, f2, token, refuse], float)
def mc(s, sh, pool, n=20000, seed=91, T_=None, hz=252, **k): t = T if T_ is None else T_; y = journeys(pool, n, seed)[:, :hz]; U = np.random.default_rng(seed + 1).random(y.shape); return sim(t, y, U, par(s, **k), mix(T, 5, sh, pool), mix(T, 1.5, sh, pool), seed)
def replay(s, T_=None, hz=252, **k): st = np.arange(ND - hz + 1); y = st[:, None] + np.arange(hz); return sim(T if T_ is None else T_, y, np.zeros(y.shape), par(s, **k), 1., 1., 5)
def show(o): 
    f = o[:, 0]; n = o[:, 1]; return dict(avg=n.mean(), mid=np.median(n), bad=np.quantile(n, .1), good=np.quantile(n, .9), plus=(n > 0).mean(), paid42=(f <= 42).mean(), paid126=(f <= 126).mean(), nopay=(o[:, 4] == 0).mean(), first=np.median(np.where(f > 900, 999, f)), passp=o[:, 3].sum() / o[:, 2].sum(), fundpay=o[:, 7].sum() / max(o[:, 3].sum(), 1), payouts=o[:, 4].mean(), evals=o[:, 2].mean(), own=o[:, 5].mean(), own90=np.quantile(o[:, 5], .9), all_gone=(o[:, 5] > 525).mean(), idle=o[:, 8].mean(), dead=o[:, 9].mean())
def line(n, r): print(f"{n:62s} avg {r['avg']:+6.0f} mid {r['mid']:+6.0f} bad {r['bad']:+5.0f} good {r['good']:+6.0f} | year>0 {r['plus']:.0%} no payout {r['nopay']:.0%} | paid 2mo {r['paid42']:.0%} 6mo {r['paid126']:.0%} first {r['first']:.0f} | pass {r['passp']:.0%} funded pays {r['fundpay']:.0%} payouts {r['payouts']:.1f} evals {r['evals']:.1f} | own {r['own']:.0f} own90 {r['own90']:.0f} purse gone {r['all_gone']:.0%} idle-closed {r['idle']:.1f}")
if __name__ == "__main__":
    print("sessions", ND, D[0].date(), D[-1].date(), "trades", int((T[0, :, :, 0] > 0).sum()), "per trade", round(meanR(T, 0, ALL, 1e9), 3)); BASE = ("one", 99, 500., 500., 1); print("\nBASE one account, $500, no limit"); 
    for lab, sh in (("as measured", 1.), ("a third", .3), ("no edge", 0.)): line("Monte Carlo " + lab, show(mc(BASE, sh, ALL)))
    line("replay, true order", show(replay(BASE)))
    for lab, k in (("token trade instead of 7-day rule", dict(token=4.)), ("price always $105", dict(f1=105., f2=105.)), ("10% of payouts refused", dict(refuse=.1)), ("price always $63, token (as told earlier today)", dict(f2=63., token=4.))): line("  " + lab, show(mc(BASE, 1., ALL, **k)))
    circ = (np.arange(ND)[:, None] + np.arange(252)) % ND; line("  replay, circular (every day counts the same)", show(sim(T, circ, np.zeros(circ.shape), par(BASE), 1., 1., 5)))
    for bl in (20, 60, 126): gg = np.random.default_rng(3); y = ((gg.integers(0, ND, (20000, 252 // bl + 1))[:, :, None] + np.arange(bl)).reshape(20000, -1)[:, :252]) % ND; line(f"  blocks of {bl} days, history not redrawn", show(sim(T, y, np.zeros(y.shape), par(BASE), 1., 1., 5)))
    # choice on one half, judged on the other
    CH = {}; tab_ = {}
    for h in (0, 1):
        for sh in (1., .3):
            y = journeys(HALF[h], 6000, 5); U = np.random.default_rng(6).random(y.shape); qe, qf = mix(T, 5, sh, HALF[h]), mix(T, 1.5, sh, HALF[h])
            for s in SET: o = sim(T, y, U, par(s), qe, qf, 5); tab_[h, sh, s] = (o[:, 1].mean(), (o[:, 1] > 0).mean(), (o[:, 0] <= 126).mean(), np.quantile(o[:, 5], .9))
        M = {s: np.mean([tab_[h, 1., s], tab_[h, .3, s]], 0) for s in SET}
        def nb(s): a, m, e, u, r = s; i, j = BE.index(e), BF.index(u); return [s] + [(a, m, BE[i + d], u, r) for d in (-1, 1) if 0 <= i + d < 4] + [(a, m, e, BF[j + d], r) for d in (-1, 1) if 0 <= j + d < 3]
        S = {s: np.mean([M[t] for t in nb(s)], 0) for s in SET}; cap = next(c for c in (300, 350, 400, 450, 500, 550) if sum(max(tab_[h, 1., s][3], tab_[h, .3, s][3]) <= c for s in SET) >= 10); ok = [s for s in SET if max(tab_[h, 1., s][3], tab_[h, .3, s][3]) <= cap]; print('\nobjective C limit', cap, 'policies', len(ok), 'least own90', min(max(tab_[h, 1., s][3], tab_[h, .3, s][3]) for s in SET)); CH[h] = dict(A=max(SET, key=lambda s: S[s][0]), B=max(SET, key=lambda s: S[s][1]), C=max(ok, key=lambda s: S[s][2])); print("\nhalf", h, "chosen", CH[h])
    print("\nJUDGED ON THE OTHER HALF"); J = {}
    for ob in "ABC":
        for lab, sh in (("measured", 1.), ("a third", .3), ("no edge", 0.)): J[ob, lab] = np.concatenate([mc(CH[h][ob], sh, HALF[1 - h]) for h in (0, 1)]); line(f"{ob} {lab}", show(J[ob, lab]))
    for ob in "ABC":
        for lab, sh in (("measured", 1.), ("a third", .3)): line(f"{ob} {lab}, with token trade", show(np.concatenate([mc(CH[h][ob], sh, HALF[1 - h], token=4.) for h in (0, 1)])))
    for lab, sh in (("measured", 1.), ("a third", .3)): line(f"BASE {lab}, with token trade", show(np.concatenate([mc(BASE, sh, HALF[1 - h], token=4.) for h in (0, 1)])))
    for lab, sh in (("measured", 1.), ("a third", .3), ("no edge", 0.)): line(f"BASE {lab}, same halves", show(np.concatenate([mc(BASE, sh, HALF[1 - h]) for h in (0, 1)])))
    print("\nMONTHLY LIMIT, only the limit differs, all days")
    for a, e, u in (("one", 500., 500.), ("one", 350., 350.), ("two together", 350., 350.)):
        for m in MON:
            for lab, sh in (("measured", 1.), ("a third", .3)): line(f"{a} ${e:.0f}/${u:.0f} limit {m if m < 99 else 'none'} {lab}", show(mc((a, m, e, u, 1), sh, ALL)))
    print("\nRISK, one account, limit 2, all days")
    for e, u in ((200., 200.), (350., 200.), (350., 350.), (500., 200.), (500., 350.), (500., 500.), (600., 350.), (600., 500.)):
        for lab, sh in (("measured", 1.), ("a third", .3)): line(f"${e:.0f}/${u:.0f} {lab}", show(mc(("one", 2, e, u, 1), sh, ALL)))
    print("\nACCOUNTS, $500/$350, limit 2; payouts reinvested or kept")
    for a in ACC:
        for r in REI:
            for lab, sh in (("measured", 1.), ("a third", .3)): line(f"{a} {'reinvest' if r else 'keep'} {lab}", show(mc((a, 2, 500., 350., r), sh, ALL)))
    # concentration
    print("\nCONCENTRATION"); net = np.where(T[0, :, :, 0] > 0, (T[0, :, :, 1] - 2) / np.where(T[0, :, :, 0] > 0, T[0, :, :, 0], 1), 0).sum(1); per = D.to_period("M"); mo = pd.Series(net).groupby(np.asarray(per)).sum(); best = mo.nlargest(15).index; inb = np.isin(np.asarray(per), best); print("best 15 of", len(mo), "months:", round(mo[best].sum() / mo.sum(), 2), "of the strategy's profit")
    def cut(mask, how):
        Z = T.copy()
        if how == "miss": Z[:, mask] = 0
        else: w = Z[0, :, :, 1] > 0; w &= mask[:, None]; Z[0, :, :, 1][w] /= 2; Z[0, :, :, 3][mask] /= 2
        return Z
    rng = np.random.default_rng(4); SC = {"all months": T, "best 15 missed": cut(inb, "miss"), "best 15 with half the winners": cut(inb, "half")}; RP = ("one", 2, 500., 350., 1)
    for nm, Z in SC.items(): Z = Z; r_ = np.where(Z[0, :, :, 0] > 0, (Z[0, :, :, 1] - 2) / np.where(Z[0, :, :, 0] > 0, Z[0, :, :, 0], 1), 0).sum(); y = journeys(ALL, 20000, 91); line(f"{nm} (strategy total {r_:+.0f}R) MC", show(sim(Z, y, np.zeros(y.shape), par(RP), 1., 1., 91))); line("   replay", show(replay(RP, T_=Z)))
    C_ = [show(sim(cut(np.isin(np.asarray(per), rng.choice(mo.index, 15, replace=False)), "miss"), journeys(ALL, 4000, 50 + i), np.zeros((4000, 252)), par(RP), 1., 1., 9)) for i in range(20)]; line("15 random months missed, 20 draws MC", {k: np.mean([c[k] for c in C_]) for k in C_[0]})
    o = replay(RP); early = np.array([inb[i:i + 63].any() for i in range(len(o))]); line(f"replay, best month in first 63 sessions ({early.mean():.0%} of starts)", show(o[early])); line("replay, none in the first 63 sessions", show(o[~early]))
    print("\nCONFIDENCE: 300 redrawn histories x 1,000 years, 95% range of the true value")
    for nm, s in (("BASE", BASE), ("limit 2, $500/$350", RP), ("A", CH[0]["A"]), ("B", CH[0]["B"]), ("C", CH[0]["C"])):
        R = []
        for i in range(300): gg = np.random.default_rng(1000 + i); h = ((gg.integers(0, ND, ND // 20 + 1)[:, None] + np.arange(20)).ravel()[:ND]) % ND; k = ((gg.integers(0, ND, (1000, 13))[:, :, None] + np.arange(20)).reshape(1000, -1)[:, :252]) % ND; o = sim(T, h[k], np.zeros(k.shape), par(s), 1., 1., i); R.append((o[:, 1].mean(), (o[:, 1] > 0).mean(), (o[:, 0] <= 126).mean(), (o[:, 5] > 525).mean()))
        R = np.array(R); print(f"{nm:22s} {s} | average year {np.quantile(R[:, 0], [.025, .5, .975]).round(0)} | year>0 {np.quantile(R[:, 1], [.025, .5, .975]).round(2)} | paid 6mo {np.quantile(R[:, 2], [.025, .5, .975]).round(2)} | purse gone {np.quantile(R[:, 3], [.025, .5, .975]).round(2)}")
