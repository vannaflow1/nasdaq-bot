from size import *
import time
AX = ((600., 800., 1000.), (500., 750., 1000.), (250., 500., 750., 1000.), (500., 750., 1000.), (250., 500., 750., 1000.), (1.5, 2., 3., 5.), (900., 1300., 2000., 1e6)); SET = list(itertools.product(*AX)); SH = (1., .3); t0 = time.time(); CH = []
for h in (0, 1):
    pool = F.HALF[h]; y = PE.journeys(pool, 700, 5); U = np.random.default_rng(6).random(y.shape); M = {(s, tg): F.mix(T, tg, s, pool) for s in SH for tg in (1.5, 2., 3., 5.)}
    A = np.array([np.mean([simS(T, y, U, S, M[s, 5.], M[s, S[5]], 107., 1000.)[:, 1].mean() for s in SH]) for S in SET]).reshape([len(a) for a in AX]); P = np.pad(A, 1, constant_values=np.nan); n = [P[(slice(1, -1),) * 7]]
    for d in range(7):
        for k in (0, 2): n.append(P[tuple(slice(k, P.shape[i] - 2 + k) if i == d else slice(1, -1) for i in range(7))])
    sm = np.nanmean(np.array(n), 0); best = SET[int(np.argmax(sm))]; CH.append(best); top = [SET[i] for i in np.argsort(-sm.ravel())[:8]]; print("half", h, "chosen", best, "raw", round(A.ravel()[np.argmax(sm)]), "baseline raw", round(A[AX[0].index(1000.), 2, 3, 2, 3, 0, 1]), "next", top[1:4], round(time.time() - t0), "s")
def line(o): return dict(avg=round(o[:, 1].mean()), mid=round(np.median(o[:, 1])), bad=round(np.quantile(o[:, 1], .1)), plus=round((o[:, 1] > 0).mean(), 2), paid42=round((o[:, 0] <= 42).mean(), 2), paid63=round((o[:, 0] <= 63).mean(), 2), evals=round(o[:, 2].mean(), 1), payouts=round(o[:, 4].mean(), 1), hole90=round(np.quantile(-o[:, 5], .9)))
R = {}
for nm, sh in (("+0.25R", 1.), ("+0.075R", .3), ("no edge", 0.)):
    for lab in ("baseline", "state"):
        parts = [play(BASE if lab == "baseline" else CH[h], sh, F.HALF[1 - h], 12000, 91) for h in (0, 1)]; R[nm, lab] = line(np.concatenate(parts)); R[nm, lab]["halves"] = [round(p[:, 1].mean()) for p in parts]; print(nm, lab, R[nm, lab])
f = {lab: {nm: round(np.mean([play(BASE if lab == "baseline" else CH[h], sh, F.HALF[1 - h], 12000, 91, fee=153.)[:, 1].mean() for h in (0, 1)])) for nm, sh in (("+0.25R", 1.), ("+0.075R", .3))} for lab in ("baseline", "state")}; print("fee 153", f)
a, b_ = R["+0.25R", "state"], R["+0.25R", "baseline"]; c, d_ = R["+0.075R", "state"], R["+0.075R", "baseline"]
ok = {"higher +0.25R": a["avg"] > b_["avg"], "higher +0.075R": c["avg"] > d_["avg"], "both halves": all(p > q for p, q in zip(a["halves"], b_["halves"])), "bad year": a["bad"] >= b_["bad"] - 300 and c["bad"] >= d_["bad"] - 300, "fee 153": all(f["state"][k] > f["baseline"][k] for k in f["state"])}; print(ok, "BETTER" if all(ok.values()) else "NOT BETTER")
G.allowed("m_phase2", "P2-SIZE", "state_sizing"); G.result("m_phase2", "P2-SIZE", "state_sizing", {"chosen": CH, "judged": {f"{k[0]} {k[1]}": v for k, v in R.items()}, "fee153": f, "checks": {k: bool(v) for k, v in ok.items()}}); G.verdict("m_phase2", "P2-SIZE", "PROMISING" if all(ok.values()) else "FAILED", "judged halves: " + str({k: bool(v) for k, v in ok.items()}))
json.dump([list(c) for c in CH], open("size_chosen.json", "w"))
