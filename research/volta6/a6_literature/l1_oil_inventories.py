from common import *
from pandas.tseries.holiday import USFederalHolidayCalendar
g = data.days("CL"); b = data.bars("CL"); d = pd.DatetimeIndex(g["dates"]); o, c, v = g["o"], g["c"], g["v"]
hol = pd.DatetimeIndex(USFederalHolidayCalendar().holidays("2016-12-01", "2020-01-05"))
shift = [(x - pd.Timedelta(days=x.dayofweek)) for x in hol if x.dayofweek <= 2] + [pd.Timestamp("2018-12-03")]      # a holiday Mon-Wed (or the 5 Dec 2018 mourning day) moves the release off Wednesday 10:30
wed = d.dayofweek == 2; rel = wed & ~(d - pd.to_timedelta(d.dayofweek, unit="D")).isin(shift)
jump = v[:, 60] / np.maximum(v[:, 50:60].mean(1), 1); print("Wednesdays", wed.sum(), "release days", rel.sum(), "median 10:30 volume jump: release", np.median(jump[rel]).round(1), "other Wed", np.round(jump[wed & ~rel], 1), "release days with jump < 3:", (jump[rel] < 3).sum(), "other days", np.median(jump[~wed]).round(1))
r3 = c[:, 89] / o[:, 60] - 1; r13 = c[:, 389] / o[:, 360] - 1
q = ols(r3[rel], r13[rel]); q["sign_trade_bp"] = float(np.nanmean(np.sign(r3[rel]) * r13[rel]) * 1e4); q["slope_nonEIA"] = ols(r3[~wed], r13[~wed])["slope"]; q["t_nonEIA"] = ols(r3[~wed], r13[~wed])["t"]; q["mean_abs_r3_bp"] = float(np.abs(r3[rel]).mean() * 1e4); q["mean_abs_r13_bp"] = float(np.abs(r13[rel]).mean() * 1e4); book("L1", "raw_r3_r13", q)


def T(k, h, m): return pd.DataFrame({"signal": at(d[k], h, m), "side": np.sign(r3[k]), "stop": 0.012 * c[k, 89], "target": np.inf, "exit": at(d[k], 15, 59)})
strat("L1", "rep_last30", "CL", b, T(rel, 15, 29)); strat("L1", "placebo_nonEIA_last30", "CL", b, T(~wed, 15, 29)); strat("L1", "trade_from11", "CL", b, T(rel, 11, 0))
a = pd.Series(np.abs(r3)).where(rel); med = pd.Series(np.nan, index=range(len(d))); i = np.flatnonzero(rel)
for k in range(10, len(i)): med[i[k]] = a.iloc[i[max(0, k - 26):k]].median()                                    # median reaction of the last 26 releases, at least 10
strat("L1", "trade_from11_big", "CL", b, T(rel & (np.abs(r3) > med.to_numpy()), 11, 0))
