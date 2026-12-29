"""Second round, registered as extensions after round 1 and before the run. Then a planted-effect control of the regression itself."""
from effects import *
import effects as E
if not any(r.get("extends") for r in G._read(ME, "registrations")):
    G.extend(ME, "A5-H2", ["eff_fear_blocks90_NQ", "eff_overnight_RTY"], "Round 1 had the sign AGAINST the hypothesis in NQ and ES (rich VX futures, later index higher) and TICK ahead of price had a negative sign at noon. Post-hoc reading: fear beyond the index move is overpaid and unwinds. fear = VX residual minus TICK residual, expected coefficient > 0 now; overnight version repeated in RTY. Sign was learned from this data, so t must be well above 2.")
    G.extend(ME, "A5-H3", ["eff_extreme_multi_NQ", "eff_extreme_multi_RTY"], "Noon extremes gave the registered sign but only 306 days and a visible size of 11 bp. Same question at 11:00, 12:00 and 13:00 (breadth of the last hour against the earlier session) to see smaller effects, repeated in RTY. Expected coefficient > 0.")

def res_blocks(mk, other):
    L = []
    for a, b, e in BL:
        mv = chg(mk, T(a), T(b)); q = chg("VX5", T(a), T(b)) if other == "VX5" else tick(T(a), T(b)); r, _ = resid(q, mv); y, s = scaled(fwd(mk, T(b), T(e))); L.append((r, z(mv), y, s, D.to_numpy()))
    return stack(L)
v = res_blocks("NQ", "VX5"); k = res_blocks("NQ", "TICK5"); look("A5-H2", "eff_fear_blocks90_NQ", v[0] - k[0], v[1], (v[2], v[3]), v[4])
p = at(P, "16:00"); m = chg("RTY", p, T("09:30")); j = pd.Series(D); roll = (j.dt.month % 3 == 0) & j.dt.day.between(6, 15); m = np.where(roll, np.nan, m)      # RTY has no contract column: drop roll days
r, _ = resid(chg("VX5", p, T("09:30")), m); look("A5-H2", "eff_overnight_RTY", r, z(m), scaled(fwd("RTY", T("09:30"), T("15:59"))), D)
for mk in ("NQ", "RTY"):
    L = []
    for a, h in (("10:00", "11:00"), ("11:00", "12:00"), ("12:00", "13:00")):
        g = data.days(mk, "09:30", h, b=bars(mk)); i = g["dates"].get_indexer(D); hi, lo, c = g["h"].max(1)[i], g["l"].min(1)[i], g["c"][:, -1][i]; pos = (c - lo) / (hi - lo); e = np.where(pos >= .8, 1., np.where(pos <= .2, -1., np.nan)); e[i < 0] = np.nan
        y, s = scaled(fwd(mk, T(h), T("15:59"))); L.append((e * z(tick(T(a), T(h)) - tick(T("09:30"), T(a))), np.abs(z(chg(mk, T("09:30"), T(h)))), y, s, D.to_numpy(), e))
    q = stack(L); look("A5-H3", f"eff_extreme_multi_{mk}", q[0], q[1], (q[2], q[3]), q[4], q[5])
# planted effect: real signal, later returns shuffled between days, then 5 bp per spread added. How often is t > 1.96, and without the plant?
rng = np.random.default_rng(1); ok = np.isfinite(v[0]) & np.isfinite(v[1]) & np.isfinite(v[2]); x, c, y, s, dy = (w[ok] for w in v); hit = []
for plant in (0, 2, 5): hit.append(np.mean([abs(ols(rng.permutation(y) + plant / s.mean() * x, [x, c], dy)[1][1]) > 1.96 for _ in range(300)]))
print("control: share of |t|>1.96 with 0, 2, 5 bp planted:", np.round(hit, 2))
print("tried", G.tried(ME))
