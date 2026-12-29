from common import *
def rep(v, day, yr): s = clus(v, day); s["years"] = {int(y): round(float(np.mean(v[yr == y])), 1) for y in np.unique(yr)}; return s
for m in SRC:
    g, b = blocks(m); s = np.sign(b.Fz); ab = ((b.Fz.abs() >= 1) & (s * b.rz <= .25)).to_numpy(); vac = ((b.rz.abs() >= 1) & (np.sign(b.rz) * b.Fz <= .25)).to_numpy()
    ex = np.full(len(b), -1); side = np.zeros(len(b)); after = np.full(len(b), np.nan); C, O = g["close"], g["open"]
    for k, (i, e, hi, lo) in enumerate(zip(b.i, b.end, b.hi, b.lo)):
        c = C[i, e:900]; w = np.flatnonzero((c > hi) | (c < lo))
        if len(w): q = e + w[0]; ex[k] = q; side[k] = 1 if C[i, q] > hi else -1; after[k] = side[k] * (O[i, 959] / O[i, q + 2] - 1) * 1e4
    day, yr = b.i.to_numpy(), b.day.dt.year.to_numpy(); rest = b.rest.to_numpy(); s = s.to_numpy(); mv = np.sign(b.r.to_numpy()); nor = ~ab & (ex > 0)
    agree = side == s                                                            # price left the zone the way the aggressors pushed
    for name, sel, val, ctl in (("abs_fade", ab, -s * rest, None), ("vac_fade", vac, -mv * rest, None), ("abs_exit_against", ab & (ex > 0) & ~agree, after, nor & ~agree), ("abs_exit_with", ab & (ex > 0) & agree, after, nor & agree)):
        r = rep(val[sel], day[sel], yr[sel])
        L = np.sign(val * rest) if ctl is None else side; r["long_bp"], r["short_bp"] = float(val[sel & (L > 0)].mean()), float(val[sel & (L < 0)].mean())
        if ctl is not None: c = clus(val[ctl], day[ctl]); r.update(ctl_n=c["n"], ctl=c["mean"], diff=r["mean"] - c["mean"], t_diff=(r["mean"] - c["mean"]) / np.hypot(r["se"], c["se"]))
        G.result(ME, "A3-H1", f"{m}_{name}", {k: (round(float(v), 3) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()}); print(m, name, {k: (round(float(v), 2) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})
