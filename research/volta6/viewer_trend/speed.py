"""Speed first (owner, 30 Dec 2026): how fast is an evaluation passed and the first payout there? Account settings only, signals frozen. 2017-2019 days.
Settings are chosen on one half of the days (20-day blocks) and judged on the other, both ways. Day counts are trading sessions: 21 = a month."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import numpy as np, pandas as pd
from two_accounts import T, P, HALF, news
from payout import engine as E
MIX = {"candle": ("candle",), "video": ("viewer",), "both": ("candle", "viewer")}; PL = ["lucid_flex_25k", "lucid_pro_25k", "lucid_daily_25k", "lucid_flex_50k", "lucid_pro_50k", "lucid_daily_50k", "mffu_builder_50k", "builder_active"]
RE = lambda p: (100, 200, 300, 400, 500) if "25k" in p else (200, 400, 600, 800, 1000); RF = lambda p: (75, 150, 250, 350, 500) if "25k" in p else (150, 300, 500, 700, 1000)
def play(mix, plan, a, c, pool, sh, idx): L = [[E.keep_edge(T[s][k], pool, sh) for s in MIX[mix]] for k in (0, 1)]; n = len(MIX[mix]); return E.play(P[plan], L[0], [a] * n, L[1], [c] * n, idx, news)
def look(mix, plan, a, c, pool, sh, seed, n=3000):
    y = E.journeys(pool, n, seed); o = play(mix, plan, a, c, pool, sh, y); m = play(mix, plan, a, c, pool, sh, y[:, :21]); f = o[:, 6]; f = np.where(f > 0, f, 999)
    return dict(passed_1m=(m[:, 8] > 0).mean(), paid_1m=(f <= 21).mean(), paid_2m=(f <= 42).mean(), paid_3m=(f <= 63).mean(), first=np.median(f), net_3m=o[:, 0].mean(), net_12m=o[:, 2].mean(), bad_3m=np.quantile(o[:, 0], .1), pay_12m=o[:, 5].mean(), evals_12m=o[:, 7].mean(), rate=o[:, 8].sum() / o[:, 7].sum(), low=np.quantile(o[:, 9], .1)), f
def pick(mix, plan, pool, goal):
    z = {}
    for a in RE(plan):
        for c in RF(plan): q, _ = look(mix, plan, a, c, pool, .5, 5, 800); z[a, c] = q["paid_2m"] if goal == "speed" else q["net_3m"]
    A, C = RE(plan), RF(plan); M = np.array([[z[a, c] for c in C] for a in A]); from payout import score as SC; M = SC.smooth(M); i, j = np.unravel_index(M.argmax(), M.shape); return A[i], C[j]
if __name__ == "__main__":
    rows = []
    for goal in ("speed", "money"):
        for plan in PL:
            for mix in MIX:
                ch = [pick(mix, plan, HALF[h], goal) for h in (0, 1)]; r = {}
                for sh, tag in ((.5, ""), (1., "_full"), (0., "_none")):
                    q = pd.DataFrame([look(mix, plan, *ch[h], HALF[1 - h], sh, 13)[0] for h in (0, 1)]).mean(); r.update({k + tag: round(float(v), 2 if v < 1.01 and k not in ("net_3m", "net_12m") else 0) for k, v in q.items() if not tag or k in ("passed_1m", "paid_1m", "paid_2m", "paid_3m", "net_3m", "net_12m", "rate")})
                rows.append(dict(goal=goal, plan=plan, mix=mix, risk=ch, **r))
        print(goal, "done", flush=True)
    D = pd.DataFrame(rows); D.to_pickle("/tmp/speed.pkl"); pd.set_option("display.width", 260, "display.max_columns", 40, "display.max_colwidth", 32)
    c = ["plan", "mix", "risk", "passed_1m", "rate", "paid_1m", "paid_2m", "paid_3m", "first", "net_3m", "bad_3m", "net_12m", "evals_12m", "low", "paid_2m_full", "net_3m_full", "net_12m_full", "paid_2m_none", "net_3m_none"]
    for goal in ("speed", "money"): print("\n", goal); print(D[D.goal == goal].sort_values("paid_2m" if goal == "speed" else "net_3m", ascending=False)[c].to_string(index=False))
