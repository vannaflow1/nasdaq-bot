"""Minimum a strategy must earn for a purse of $600. Written before the run: GOOD ENOUGH = a year ends with money lost in at most 1 of 10 cases AND a first payout within 42 sessions in at least 6 of 10.
Builder 25K ($63). Invented trades: stop -1R, target +T R, net of costs, independent. Smaller distances (goal, day cap) get the hit chance of the same random walk with drift. Bets: $250, $350, $500 a trade, the best one is taken."""
import numpy as np
from numba import njit, prange
def drift(p, T):
    a, b = -8., 8.
    f = lambda m: (T / T) / (1 + T) if abs(m) < 1e-9 else (1 - np.exp(-2 * m)) / (1 - np.exp(-2 * m * (1 + T)))
    for _ in range(80):
        m = (a + b) / 2
        if f(m) < p: a = m
        else: b = m
    return m
@njit
def hit(m, w): return 1 / (1 + w) if abs(m) < 1e-7 else (1 - np.exp(-2 * m)) / (1 - np.exp(-2 * m * (1 + w)))
@njit(parallel=True)
def sim(m, T, freq, bet, purse, fee, n, seed, H=252):
    out = np.zeros((n, 4)); full = int(freq); part = freq - full
    for j in prange(n):
        np.random.seed(seed + j); cash = 0.; has = fund = False; bal = pk = best = cyc = 0.; c = nd = 0; fw = 999; paid = 0; acc = 0
        for k in range(H):
            if not has:
                if cash + purse < fee: break
                cash -= fee; acc += 1; has = True; fund = False; bal = pk = best = cyc = 0.; c = nd = 0
            fl = min(pk - 1000., 100.); x = 0.; N = full + (np.random.random() < part); dead = False; want = 650. if fund else max(1500. - bal, 25.)
            if fund and c == 0: want = min(want, max(1350. - bal, 25.))
            for a in range(N):
                if x >= want - 1e-9: break
                R = min(bet, 600. + min(x, 0.))
                if R < 40: break
                w = min(T, (want - x) / R); x += R * w if np.random.random() < hit(m, w) else -R
                if bal + x <= fl: dead = True; break
            if dead: has = False; continue
            bal += x; cyc += x; best = max(best, x); pk = max(pk, bal); nd += N > 0
            if not fund:
                if bal >= 1500 - 1e-6: fund = True; bal = pk = best = cyc = 0.; c = nd = 0
            elif bal >= 1350 - 1e-6 and cyc >= 250 and best <= .5 * cyc + 1e-6 and nd >= 2:
                v = min(1000., bal - 1100.); bal -= v; cash += .8 * .95 * v; c += 1; paid += 1; cyc = best = 0.; nd = 0
                if fw == 999: fw = k + 1
                if c >= 5: has = False
        out[j] = np.array([fw, cash, paid, acc])
    return out
if __name__ == "__main__":
    print("average needed (net R per trade), smallest that is good enough")
    for freq in (.57, 1., 2.):
        for T in (1., 1.5, 2., 3.):
            ok = None
            for e in np.arange(0, 1.001, .025):
                p = (1 + e) / (1 + T)
                if p >= .97: break
                m = drift(p, T); B = []
                for bet in (250., 350., 500.): o = sim(m, T, freq, bet, 600., 63., 20000, 7); B.append(((o[:, 1] < 0).mean(), (o[:, 0] <= 42).mean(), np.median(o[:, 1]), bet, (o[:, 2] == 0).mean()))
                G = [b for b in B if b[0] <= .10 and b[1] >= .60]
                if G: ok = (e, p, min(G)); break
            print(f"trades a day {freq}, target {T}R:", "not reached" if ok is None else f"average +{ok[0]:.3f}R, win rate {ok[1]:.0%} (break-even {1 / (1 + T):.0%}), bet {ok[2][3]:.0f}: loss year {ok[2][0]:.0%}, paid in 42 {ok[2][1]:.0%}, middle year {ok[2][2]:+.0f}")
    print("\nfor comparison, 0.57 trades a day, 2R:"); 
    for e in (0, .075, .15, .25, .3, .4, .5):
        r = []
        for bet in (250., 350., 500.): o = sim(drift((1 + e) / 3, 2.), 2., .57, bet, 600., 63., 20000, 7); r.append(f"${bet:.0f}: loss {(o[:, 1] < 0).mean():.0%} paid42 {(o[:, 0] <= 42).mean():.0%}")
        print(e, r)
