import warnings; warnings.filterwarnings("ignore"); from base2 import *; import run as R2, json
sys.path.insert(0, str(ROOT / "research/volta6/viewer_trend"))
def boot(q, n=10000):
    a = q.to_numpy(); N = len(a); g = np.random.default_rng(3); s = np.array([a[((g.integers(0, N, N // 20 + 1)[:, None] + np.arange(20)).ravel()[:N]) % N].mean() for _ in range(n)]); return np.quantile(s, [.05, .95]).round(3).tolist()
def ddv(q): e = q.cumsum(); return float((e.cummax().clip(lower=0) - e).max())
def pool(D): return pd.DataFrame(D).mean(axis=1).dropna().sort_index()
OUT = {}; CACHE = {m: (lambda b: (b, data.days(m, need=.9, b=b)))(bars(m)) for m in IDX}
def L2(skip, delay=1):
    X = {}
    for m, (cost, tick) in IDX.items():
        b, g = CACHE[m]; b, d, T = candle(m, b, g, skip=skip, delay=delay); px = np.asarray(g["o"])[d.get_indexer(T.signal.dt.normalize()), 5 + delay]; T["stop"] = np.maximum(T.stop, 20 * cost * 1e-4 * px); T["target"] = 10 * T.stop
        a = H.simulate(b, T, delay, tick); z = H.simulate(b, T.assign(side=-T.side), delay, tick).drop_duplicates("signal").set_index("signal").R; a["flip"] = z.reindex(a.signal).to_numpy(); a["cost"] = cost / a.stop_bp; a["net"] = a.R - a.cost
        i = b.set_index("ny"); en = i.loc[a.entry]; ex = a.entry + pd.to_timedelta(a.held, unit="m"); r = (i.high - i.low).reindex(ex).fillna(0).to_numpy(); worst = np.where(a.side > 0, en.high - en.open, en.open - en.low); a["harsh"] = a.net - worst / 2 / a.stop.to_numpy() - (a.how == 0) * .1 * r / a.stop.to_numpy(); X[m] = a
    return X
day = lambda X, f: pool({m: pd.Series(np.asarray(f(a)), index=pd.DatetimeIndex(a.day)) for m, a in X.items()})
for v, skip in (("main", False), ("no_small_gaps", True)):
    G.allowed("m_phase2", "P2-L2", v); X = L2(skip); q = day(X, lambda a: a.net); late = day(L2(skip, 2), lambda a: a.net); once = day(L2(skip, 0), lambda a: a.net); g0 = np.random.default_rng(0)
    A, B = day(X, lambda a: a.R).to_numpy(), day(X, lambda a: a.flip.fillna(-1)).to_numpy(); s = np.array([np.where(g0.random(len(A)) < .5, A, B).mean() for _ in range(5000)]); allt = pd.concat(X.values()); w = allt.net > 0
    r = dict(trades={m: len(a) for m, a in X.items()}, days=len(q), net_R=q.mean(), t=t(q), range90=boot(q), markets={m: round(a.net.mean(), 3) for m, a in X.items()}, markets_t={m: round(t(a.net), 2) for m, a in X.items()}, years={int(y): round(z, 3) for y, z in q.groupby(q.index.year).mean().items()}, gross=day(X, lambda a: a.R).mean(), double_cost=day(X, lambda a: a.R - 2 * a.cost).mean(), later=late.mean(), at_once=once.mean(), harsh=day(X, lambda a: a.harsh).mean(), coin_p=float((1 + (s >= A.mean()).sum()) / 5001), win=w.mean(), avg_win=allt.net[w].mean(), avg_loss=allt.net[~w].mean(), pf=allt.net[w].sum() / -allt.net[~w].sum(), deepest_fall=ddv(q), without_best5pct=allt.net.sort_values().iloc[:-(len(allt) // 20)].mean(), long=allt.net[allt.side > 0].mean(), short=allt.net[allt.side < 0].mean())
    ok = {"net": r["net_R"] >= .05, "markets": all(x > 0 for x in r["markets"].values()), "years": sum(x > 0 for x in r["years"].values()) >= 2, "later": r["later"] > 0, "double": r["double_cost"] > 0, "harsh": r["harsh"] > 0, "coin": r["coin_p"] <= .05}; r["checks"] = ok
    r["verdict"] = "INTERESTING" if all(ok.values()) else "REJECTED" if r["net_R"] <= 0 or r["range90"][1] < .05 else "INCONCLUSIVE"; OUT["L2_" + v] = r; OUT["_q_L2_" + v] = q; G.result("m_phase2", "P2-L2", v, r)
def L3(look=14, win=("09:30", "16:00"), delay=1):
    X = {}
    for m, (cost, tick) in FX.items(): b = FXB[m]; g = data.days(m, *win, b=b); x = R2.band(g, look, delay); X[m] = (x, cost, pd.DatetimeIndex(g["dates"])[20:])
    return X
FXB = {m: bars(m) for m in FX}
def d3(X, k=1): return pool({m: (x.bp - k * c).groupby(x.day).sum().reindex(dd).fillna(0) for m, (x, c, dd) in X.items()})
for v, kw in (("main", {}), ("window_0820_1450", dict(win=("08:20", "14:50"))), ("look20", dict(look=20))):
    G.allowed("m_phase2", "P2-L3", v); X = L3(**kw); q = d3(X); g0 = np.random.default_rng(0); a = d3(X, 0).to_numpy(); s = np.array([(a * np.where(g0.random(len(a)) < .5, 1, -1)).mean() for _ in range(5000)])
    r = dict(trades={m: len(x) for m, (x, c, _) in X.items()}, days=len(q), net_bp_day=q.mean(), t=t(q), range90=boot(q), net_bp_trade={m: round((x.bp - c).mean(), 2) for m, (x, c, _) in X.items()}, gross_bp_trade={m: round(x.bp.mean(), 2) for m, (x, c, _) in X.items()}, years={int(y): round(z, 2) for y, z in q.groupby(q.index.year).mean().items()}, gross_day=float(a.mean()), double_cost=d3(X, 2).mean(), later=d3(L3(delay=2, **kw)).mean(), coin_p=float((1 + (s >= a.mean()).sum()) / 5001), win=float(pd.concat([x.bp - c for x, c, _ in X.values()]).gt(0).mean()), deepest_fall=ddv(q)); OUT["L3_" + v] = r; OUT["_q_L3_" + v] = q
nb = all(OUT["L3_" + v]["net_bp_day"] > 0 for v in ("window_0820_1450", "look20"))
for v in ("main", "window_0820_1450", "look20"):
    r = OUT["L3_" + v]; ok = {"t": r["t"] >= 2.5, "years": all(x > 0 for x in r["years"].values()), "markets": sum(x > 0 for x in r["net_bp_trade"].values()) >= 3, "neighbours": nb, "double": r["double_cost"] > 0, "later": r["later"] > 0}; r["checks"] = ok; r["verdict"] = "PROMISING" if all(ok.values()) else "REJECTED" if r["net_bp_day"] <= 0 or r["range90"][1] < .35 else "INCONCLUSIVE"; G.result("m_phase2", "P2-L3", v, r)
G.verdict("m_phase2", "P2-L2", {"REJECTED": "FAILED"}.get(OUT["L2_main"]["verdict"], "INCONCLUSIVE"), "main: " + OUT["L2_main"]["verdict"] + "; no small gaps: " + OUT["L2_no_small_gaps"]["verdict"]); G.verdict("m_phase2", "P2-L3", {"REJECTED": "FAILED", "PROMISING": "PROMISING"}.get(OUT["L3_main"]["verdict"], "INCONCLUSIVE"), "main: " + OUT["L3_main"]["verdict"])
import engine as E; b, f = E.features("NQ"); x = E.run("NQ", b, f, E.signals(f), trail=0, delay=1); o = (x.R - .71 / x.stop_bp).groupby(x.day).sum(); ses = pd.DatetimeIndex(data.days("NQ", b=b)["dates"])
for k in [k for k in OUT if k.startswith("_q")]: q = OUT.pop(k); z = pd.DataFrame({"o": o.reindex(ses).fillna(0), "n": q}).dropna(); L = z[z.o < 0]; OUT[k[3:]]["corr_with_original"] = round(float(z.corr().iloc[0, 1]), 2); OUT[k[3:]]["mean_on_original_losing_days"] = round(float(L.n.mean()), 3)
for k, r in OUT.items(): print(k, json.dumps({a: (round(float(v), 3) if isinstance(v, (float, np.floating)) else v) for a, v in r.items()}, default=str), "\n")
json.dump(OUT, open("out_line23.json", "w"), indent=0, default=str)
