from common import *
yr = lambda d, y: {int(a): round(float(v), 1) for a, v in pd.Series(np.asarray(y)).groupby(pd.DatetimeIndex(d).year).mean().items()}
for m in ("NQ", "YM"):
    p = panel(m); q = p[(p.z.abs() >= 1) & (p.rv < 1)]
    for h, f in (("60m", "f60"), ("end", "fend")):
        y = np.sign(q.mv) * q[f]; a = clustered(y, q.day); G.result(ME, "A1-H1", f"quiet-{m}-{h}", {"n": len(q), "bp": a[0], "t": a[1], "years": yr(q.day, y)}); print(f"quiet {m} {h}: n {len(q)} {a[0]:+.1f} ({a[1]:+.2f}) visible {2.49*a[2]:.1f} {yr(q.day, y)}")
P = []
for m in ("ES", "RTY", "GC", "CL"):
    b = data.bars(m); g = data.days(m, *SESS[m], b=b); st = int(SESS[m][0][:2]) * 60 + int(SESS[m][0][3:]); mod = b.ny.dt.hour * 60 + b.ny.dt.minute
    nv = b[mod < st].groupby(b.ny.dt.normalize()).volume.sum().reindex(g["dates"]).to_numpy(float)
    gap = np.log(g["o"][:, 0] / g["prev_close"]) * 1e4; ab = pd.Series(np.abs(gap)); z = gap / ab.shift(1).rolling(20, min_periods=12).mean().to_numpy(); f30 = np.log(g["c"][:, 29] / g["o"][:, 0]) * 1e4; e = g["o"][:, 31]; f = np.log(g["o"][:, -1] / e) * 1e4
    x = pd.DataFrame({"day": g["dates"], "m": m, "z": z, "nrv": nv / past(nv[:, None])[:, 0], "agree": np.sign(gap) * np.sign(f30), "s": np.sign(gap), "f": f}).dropna(); x["y"] = x.s * x.f; x["u"] = x.y / x.f.std()
    q = x[(x.agree > 0) & (x.z.abs() >= .5)]; r = x[(x.agree < 0) & (x.z.abs() >= .5)]; a, c = clustered(q.y, q.day), clustered(r.y, r.day); G.result(ME, "A1-H4", m, {"n": len(q), "bp": a[0], "t": a[1], "disagree_bp": c[0], "disagree_t": c[1], "years": yr(q.day, q.y)}); P.append(x)
    print(f"H4 {m}: days {len(x)} agree n {len(q)} {a[0]:+.1f} ({a[1]:+.2f}) visible {2.49*a[2]:.1f} | disagree n {len(r)} {c[0]:+.1f} ({c[1]:+.2f}) | long {q.y[q.s>0].mean():+.1f} short {q.y[q.s<0].mean():+.1f} drift {x.f.mean():+.1f} | {yr(q.day, q.y)}")
x = pd.concat(P); A = (x.agree > 0) & (x.z.abs() >= .5)
for v, k in (("pooled", A), ("pooled-large-night", A & (x.z.abs() >= 1)), ("pooled-high-night-volume", A & (x.nrv >= 1.2)), ):
    q = x[k]; a = clustered(q.u, q.day); G.result(ME, "A1-H4", v, {"n": len(q), "sd_units": a[0], "t": a[1]}); print(f"H4 {v}: n {len(q)} days {a[3]} {a[0]:+.3f} sd ({a[1]:+.2f}) visible {2.49*a[2]:.3f} | by market {q.groupby('m').y.mean().round(1).to_dict()}")
print("variants", G.tried(ME))
