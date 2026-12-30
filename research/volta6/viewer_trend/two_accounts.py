"""Run both strategies: which account, which risk, together or apart? Account settings only, no signal is changed. 2017-2019 days.
Fair check: settings are chosen on one half of the days (20-day blocks, every second one) and judged on the other half, then the other way round."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import copy, json, numpy as np, pandas as pd
import prop as PR                                                 # the tables of the viewer trend, same calendar
from volta6 import data
from payout import engine as E, score as SC, strategies as S
g = PR.g; ses, news = PR.ses, PR.news; bars = (g["o"], g["h"], g["l"], g["c"], g["v"], g["prev_close"], ses)
T = {"candle": (S.opening_candle(bars, 1, 5), S.opening_candle(bars, 1, 3)), "viewer": (PR.T["notrail"][0],) * 2}; P = E.plans(); P["builder_active"] = {**copy.deepcopy(P["mffu_builder_50k"]), "idle_sessions": 0}
ID = np.arange(120, len(ses)); blk = (ID // 20) % 2; HALF = [ID[blk == 0], ID[blk == 1]]; R = PR.R[50]
def cash(st, plan, a, c, pool, sh, idx): return E.play(P[plan], [E.keep_edge(T[st][0], pool, sh)], [a], [E.keep_edge(T[st][1], pool, sh)], [c], idx, news)
def choose(st, plan, pool, n=1200):
    x = E.journeys(pool, n, 3); M = SC.smooth(np.array([[cash(st, plan, a, c, pool, .5, x)[:, 2].mean() for c in R[1]] for a in R[0]])); i, j = np.unravel_index(M.argmax(), M.shape); return R[0][i], R[1][j]
SET = {"candle in Builder": [("candle", "mffu_builder_50k")], "viewer in Lucid Flex": [("viewer", "lucid_flex_50k")], "viewer in Lucid Pro": [("viewer", "lucid_pro_50k")], "viewer in Builder, kept active": [("viewer", "builder_active")], "candle Builder + viewer Flex": [("candle", "mffu_builder_50k"), ("viewer", "lucid_flex_50k")], "candle Builder + viewer Pro": [("candle", "mffu_builder_50k"), ("viewer", "lucid_pro_50k")], "candle Builder + candle Flex": [("candle", "mffu_builder_50k"), ("candle", "lucid_flex_50k")]}
if __name__ == "__main__":
    for st in T: t = T[st][0][ID]; k = t[:, 0] < 1e8; r = (t[k, 1] - t[k, 5]) / (t[k, 0] + t[k, 5]); print(st, "trades", k.sum(), "net R", round(r.mean(), 3), "t", round(r.mean() / r.std() * k.sum() ** .5, 2))
    a, b = (np.where(T[s][0][ID, 0] < 1e8, T[s][0][ID, 1] / T[s][0][ID, 0], 0) for s in T); print("daily R correlation", round(np.corrcoef(a, b)[0, 1], 2)); rows = []
    for name, acc in SET.items():
        tot = {.5: [], 1.: [], 0.: []}; low = []; pick = []; n_acc = []; early = []
        for h in (0, 1):
            y = E.journeys(HALF[1 - h], 4000, 9); ch = [choose(s, p, HALF[h]) for s, p in acc]; pick.append(ch)
            for sh in tot:
                o = [cash(s, p, *c, HALF[1 - h], sh, y) for (s, p), c in zip(acc, ch)]; tot[sh].append(sum(q[:, 2] for q in o))
                if sh == .5: low.append(sum(q[:, 9] for q in o)); n_acc.append(sum(q[:, 7] for q in o)); early.append(sum(q[:, 5] for q in o))
        h5, f1, n0 = (np.concatenate(tot[k]) for k in (.5, 1., 0.)); rows.append(dict(set=name, half=round(h5.mean()), full=round(f1.mean()), none=round(n0.mean()), middle=round(np.median(h5)), win_year=round((h5 > 0).mean(), 2), win_year_full=round((f1 > 0).mean(), 2), bad10=round(np.quantile(h5, .1)), cushion=round(-np.quantile(np.concatenate(low), .1)), evals=round(np.concatenate(n_acc).mean(), 1), paid=round((np.concatenate(early) > 0).mean(), 2), chosen=pick, halves=[round(x.mean()) for x in tot[.5]]))
        print(rows[-1], flush=True)
