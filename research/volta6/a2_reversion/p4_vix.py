"""Follow-up of the one cell with the expected sign (H4, VIX >= 20): does it hold in the sister settings? Registered as extensions before the run."""
from lib import *
from p2_raw_tools import rec, yrs
from p3_idio import idio, look
G.extend(ME, "A2-H4", ["resid30_day_vix20", "resid5_thin_vix20", "resid5_day_k6_vix20", "resid5_day_vix_below20"], "the VIX>=20 cell gave +2.9 bp gross, t 2.2: if it is pay for liquidity it must also show in the 30-minute residual, in thin hours, grow with the move, and be absent when VIX is low")
G.extend(ME, "A2-H2", ["raw_NQ_day_k4_vix20", "raw_RTY_day_k4_vix20"], "same condition on the plain fast move: is it the residual or simply high VIX that gives the reversal?")
m = pd.read_csv(os.path.join(ROOT, "knowledge/macro_daily.csv"), usecols=["date", "vix"]); m = m[m.date.astype(str) < "2020-01-01"].dropna(); d, v = pd.DatetimeIndex(m.date), m.vix.to_numpy(float)
hi = lambda x: v[np.searchsorted(d, x.date.to_numpy()) - 1] >= 20
look("resid30_day_vix20", (lambda x: x[hi(x)])(idio(30, "day", 60))); look("resid5_thin_vix20", (lambda x: x[hi(x)])(idio(5, "thin", 30))); look("resid5_day_k6_vix20", (lambda x: x[hi(x)])(idio(5, "day", 30, k=6)))
x = idio(5, "day", 30); look("resid5_day_vix_below20", x[~hi(x)]); y = x[hi(x)]; s = y.gross.groupby(y.date).sum(); print("VIX>=20 cell: best 5 days give", round(s.nlargest(5).sum(), 1), "of", round(s.sum(), 1), "bp")
for k in ("NQ", "RTY"):
    x = fast(k, "day", 4).dropna(subset=["f30"]); x = x[hi(x)]; e = x.f30 - x.f30.mean(); se = np.sqrt((e.groupby(x.date).sum() ** 2).sum()) / len(x)
    rec("A2-H2", f"raw_{k}_day_k4_vix20", dict(n=len(x), days=x.date.nunique(), move_bp=x.move_bp.median(), fade_bp=x.f30.mean(), t_fade=x.f30.mean() / se, cost_bp=data.COST[k], t_net=(x.f30.mean() - data.COST[k]) / se, sees=2.49 * se, f5=x.f5.mean(), f15=x.f15.mean(), f60=x.f60.mean(), after_fall=x.f30[x.dir < 0].mean(), after_rise=x.f30[x.dir > 0].mean(), years=yrs(x.date, x.f30)))
print("tried", G.tried(ME))
