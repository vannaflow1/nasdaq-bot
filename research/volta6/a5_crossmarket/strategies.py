"""The four registered base strategies in the registered direction. No thresholds were searched: past-only median or half a spread; stop = 0.6 x prior-60-day spread of the later return, at least 20 bp."""
from effects import *
from volta6 import harness as H
B = bars("NQ")
def med(x): return pd.Series(x).rolling(60, min_periods=30).median().shift(1).to_numpy()
def trades(sig, side, s, ex):
    p, _ = px("NQ", sig); t = pd.DataFrame({"signal": sig, "side": side, "stop": np.maximum(20, 0.6 * s) / 1e4 * p, "target": np.inf, "exit": ex}); return t[np.isfinite(t.side) & np.isfinite(t.stop) & (t.side != 0)].sort_values("signal")
def go(hid, Tr):
    r = H.run(ME, hid, "strat_base", "NQ", B, Tr); print(hid, H.show(r)); print("   gross bp", r["gross_bp"], "80% visible R", r["smallest_edge_seen_80pct"], "dropped", r["dropped"], H.gate(r, G.tried(ME)))
# H1 at 10:30: confirmation above its prior median -> with the move, below -> against it
m = z(chg("NQ", T("09:30"), T("10:30"))); c = np.sign(m) * np.mean([-z(chg("VX5", T("09:30"), T("10:30"))), -z(chg("GC", T("09:30"), T("10:30"))), z(tick(T("09:30"), T("10:30")))], axis=0); _, s = scaled(fwd("NQ", T("10:30"), T("15:59")))
go("A5-H1", trades(T("10:30"), np.sign(m) * np.sign(c - med(c)), s, T("15:59")))
# H2 three blocks: VX richer than the index implies by half a spread -> short 90 minutes, cheaper -> long
L = []
for a, b, e in BL: u, _ = resid(chg("VX5", T(a), T(b)), chg("NQ", T(a), T(b))); _, s = scaled(fwd("NQ", T(b), T(e))); L.append(trades(T(b), np.where(np.abs(u) > .5, -np.sign(u), 0), s, T(e)))
go("A5-H2", pd.concat(L).sort_values("signal").reset_index(drop=True))
# H3 first session extreme at 11:00, 12:00 or 13:00: breadth of the last hour agrees -> with it, fails -> against it
L = []
for a, h in (("10:00", "11:00"), ("11:00", "12:00"), ("12:00", "13:00")):
    g = data.days("NQ", "09:30", h, b=B); i = g["dates"].get_indexer(D); hi, lo, cl = g["h"].max(1)[i], g["l"].min(1)[i], g["c"][:, -1][i]; pos = (cl - lo) / (hi - lo); e = np.where(i < 0, 0, np.where(pos >= .8, 1, np.where(pos <= .2, -1, 0)))
    _, s = scaled(fwd("NQ", T(h), T("15:59"))); L.append(trades(T(h), np.abs(e) * np.sign(tick(T(a), T(h)) - tick(T("09:30"), T(a))), s, T("15:59")))
x = pd.concat(L).sort_values("signal"); go("A5-H3", x[~x.signal.dt.normalize().duplicated()].reset_index(drop=True))
# H4 at noon: NQ and RTY agree more than usual -> with the mean move
Z = np.array([z(chg(k, T("09:30"), T("12:00"))) for k in ("NQ", "RTY")]); mm = Z.mean(0); ag = np.abs(mm) / np.sqrt((Z ** 2).mean(0)); _, s = scaled(fwd("NQ", T("12:00"), T("15:59")))
go("A5-H4", trades(T("12:00"), np.where(ag > med(ag), np.sign(mm), 0), s, T("15:59")))
print("tried", G.tried(ME))
