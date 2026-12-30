"""What must a strategy look like to be fast? Invented strategies with a known edge, real account rules. 18.9 points stop = $20 risk a micro incl. cost is irrelevant: risk is in dollars."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import copy, itertools, numpy as np, pandas as pd
from payout import engine as E
P = E.plans(); P["builder_active"] = {**copy.deepcopy(P["mffu_builder_50k"]), "idle_sessions": 0}; g = np.random.default_rng(0); D = 6000
def strat(per_day, target, edge):
    w = (1 + edge) / (1 + target); out = []
    for k in range(int(np.ceil(per_day))):
        on = g.random(D) < min(1, per_day - k); r = np.where(g.random(D) < w, target, -1.0); t = np.zeros((D, 6)); t[:, 0] = np.where(on, 8.0, E.NO_TRADE); t[:, 1] = r * 8; t[:, 2] = np.where(r > 0, -4, -8); t[:, 3] = np.where(r > 0, target * 8, 2); t[:, 4] = np.where(r > 0, 6, 10); out.append(t)
    return out
rows = []
for n, tg, e in itertools.product((1, 2, 4), (1, 2, 4), (0, .1, .2, .3)):
    L = strat(n, tg, e); best = None
    for plan in ("builder_active", "lucid_pro_25k", "lucid_pro_50k", "lucid_flex_25k", "lucid_flex_50k", "lucid_daily_50k"):
        big = "50k" in plan or plan == "builder_active"; y = g.integers(0, D, (2500, 252)); news = g.random(D) < .2
        for a, c in itertools.product((100, 200, 300, 500) if big else (50, 100, 150, 250), repeat=2):
            o = E.play(P[plan], L, [a] * len(L), L, [c] * len(L), y, news); f = np.where(o[:, 6] > 0, o[:, 6], 999); q = ((f <= 42).mean(), (f <= 21).mean(), np.median(f), o[:, 0].mean(), plan, a, c)
            if best is None or q[0] > best[0]: best = q
    rows.append(dict(trades_a_day=n, target_R=tg, edge_R=e, paid_1m=round(best[1], 2), paid_2m=round(best[0], 2), first=best[2], net_3m=round(best[3]), plan=best[4], risk=(best[5], best[6])))
print(pd.DataFrame(rows).to_string(index=False))
