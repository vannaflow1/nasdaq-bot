"""Follow-up on H4: the base entry itself (with the move since 09:30, stop 1 forecast sigma of the rest of the day, out 15:59) paid in NQ. Other markets, and neighbouring times in NQ."""
from common import *
V = [("vol_ES", "ES", 120), ("vol_RTY", "RTY", 120), ("vol_CL", "CL", 120), ("vol_NQ_1100", "NQ", 90), ("vol_NQ_1200", "NQ", 150)]
if not any(r.get("extends") for r in G._read(ME, "registrations")): G.extend(ME, "A4-H4", [v[0] for v in V], "11:30 momentum was chosen as base after seeing the pooled momentum at 11:30 (t 2.9); it paid in NQ (t 2.2) and not in gold. Check it in the other markets and at the times next to it, before anyone believes it. Same rule, nothing tuned.")
for name, m, k in [("vol_NQ", "NQ", 120)] + V:
    x = load(m); d = x["dates"]; s, _ = forecast(rv(x, k, 390), x["full"], x["ret"], d, np.log(rv(x, 0, k))); px = x["c"][:, k - 1]; s[:np.flatnonzero(np.isfinite(s))[19]] = np.nan
    T = pd.DataFrame({"signal": d + pd.Timedelta(minutes=570 + k), "side": np.sign(px - x["o"][:, 0]), "stop": s * 1e-4 * px, "target": np.inf, "exit": d + pd.Timedelta(hours=15, minutes=59)}); r = H.run(ME, "A4-H4", name, m, x["b"], T); t = r["trades"]
    print(name, H.show(r)); print("    gross bp", r["gross_bp"], "long / short net", r["long_R"], r["short_R"], "without best 10 days", r["net_without_top10"], "top10 share", r["top10days_share"], "sees", r["smallest_edge_seen_80pct"])
    if m == "NQ" and k == 120:
        t["net"] = t.R - data.COST[m] / t.stop_bp; _, z = forecast(rv(x, 0, 120), x["full"], x["ret"], d); zz = pd.Series(z, index=d).reindex(t.day).to_numpy(); q = np.isfinite(zz)
        for n, w in (("cool", zz < -.43), ("mid", abs(zz) <= .43), ("hot", zz > .43)): print("    ", n, w.sum(), "net R", t.net[w].mean().round(3), "t", (t.net[w].mean() / t.net[w].std() * w.sum() ** .5).round(2))
        vol = x["sig"]; qq = pd.Series(vol, index=d).reindex(t.day).to_numpy(); c = pd.qcut(qq, 3, labels=False); print("     by forecast size of day (small, mid, large) net R", [round(float(t.net[c == i].mean()), 3) for i in range(3)])
print("variants", G.tried(ME))
