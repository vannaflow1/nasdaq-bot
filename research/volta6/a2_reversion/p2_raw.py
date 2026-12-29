"""The 26 registered raw looks. fade_bp = return of a trade against the dislocation, before costs."""
from lib import *
from p2_raw_tools import rec, yrs
def zlook(h, v, x, cost):
    b, tb = slope(x.z.to_numpy(), x.fwd.to_numpy()); y = x[x.z.abs() >= 1]; f = -np.sign(y.z) * y.fwd
    rec(h, v, dict(n=len(x), slope_bp_per_z=b, t_slope=tb, n_z1=len(y), fade_bp=f.mean(), t_fade=t(f), cost_bp=cost, t_fade_net=t(f - cost), t_widen_net=t(-f - cost), z_neg_fade=f[y.z < 0].mean(), z_pos_fade=f[y.z > 0].mean(), years=yrs(y.date, f)))
for A, B in (("RTY", "ES"), ("RTY", "NQ"), ("YM", "ES")):
    for T in (60, 120): x = pair(A, B, T); zlook("A2-H1", f"raw_{A}_{B}_{T}", x, x.cost.mean())
for m in ("NQ", "RTY", "GC", "CL"):
    for s in SESS:
        for k in (4, 6):
            x = fast(m, s, k).dropna(subset=["f30"]); e = x.f30 - x.f30.mean(); g = e.groupby(x.date).sum(); se = np.sqrt((g ** 2).sum()) / len(x); q = x.move_bp
            rec("A2-H2", f"raw_{m}_{s}_k{k}", dict(n=len(x), days=x.date.nunique(), move_bp=q.median(), fade_bp=x.f30.mean(), t_fade=x.f30.mean() / se, cost_bp=data.COST[m], t_net=(x.f30.mean() - data.COST[m]) / se, f5=x.f5.mean(), f15=x.f15.mean(), f60=x.f60.mean(), after_fall=x.f30[x.dir < 0].mean(), after_rise=x.f30[x.dir > 0].mean(), years=yrs(x.date, x.f30)))
for m in ("RTY", "ES", "CL", "ZN"): zlook("A2-H3", f"raw_{m}_asia", asia(m), data.COST[m])
print("tried", G.tried(ME))
