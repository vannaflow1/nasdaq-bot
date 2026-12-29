"""One rule, as the hypothesis says: at 11:30 go WITH the move since 09:30 if the day runs hot (z > 0.43), AGAINST it if cool (z < -0.43); stop = 1 forecast sigma of the day; out 15:59."""
from common import *
for m in ("NQ", "RTY", "GC", "CL"):
    x = load(m); f, z = forecast(rv(x, 0, 120), x["full"], x["ret"], x["dates"]); s = np.sign(x["c"][:, 119] - x["o"][:, 0]) * np.where(z > .43, 1, np.where(z < -.43, -1, 0)); d = x["dates"]
    T = pd.DataFrame({"signal": d + pd.Timedelta(hours=11, minutes=30), "side": s, "stop": x["sig"] * 1e-4 * x["c"][:, 119], "target": np.inf, "exit": d + pd.Timedelta(hours=15, minutes=59), "hot": z > .43})
    r = H.run(ME, "A4-H1", f"strat_{m}", m, x["b"], T); print(m, H.show(r), "sees", r["smallest_edge_seen_80pct"]); t = r["trades"]; print("   gross R hot / cool:", t.R[t.hot].mean().round(3), t.R[~t.hot].mean().round(3)); print("  ", H.gate(r, G.tried(ME)))
