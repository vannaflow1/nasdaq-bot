"""Round 3: is it volatility, known the evening before, that makes index trend-following pay? Registered before the run, prompted by round 2 (2018 carried all four indices)."""
import warnings; warnings.filterwarnings("ignore")
from run import *
import statsmodels.api as sm
C = dict(costs="data.COST per round trip", sample_unit="day", test="t over days (White errors in the regression), one-sided", multiple_testing="prompted by round 2 on the same days, so t 3.5 for a pass", validation="2017-2019 only; same days as the prompt, so at best a candidate, never proof", forward_plan="one look on 2020-2021 only if it passes")
if not any(r["id"] == "R3-H1" for r in G._read(ME, "registrations")):
    G.register(ME, "R3-H1", mechanism="In turbulent markets makers quote less and funds that keep risk constant must trade with the move, so index trends run further than their own usual size, not only in points.",
      hypothesis="The published noise band pays more per day, measured in units of that day's forecast size, when VIX of the evening before is higher, also inside each year", instrument="ES YM RTY NQ averaged (frozen NQ rule only used for comparison, not changed)", dataset="volta6.data, VIX of the evening before", sample_period="2017-2019", entry="published noise band, one full minute later", exit="published", known_at_decision="VIX close of the day before, past ranges",
      baseline="the same rule on all days", variants=["slope_in_day_units", "slope_in_day_units_year_fixed", "only_VIX_above_its_past_year_median", "rest_of_days"], rejection="slope with year effects at or below 0 or t below 2; or filtered days no better than the rest", **C)
g = {m: data.days(m) for m in ("ES", "YM", "RTY", "NQ")}; D = []
vix = pd.read_csv("/home/claude/nasdaq-bot/knowledge/macro_daily.csv", usecols=["date", "vix"]); vix = vix[(vix.date.astype(str) < "2020-01-01")].dropna(); vd, vv = pd.DatetimeIndex(vix.date), vix.vix.to_numpy(float); med = vix.vix.rolling(252).median().to_numpy()
for m, x in g.items():
    q = band(x); n = (q.bp - data.COST[m]).groupby(q.day).sum(); r = pd.Series((x["h"].max(1) - x["l"].min(1)) / x["o"][:, 0] * 1e4, index=x["dates"]).rolling(14).mean().shift(1); s = pd.DataFrame({"bp": n.reindex(x["dates"][14:]).fillna(0), "rng": r}).dropna(); D.append(s.assign(u=s.bp / s.rng))
u = pd.concat([d.u for d in D], axis=1).mean(1).sort_index(); bp = pd.concat([d.bp for d in D], axis=1).mean(1).sort_index(); i = np.searchsorted(vd, u.index, side="left") - 1; lv = np.log(vv[i]); hi = vv[i] > med[i]
ONCE = not any(r["id"] == "R3-H1" for r in G._read(ME, "results"))
def keep(v, w):
    if ONCE: G.result(ME, "R3-H1", v, w)
def reg(X, v): r = sm.OLS(u.to_numpy(), X).fit(cov_type="HC1"); w = dict(n=len(u), slope=round(r.params[0], 4), t=round(r.tvalues[0], 2), mean_u=round(u.mean(), 4)); keep(v, w); print(v, w)
reg(np.c_[lv, np.ones(len(u))], "slope_in_day_units"); reg(np.c_[lv, *[(u.index.year == y).astype(float) for y in (2017, 2018, 2019)]], "slope_in_day_units_year_fixed")
for v, k in (("only_VIX_above_its_past_year_median", hi), ("rest_of_days", ~hi)):
    w = dict(n=int(k.sum()), net_bp=round(bp[k].mean(), 2), t_bp=round(t(bp[k]), 2), net_units=round(u[k].mean(), 4), t_units=round(t(u[k]), 2), by_year={int(y): [round(z.mean(), 2), len(z)] for y, z in bp[k].groupby(bp[k].index.year)}); keep(v, w); print(v, w)
# overlap of the pieces, net daily results
g1 = g["NQ"]; sd = np.sign(g1["c"][:, 4] - g1["o"][:, 0]); hi5, lo5, p5 = g1["h"][:, :5].max(1), g1["l"][:, :5].min(1), g1["o"][:, 5]; st = np.where(sd > 0, p5 - lo5, hi5 - p5); d1 = g1["dates"]    # paper version, every day; an overlap check, not a test
z = H.simulate(data.bars("NQ"), pd.DataFrame({"signal": d1 + pd.Timedelta(hours=9, minutes=34), "side": sd, "stop": st, "target": 5 * st, "exit": d1 + pd.Timedelta(hours=15, minutes=59)}), 1, 0.25); orb = pd.Series((z.R - 0.71 / z.stop_bp).to_numpy(), index=z.day)
P = pd.read_parquet("/home/claude/private/round2_days.parquet"); P = P.reindex(P.index.union(orb.index)); P["ORB_NQ"] = orb; Q = P[["ORB_NQ", "band_NQ", "band_ES", "band_YM", "band_RTY", "ES_1130_rerun"]]; Q = Q[(Q.index >= "2017-07-10") & (Q.index < "2019-01-01")].fillna(0); print(Q.corr().round(2).to_string()); print("losing days overlap", ((Q < 0).astype(int)).corr().round(2).to_string())
