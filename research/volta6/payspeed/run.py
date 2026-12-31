import sys, pathlib; ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT), str(ROOT / "research/volta6/speed"), str(ROOT / "research/volta6/viewer_trend"), str(ROOT / "research/volta6/phase2")]
import numpy as np, pandas as pd; from numba import njit, prange
import size as Z; F = Z.F; PE = Z.PE; T = Z.T; from volta6 import registry as G
N = ("direct", "fee", "tgt", "ec", "emind", "dll", "mmax", "buf", "cap1", "cap2", "split", "goal1", "goal2", "fc", "fmind", "trail", "ebet", "fbet", "ftgt", "daycap", "pipe")
def plan(**k): z = dict(direct=0, fee=107, tgt=3000, ec=99, emind=1, dll=1000, mmax=40, buf=2100, cap1=2000, cap2=2000, split=.8, goal1=500, goal2=500, fc=.5, fmind=2, trail=0, ebet=1000, fbet=1000, ftgt=1.5, daycap=1300, pipe=0); z.update(k); return np.array([float(z[n]) for n in N])
@njit(cache=False)
def day(s, fund, p, tr):
    """One session of one account. s = bal, peak, best, cycle, payouts, traded days. Returns event (0 none, 1 dead, 2 passed, 3 paid) and the payout before the split."""
    direct, fee, tgt, ec, emind, dll, mmax, buf, cap1, cap2, split, goal1, goal2, fc, fmind, trail, ebet, fbet, ftgt, daycap, pipe = p
    bal, pk = s[0], s[1]; fl = min(pk - 2000.0, 100.0); x = 0.0; traded = False; R = fbet if fund else ebet; tg = ftgt if fund else 5.0; want = daycap if fund else min(max(tgt - bal, 50.0), ec * tgt)
    if fund and s[4] == 0 and buf > 0: want = min(want, max(buf + 500.0 - bal, 50.0))
    for a in range(tr.shape[0]):
        D, r, lo, pe = tr[a, 0], tr[a, 1], tr[a, 2], tr[a, 3]
        if D <= 0 or x >= want - 1e-9: continue
        q = np.floor(min(mmax, R / (2 * (D + 2.0))))
        if dll > 0: q = min(q, np.floor(max(dll + min(x, 0.0), 0.0) / (2 * (D + 2.0))))
        if q <= 0: continue
        traded = True; lim = min(tg * D, (want - x) / (2 * q) + 2.0); top = min(pe, lim)
        if pe >= lim + .25: r = lim
        if bal + x + 2 * q * (min(lo, r) - 2.0) <= fl: return 1, 0.0
        if fund and trail > 0:
            pk = max(pk, bal + x + 2 * q * max(top, 0.0)); fl = max(fl, min(pk - 2000.0, 100.0))
            if bal + x + 2 * q * (r - 2.0) <= fl: return 1, 0.0
        x += 2 * q * (r - 2.0)
    s[0] = bal + x; s[3] += x; s[2] = max(s[2], x); s[1] = max(pk, s[0]); s[5] += traded
    if not fund: return (2, 0.0) if s[0] >= tgt - 1e-6 and s[2] <= ec * s[0] + 1e-6 and s[5] >= emind else (0, 0.0)
    if s[0] - max(buf, 100.0) >= 500 - 1e-6 and s[3] >= (goal1 if s[4] == 0 else goal2) - 1e-6 and s[2] <= fc * s[3] + 1e-6 and s[5] >= fmind:
        w = min(cap1 if s[4] == 0 else cap2, s[0] - max(buf, 100.0)); s[0] -= w; s[4] += 1; s[2] = s[3] = s[5] = 0.0; return 3, w
    return 0, 0.0
@njit(parallel=True, cache=False)
def play(T, idx, U, PL, Q):
    """All plans in PL run side by side on the same trades. Out: first payout session, cash, evaluations, payouts, lowest cash, fees until the first payout, first payout received, first pass."""
    J, H = idx.shape; n = len(PL); out = np.zeros((J, 8))
    for j in prange(J):
        cash = low = spent = fpay = 0.0; acc = paid = 0; fw = fp = 0; E = np.zeros((n, 6)); Fu = np.zeros((n, 6)); he = np.zeros(n); hf = np.zeros(n); w = np.zeros(n)
        for k in range(H):
            for i in range(n):
                p = PL[i]
                if hf[i] == 0 and w[i] > 0: hf[i] = 1; w[i] -= 1; Fu[i] = 0.0
                if p[0] > 0:
                    if hf[i] == 0: hf[i] = 1; Fu[i] = 0.0; cash -= p[1]; acc += 1; spent += p[1] if fw == 0 else 0.0
                elif he[i] == 0 and w[i] == 0 and (hf[i] == 0 or p[20] > 0): he[i] = 1; E[i] = 0.0; cash -= p[1]; acc += 1; spent += p[1] if fw == 0 else 0.0
            low = min(low, cash)
            for i in range(n):
                p = PL[i]
                if hf[i] > 0:
                    e, v = day(Fu[i], True, p, T[0 if U[j, k] < Q[i, 1] else 1, idx[j, k]])
                    if e == 1: hf[i] = 0
                    if e == 3:
                        cash += p[10] * .95 * v; paid += 1
                        if fw == 0: fw = k + 1; fpay = p[10] * v
                        if Fu[i, 4] >= 5: hf[i] = 0
                if he[i] > 0:
                    e, v = day(E[i], False, p, T[0 if U[j, k] < Q[i, 0] else 1, idx[j, k]])
                    if e == 1: he[i] = 0
                    if e == 2:
                        he[i] = 0; w[i] += 1
                        if fp == 0: fp = k + 1
        out[j] = np.array([fw or 999, cash, acc, paid, low, spent, fpay, fp or 999], dtype=np.float64)
    return out
B = dict(); L = dict(fee=127, dll=0, cap1=2000, cap2=2500, split=.9, fc=.4, daycap=1000); D = dict(direct=1, fee=515, dll=1200, buf=0, split=.9, goal1=3000, goal2=2500, fc=.2, fmind=5, daycap=600, ftgt=1.5)
PLANS = {"builder (today's plan)": [B], "builder_750": [dict(fbet=750)], "builder_pipeline": [dict(pipe=1)], "lucidpro": [L], "lucidpro_1900": [dict(L, ebet=1900)], "direct_500": [dict(D, fbet=500)], "direct_1000": [dict(D, fbet=1000)], "builder_lucid": [B, L], "builder_lucid_pipeline": [dict(pipe=1), dict(L, pipe=1)], "rapid": [dict(fee=125, dll=0, ec=.5, emind=2, trail=1, fc=1, fmind=1, split=.9, cap1=1e9, cap2=1e9, goal1=1, goal2=1)]}
def go(nm, sh, h, n=20000, seed=91, hz=252):
    pool = F.HALF[h]; y = PE.journeys(pool, n, seed)[:, :hz]; U = np.random.default_rng(seed + 1).random(y.shape); PL = np.array([plan(**k) for k in PLANS[nm]]); Q = np.array([[F.mix(T, 5, sh, pool), F.mix(T, p[18], sh, pool)] for p in PL]); return play(T, y, U, PL, Q)
if __name__ == "__main__":
    for sh in (1., .3): a = Z.play(Z.BASE, sh, F.HALF[0], 20000, 91); b = go("builder (today's plan)", sh, 0); print("CHECK old simulator", a[:, [0, 1, 2, 4]].mean(0).round(3), "new", b[:, [0, 1, 2, 3]].mean(0).round(3))
    R = {}
    for nm in PLANS:
        for lab, sh in (("+0.25R", 1.), ("+0.075R", .3), ("none", 0.)):
            P = [go(nm, sh, h) for h in (0, 1)]; o = np.concatenate(P); f = o[:, 0]
            R[nm, lab] = dict(d21=(f <= 21).mean(), d42=(f <= 42).mean(), d63=(f <= 63).mean(), midday=np.median(f), halves=[round(float((p[:, 0] <= 42).mean()), 3) for p in P], pass21=(o[:, 7] <= 21).mean(), first=np.median(o[f < 999, 6]), spent_mid=np.median(o[:, 5]), spent90=np.quantile(o[:, 5], .9), year=o[:, 1].mean(), mid=np.median(o[:, 1]), bad=np.quantile(o[:, 1], .1), hole90=np.quantile(-o[:, 4], .9), evals=o[:, 2].mean(), payouts=o[:, 3].mean())
    X = pd.DataFrame(R).T; pd.set_option("display.width", 250, "display.max_columns", 30); print(X.apply(lambda c: c.map(lambda v: v if isinstance(v, list) else round(float(v), 2 if c.name in ("d21", "d42", "d63", "pass21") else 0))).to_string())
    base = "builder (today's plan)"
    for nm in PLANS:
        if nm == base: continue
        ok = all(R[nm, e]["halves"][h] > R[base, e]["halves"][h] for e in ("+0.25R", "+0.075R") for h in (0, 1)) and R[nm, "+0.075R"]["year"] > 0; print(nm, "FASTER" if ok else "not faster"); G.allowed("m_payspeed", "PS-1", nm); G.result("m_payspeed", "PS-1", nm, {"faster": bool(ok), **{e: {k: (v if isinstance(v, list) else round(float(v), 3)) for k, v in R[nm, e].items()} for e in ("+0.25R", "+0.075R", "none")}})
