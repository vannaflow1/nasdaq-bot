import sys, pathlib, itertools, json; ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT), str(ROOT / "research/volta6/speed"), str(ROOT / "research/volta6/viewer_trend")]
import numpy as np, pandas as pd; from numba import njit, prange
import fast as F; from payout import engine as PE; from volta6 import registry as G
x = F.V.run("NQ", F.b, F.f, F.V.signals(F.f), trail=0, delay=1); T = F.pack(pd.DataFrame({"signal": x.signal, "side": x.side, "stop": x.stop, "exit": x.day + pd.Timedelta(minutes=955)}), 1)
@njit(parallel=True, cache=False)
def simS(T, idx, U, S, qe, qf, fee, dll):
    """MFFU Builder 50K, account by account. S = evaluation bet, evaluation bet when under water, funded bet low (room under 1,500), funded bet before the first payout, funded bet afterwards or above the buffer, funded target R, day cap $."""
    e1, e2, f0, f1, f2, tf, cap = S; J, HZ = idx.shape; out = np.zeros((J, 7))
    for j in prange(J):
        cash = 0.0; low = 0.0; acc = pas = paid = 0; fw = 0; funded = False; need = True; bal = pk = best = cyc = 0.0; c = nd = 0
        for k in range(HZ):
            if need: cash -= fee; acc += 1; need = False; funded = False; bal = pk = best = cyc = 0.0; c = nd = 0
            low = min(low, cash); fl = min(pk - 2000.0, 100.0); side = 0 if U[j, k] < (qf if funded else qe) else 1; x = 0.0; dead = False; traded = False
            if funded:
                want = cap; tg = tf; R = f0 if bal - fl < 1500 else (f2 if (c > 0 or bal >= 2100) else f1)
                if c == 0: want = min(want, max(2600.0 - bal, 50.0))
            else: want = 3000.0 - bal; tg = 5.0; R = e2 if bal < -1 else e1
            for a in range(T.shape[2]):
                D, r, lo, pe = T[side, idx[j, k], a, 0], T[side, idx[j, k], a, 1], T[side, idx[j, k], a, 2], T[side, idx[j, k], a, 3]
                if D <= 0 or x >= want - 1e-9: continue
                q = np.floor(min(40.0, R / (2 * (D + 2.0))))
                if dll > 0: q = min(q, np.floor(max(dll + min(x, 0.0), 0.0) / (2 * (D + 2.0))))
                if q <= 0: continue
                traded = True; lim = min(tg * D, (want - x) / (2 * q) + 2.0)
                if pe >= lim + .25: r = lim
                if bal + x + 2 * q * (min(lo, r) - 2.0) <= fl: dead = True; break
                x += 2 * q * (r - 2.0)
            if dead: need = True; continue
            bal += x; cyc += x; best = max(best, x); pk = max(pk, bal); nd += traded
            if not funded:
                if bal >= 3000 - 1e-6: pas += 1; funded = True; bal = pk = best = cyc = 0.0; c = nd = 0
            elif bal - 2100 >= 500 - 1e-6 and cyc >= 500 and best <= .5 * cyc + 1e-6 and nd >= 2:
                w = min(2000.0, bal - 2100); bal -= w; cash += .8 * .95 * w; paid += 1; c += 1; cyc = best = 0.0; nd = 0
                if fw == 0: fw = k + 1
                if c >= 5: need = True
        out[j, 0] = fw if fw > 0 else 999; out[j, 1] = cash; out[j, 2] = acc; out[j, 3] = pas; out[j, 4] = paid; out[j, 5] = low
    return out
BASE = (1000., 1000., 1000., 1000., 1000., 1.5, 1300.)
def play(S, share, pool, n, seed, hz=252, fee=107.): y = PE.journeys(pool, n, seed)[:, :hz]; U = np.random.default_rng(seed + 1).random(y.shape); return simS(T, y, U, S, F.mix(T, 5, share, pool), F.mix(T, S[5], share, pool), fee, 1000.)
