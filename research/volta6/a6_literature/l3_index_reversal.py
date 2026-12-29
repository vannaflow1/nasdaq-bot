from common import *
M = ("NQ", "RTY", "ES", "YM"); g = {k: data.days(k) for k in M}


def table(k, entry, out):
    """One row per day: overnight return (last regular minute to the 09:30 open) and open-to-exit return from minute `entry`'s open to minute `out`'s open."""
    x = g[k]; return pd.DataFrame({"co": x["o"][:, 0] / x["prev_close"] - 1, "oc": x["o"][:, out] / x["o"][:, entry] - 1}, index=x["dates"])


def cross(ms, entry, out):
    t = {k: table(k, entry, out) for k in ms}; co = pd.DataFrame({k: v.co for k, v in t.items()}); oc = pd.DataFrame({k: v.oc for k, v in t.items()}); k = co.notna().all(axis=1) & oc.notna().all(axis=1); co, oc = co[k], oc[k]
    w = -co.sub(co.mean(axis=1), axis=0); w = w.div(w.abs().sum(axis=1) / 2, axis=0); return co, w, (w * oc).sum(axis=1) * 1e4   # one unit long, one unit short, bp per unit


def look(v, ms, entry, out, big=False):
    co, w, r = cross(ms, entry, out); gap = (co.max(axis=1) - co.min(axis=1)) * 1e4
    if big: k = gap > gap.rolling(60, min_periods=20).median().shift(1); r, w, gap = r[k], w[k], gap[k]
    cost = (w.abs() * pd.Series({k: data.COST[k] for k in ms})).sum(axis=1); q = mean(r); q.update(net_bp=float((r - cost).mean()), cost_bp=float(cost.mean()), gap_bp=float(gap.median()), sd_bp=float(r.std()), sees_80pct_bp=float(2.49 * r.std() / np.sqrt(len(r))), by_year={int(y): round(float(z), 2) for y, z in r.groupby(r.index.year).mean().items()}, first=str(r.index.min().date()), last=str(r.index.max().date())); book("L3", v, q)


if __name__ == "__main__": look("raw_4idx", M, 1, 389); look("rep_atopen_4idx", M, 0, 389); look("pair_NQ_RTY", ("NQ", "RTY"), 1, 389); look("pair_to_1030", ("NQ", "RTY"), 1, 60); look("pair_big_gap", ("NQ", "RTY"), 1, 389, True)
