"""Why does an edge of +0.2R bring nothing in the payout engine? All plans, half and full edge, first trade or both trades, and what ends the accounts. Only 2017-2019 days."""
import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
import copy, itertools, json, numpy as np, pandas as pd
from volta6 import data
from payout import engine as E, score as SC, strategies as S
b = data.bars("NQ"); g = data.days("NQ"); ses = np.array([str(x.date()) for x in g["dates"]]); pos = {s: i for i, s in enumerate(ses)}; pool = np.arange(14, len(ses)); news = S.news_days(ses); K = pd.read_pickle("/tmp/viewer_trades.pkl")
def table(x):
    k = 28128 / x.price; d = pd.DataFrame({"i": x.day.dt.strftime("%Y-%m-%d").map(pos), "d": x.stop * k, "r": x.points * k, "lo": x.mae * x.stop * k, "pk": (x.mfe * x.stop * k).clip(lower=0), "leg": x.groupby("day").cumcount()}); out = []
    for q in (0, 1):
        t = np.zeros((len(ses), 6)); t[:, 0] = E.NO_TRADE; z = d[(d.leg == q) & d.i.notna()]; lo = np.minimum(np.minimum(z.lo, z.r), 0); t[z.i.astype(int)] = np.stack([z.d, z.r, lo, z.pk, z.pk - np.minimum(z.lo, z.r), np.full(len(z), 2.0)], 1); out.append(t)
    return out
T = {n: table(K[n]) for n in ("base", "notrail")}; days_traded = (T["base"][0][pool, 0] < 1e8); gap = np.diff(np.flatnonzero(days_traded)); print("sessions", len(pool), "with a trade", days_traded.sum(), "pauses of 5+ sessions a year", round((gap > 5).sum() / (len(pool) / 252), 1))
R = {50: ((100, 150, 200, 300, 400, 500, 750), (100, 150, 200, 300, 400, 500, 750)), 25: ((50, 75, 100, 150, 200, 250, 400), (50, 75, 100, 150, 200, 250, 400))}; x = E.journeys(pool, 1500, 1); y = E.journeys(pool, 6000, 77); rows = []
for name, legs, (pid, P0), alive in itertools.product(T, (1, 2), E.plans().items(), (False, True)):
    P = copy.deepcopy(P0)
    if alive: P["idle_sessions"] = 0
    a, c = R[25 if "25k" in pid else 50]; L = lambda sh: [E.keep_edge(t, pool, sh) for t in T[name][:legs]]; h = L(.5)
    M = SC.smooth(np.array([[E.play(P, h, [u] * legs, h, [v] * legs, x, news)[:, 2].mean() for v in c] for u in a])); i, j = np.unravel_index(M.argmax(), M.shape); o = {s: E.play(P, L(s), [a[i]] * legs, L(s), [c[j]] * legs, y, news) for s in (0., .5, 1.)}; assert E.books(o[.5]) < .01; r = E.report(o[.5]); f = E.report(o[1.])
    rows.append(dict(strategy=name, trades="first" if legs == 1 else "both", plan=pid, idle_rule="off" if alive else "on", eval=a[i], funded=c[j], none=int(o[0.][:, 2].mean()), half=r["net_12m"], full=f["net_12m"], half_middle=r["year_middle"], full_middle=f["year_middle"], profit_year_half=r["p_profit_year"], profit_year_full=f["p_profit_year"], pass_rate=r["pass_rate"], funded_paid=r["funded_paid_rate"], idle_closed=r["closed_idle_year"], accounts=r["accounts_year"], payouts=r["payouts_year"], payouts_full=f["payouts_year"], cushion=r["cushion_needed"]))
D = pd.DataFrame(rows); D.to_csv("/tmp/prop.csv", index=False); pd.set_option("display.width", 250, "display.max_columns", 30); print(D.sort_values("half", ascending=False).head(24).to_string(index=False)); print(D[(D.plan == "mffu_builder_50k")].to_string(index=False))
