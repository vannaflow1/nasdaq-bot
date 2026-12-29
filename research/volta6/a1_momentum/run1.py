from common import *
def yr(x, s): return {int(y): round(float(v), 1) for y, v in s.groupby(x.day.dt.year).mean().items()}
pool = []; pool3 = []
print("H1: mean signed later move in bp (t by day). hi = volume >= 1.3x, lo = < 1.0x, all moves |z| >= 1")
for m in ("ES", "RTY", "GC", "CL"):
    b = data.bars(m); p = panel(m, b=b); q = p[p.z.abs() >= 1].copy(); s = np.sign(q.mv); drift = {f: p.groupby("k")[f].mean() for f in ("f60", "fend")}
    for h, f in (("60m", "f60"), ("end", "fend")):
        y = s * q[f]; hi, lo = q.rv >= 1.3, q.rv < 1; a, bb = clustered(y[hi], q.day[hi]), clustered(y[lo], q.day[lo]); dm = clustered((s * (q[f] - q.k.map(drift[f])))[hi], q.day[hi])
        k = hi | lo; B, t = ols(y[k].to_numpy(), np.c_[np.ones(k.sum()), hi[k].to_numpy(float)], q.day[k]); lr = np.log(q.rv.clip(0.2, 5)); B2, t2 = ols(y.to_numpy(), np.c_[np.ones(len(y)), lr - lr.mean(), q.z.abs() - q.z.abs().mean()], q.day)
        G.result(ME, "A1-H1", f"{m}-{h}", {"n": int(hi.sum()), "days": a[3], "bp": a[0], "t": a[1], "low_bp": bb[0], "low_t": bb[1], "diff_bp": B[1], "diff_t": t[1], "years": yr(q[hi], y[hi])})
        print(f"{m} {h}: n {hi.sum()} days {a[3]} hi {a[0]:+.1f} ({a[1]:+.2f}) hi without clock drift {dm[0]:+.1f} | lo n {lo.sum()} {bb[0]:+.1f} ({bb[1]:+.2f}) | diff {B[1]:+.1f} ({t[1]:+.2f}) | slope on log volume at equal size {B2[1]:+.1f} ({t2[1]:+.2f}) | visible {2.49*a[2]:.1f} | long {y[hi&(s>0)].mean():+.1f} short {y[hi&(s<0)].mean():+.1f} | {yr(q[hi], y[hi])}")
    pool.append(q.assign(y=s * q.f60 / p.f60.std())[q.rv >= 1.3])
    p = panel(m, 60, b=b); q = p[p.z.abs() >= 1].copy(); y = np.sign(q.mv) * q.f60; r = q.rv2 / q.rv1; dry, wet = r < 0.8, r >= 1; a, w = clustered(y[dry], q.day[dry]), clustered(y[wet], q.day[wet])
    G.result(ME, "A1-H3", m, {"n": int(dry.sum()), "days": a[3], "bp": a[0], "t": a[1], "base_bp": w[0], "base_t": w[1], "years": yr(q[dry], y[dry])}); pool3.append(q.assign(y=y / p.f60.std())[dry])
    print(f"   H3 {m}: n {dry.sum()} drying {a[0]:+.1f} ({a[1]:+.2f}) | not drying n {wet.sum()} {w[0]:+.1f} ({w[1]:+.2f}) | visible {2.49*a[2]:.1f} | {yr(q[dry], y[dry])}")
for h, v, P in (("A1-H1", "pooled-60m", pool), ("A1-H3", "pooled", pool3)):
    P = pd.concat(P); a = clustered(P.y, P.day); G.result(ME, h, v, {"n": len(P), "days": a[3], "sd_units": a[0], "t": a[1]}); print(f"{h} pooled: n {len(P)} days {a[3]} {a[0]:+.4f} sd ({a[1]:+.2f}) visible {2.49*a[2]:.3f} sd")
R, N = data.days("RTY"), data.days("NQ"); d = R["dates"].intersection(N["dates"]); ir, iN = R["dates"].get_indexer(d), N["dates"].get_indexer(d); mR = np.log(R["c"][ir, 89] / R["o"][ir, 0]) * 1e4; mN = np.log(N["c"][iN, 89] / N["o"][iN, 0]) * 1e4
z = lambda x: x / past(np.abs(x)[:, None])[:, 0]
zR, zN = z(mR), z(mN); e = R["o"][ir, 91]; f13, fc = np.log(R["o"][ir, 210] / e) * 1e4, np.log(R["o"][ir, 389] / e) * 1e4; ok = ~np.isnan(zR)
for v, s, f in (("own-13:00", mR, f13), ("own-close", mR, fc), ("vsNQ-close", zR - zN, fc)):
    x = pd.DataFrame({"day": d, "y": np.sign(s) * f, "s": np.abs(s), "f": f})[ok]; a = clustered(x.y, x.day); big = x.s >= x.s.expanding(60).median().shift(1); a2 = clustered(x.y[big], x.day[big])
    G.result(ME, "A1-H2", v, {"n": len(x), "bp": a[0], "t": a[1], "years": yr(x, x.y), "drift": x.f.mean()}); print(f"H2 {v}: n {len(x)} {a[0]:+.1f} ({a[1]:+.2f}) visible {2.49*a[2]:.1f} | bigger half {a2[0]:+.1f} ({a2[1]:+.2f}) | drift {x.f.mean():+.1f} | {yr(x, x.y)}")
print("variants", G.tried(ME))
