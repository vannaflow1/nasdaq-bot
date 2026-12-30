from fast import *
import time
if __name__ == "__main__":
    import runpy; runpy.run_path("register.py"); TT = tables()
    # check against the audited engine: no goal, no cap, no target, one trade a day, no edge change
    T = TT["candle"].copy(); T[:, :, 1:] = 0; y = E.journeys(ID, 3000, 4); t6 = np.zeros((ND, 6)); q = T[0, :, 0]; on = q[:, 0] > 0; t6[:, 0] = np.where(on, q[:, 0], E.NO_TRADE); t6[:, 1:5] = np.c_[q[:, 1], np.minimum(q[:, 2], q[:, 1]), q[:, 3], np.maximum(q[:, 3] - q[:, 2], 0)]; t6[:, 5] = 2
    for pl in PLANS: o = E.play(P[pl], [t6], [400], [t6], [300], y); z = sim(T, y, np.zeros(y.shape), E.pack(P[pl]), 400., 300., INF, INF, INF, False, 1., 1., 0); print("check", pl, "accounts", o[:, 7].mean().round(2), z[:, 3].mean().round(2), "passes", o[:, 8].mean().round(3), z[:, 4].mean().round(3), "payouts", o[:, 5].mean().round(3), z[:, 5].mean().round(3))
    print("\nnet R per trade by target (real / coin-flipped side)")
    for n in TT:
        r = {t: raw(TT[n], t) for t in (1, 1.5, 2, 3, 5, INF)}; print(n, "trades a day", round(len(r[1][0]) / len(ID), 2), {("none" if t == INF else t): f"{x[0].mean():+.3f}/{x[1].mean():+.3f} win {(x[0] > 0).mean():.0%} t {x[0].mean() / x[0].std() * len(x[0]) ** .5:.1f}" for t, x in r.items()}); G.result("m_speed", "SP-H1", n + "_raw_targets", {str(t): round(float(x[0].mean()), 4) for t, x in r.items()})
    rows = []
    for n in TT:
        for pl in PLANS:
            u = .5 if "25k" in pl else 1.; RE = [u * z for z in (400, 600, 800, 1000)]; RF = [u * z for z in (200, 350, 500, 700, 1000)]; TG = (1.5, 2, 3, 5, INF); CAP = [u * z for z in (250, 400, 700, 1000, 1300)] + [INF]; SET = list(itertools.product(RE, RF, TG, TG, CAP, (False, True))); ch = []; t0 = time.time()
            for h in (0, 1):
                yy = E.journeys(HALF[h], 300, 5)[:, :42]; UU = np.random.default_rng(6).random(yy.shape); pk_ = E.pack(P[pl]); mx = {t: mix(TT[n], t, .5, HALF[h]) for t in TG}; sc = {s: (sim(TT[n], yy, UU, pk_, s[0], s[1], s[2], s[3], s[4], s[5], mx[s[2]], mx[s[3]], 0)[:, 1] <= 42).mean() for s in SET}
                sm = {}                                                    # average with the neighbours in every direction, so that no lucky single setting is taken
                for s in SET:
                    ax = (RE, RF, TG, TG, CAP); nb = [sc[s]]
                    for i, A in enumerate(ax):
                        w = A.index(s[i])
                        for q_ in (w - 1, w + 1):
                            if 0 <= q_ < len(A): nb.append(sc[s[:i] + (A[q_],) + s[i + 1:]])
                    sm[s] = np.mean(nb)
                ch.append(max(sm, key=sm.get))
            r = dict(strategy=n, plan=pl, chosen=ch)
            for sh, tag in ((.5, ""), (1., "_full"), (0., "_none")):
                o = np.concatenate([life(TT[n], pl, ch[h], sh, HALF[1 - h], 4000, 31) for h in (0, 1)]); r.update({"pass1m" + tag: (o[:, 0] <= 21).mean(), "paid1m" + tag: (o[:, 1] <= 21).mean(), "paid2m" + tag: (o[:, 1] <= 42).mean(), "paid3m" + tag: (o[:, 1] <= 63).mean(), "net3m" + tag: o[:, 2].mean(), "bad3m" + tag: np.quantile(o[:, 2], .1), "accounts3m" + tag: o[:, 3].mean()})
            rows.append(r); print(n, pl, round(time.time() - t0), "s", {k: (round(float(v), 2) if not isinstance(v, list) else v) for k, v in r.items() if k in ("chosen", "pass1m", "paid1m", "paid2m", "paid3m", "net3m", "bad3m", "accounts3m", "paid2m_full", "net3m_full", "paid2m_none", "net3m_none")}, flush=True)
    pd.DataFrame(rows).to_pickle("/tmp/fast.pkl")
