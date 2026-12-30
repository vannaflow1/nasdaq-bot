from fast import *
import fast
TT = tables(); BA = "builder_active"; V0 = (1000., 1000., 5, 1.5, 1300., True); C0 = (1000., 1000., 5, 2, 1000., True)
def show(name, o): print(f"{name:58s} pass 1m {(o[:,0]<=21).mean():.0%} paid 1/2/3m {(o[:,1]<=21).mean():.0%} {(o[:,1]<=42).mean():.0%} {(o[:,1]<=63).mean():.0%} first {np.median(o[:,1]):.0f} | 3 months {o[:,2].mean():+.0f} middle {np.median(o[:,2]):+.0f} bad {np.quantile(o[:,2],.1):+.0f} accounts {o[:,3].mean():.1f} payouts {o[:,5].mean():.2f}")
def both(T, plan, s, sh=.5, hz=63, n=5000): return np.concatenate([life(T, plan, s, sh, HALF[h], n, 77, hz) for h in (0, 1)])
print("--- what each piece adds: video strategy, Builder kept active, half edge")
for nm, s in (("nothing (plain rules, $1,000/$500)", (1000., 500., INF, INF, INF, False)), ("+ close at the goal", (1000., 500., INF, INF, INF, True)), ("+ day cap $1,300", (1000., 500., INF, INF, 1300., True)), ("+ 1.5R when funded", (1000., 500., 5, 1.5, 1300., True)), ("+ $1,000 when funded", V0)): show(nm, both(TT["viewer"], BA, s))
print("--- bet size, same rules")
for a, c in ((1000, 1000), (1000, 700), (700, 700), (700, 500), (500, 500), (300, 300)): show(f"${a} / ${c}", both(TT["viewer"], BA, (float(a), float(c), 5, 1.5, 1300., True)))
print("--- harder")
for sh in (1., .5, 0.): show(f"edge {sh:.0%}", both(TT["viewer"], BA, V0, sh))
show("rule 'closed after 5 days without a trade' on", both(TT["viewer"], "mffu_builder_50k", V0)); show("Lucid Pro 50K (settings of that plan)", both(TT["viewer"], "lucid_pro_50k", (1000., 1000., 5, 1.5, 1000., True)))
sig = V.signals(f); x = V.run("NQ", b, f, sig, trail=0, delay=0); late = pack(pd.DataFrame({"signal": x.signal, "side": x.side, "stop": x.stop, "exit": x.day + pd.Timedelta(minutes=955)}), 1); show("in one minute later", both(late, BA, V0))
w = TT["viewer"].copy(); on = w[..., 0] > 0; w[..., 1][on] -= 3; w[..., 2][on] -= 3; w[..., 3][on] = np.maximum(w[..., 3][on] - 3, 0);
o = []
for h in (0, 1): y = E.journeys(HALF[h], 5000, 77)[:, :63]; U = np.random.default_rng(78).random(y.shape); T = TT["viewer"]; o.append(sim(w, y, U, E.pack(P[BA]), *V0, mix(T, 5, .5, HALF[h]), mix(T, 1.5, .5, HALF[h]), 0))
show("every trade 3 points worse", np.concatenate(o))
for yr in (2017, 2018, 2019): pool = ID[d[ID].year == yr]; q = [mix(TT["viewer"], t, .5, ID) for t in (5, 1.5)]; y = E.journeys(pool, 5000, 7)[:, :63]; show(f"only days of {yr}", sim(TT["viewer"], y, np.random.default_rng(8).random(y.shape), E.pack(P[BA]), *V0, *q, 0))
print("--- both strategies")
ca, vi = TT["candle"], TT["viewer"]; day = np.zeros_like(ca)
has = ca[0, :, 0, :1] > 0
for s in (0, 1): day[s, :, 0] = np.where(has, ca[s, :, 0], vi[s, :, 0])
show("one account: candle, video trade on days without a candle", both(day, BA, (1000., 1000., 5, 1.5, 1300., True)))
def par(L, n=5000):
    R = []
    for h in (0, 1):
        y = E.journeys(HALF[h], n, 77)[:, :63]; q = []
        for i, (T, pl, s) in enumerate(L): U = np.random.default_rng(100 + (T is vi)).random(y.shape); q.append(sim(T, y, U, E.pack(P[pl]), *s, mix(T, s[2], .5, HALF[h]), mix(T, s[3], .5, HALF[h]), 0))
        R.append(np.c_[np.min([z[:, 0] for z in q], 0), np.min([z[:, 1] for z in q], 0), sum(z[:, 2] for z in q), sum(z[:, 3] for z in q), sum(z[:, 4] for z in q), sum(z[:, 5] for z in q)])
    return np.concatenate(R)
PV, PC = (1000., 1000., 5, 1.5, 1000., True), (1000., 1000., 5, 2, 1000., True)
show("two accounts: video in Builder, candle in Lucid Pro 50K", par([(vi, BA, V0), (ca, "lucid_pro_50k", PC)])); show("two accounts: candle in Builder, video in Lucid Pro 50K", par([(ca, BA, C0), (vi, "lucid_pro_50k", PV)])); show("two accounts: video in both", par([(vi, BA, V0), (vi, "lucid_pro_50k", PV)]))
show("three: video Builder + Pro 50K, candle Pro 50K", par([(vi, BA, V0), (vi, "lucid_pro_50k", PV), (ca, "lucid_pro_50k", PC)]))
print("--- the best combination without any edge and with the full edge, 12 months")
def par2(L, sh, hz, n=4000):
    R = []
    for h in (0, 1):
        y = E.journeys(HALF[h], n, 77)[:, :hz]; q = [sim(T, y, np.random.default_rng(100 + (T is vi)).random(y.shape), E.pack(P[pl]), *s, mix(T, s[2], sh, HALF[h]), mix(T, s[3], sh, HALF[h]), 0) for T, pl, s in L]; R.append(np.c_[np.min([z[:, 0] for z in q], 0), np.min([z[:, 1] for z in q], 0), sum(z[:, 2] for z in q), sum(z[:, 3] for z in q), sum(z[:, 4] for z in q), sum(z[:, 5] for z in q)])
    return np.concatenate(R)
for nm, L in (("video Builder", [(vi, BA, V0)]), ("video Builder + candle Pro 50K", [(vi, BA, V0), (ca, "lucid_pro_50k", PC)])):
    for sh in (1., .5, 0.):
        for hz in (63, 252): o = par2(L, sh, hz); print(nm, f"edge {sh:.0%} sessions {hz}: paid 2m {(o[:,1]<=42).mean():.0%} average {o[:,2].mean():+.0f} middle {np.median(o[:,2]):+.0f} bad {np.quantile(o[:,2],.1):+.0f} profitable {(o[:,2]>0).mean():.0%} accounts {o[:,3].mean():.0f} payouts {o[:,5].mean():.1f}")
