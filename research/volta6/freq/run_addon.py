"""Experiment 4: one add-on position while the first is open. First trades are the frozen baseline's, unchanged."""
import json; from lib import *; from volta6 import registry as G
ME = "m_freq"; tick = data.TICK["NQ"]
sig = E.signals(f); t = b.ny.to_numpy("datetime64[ns]"); n = len(t); end = f.index.to_numpy("datetime64[ns]"); day = f.index.normalize()
o, h, l = (b[c].to_numpy(float) for c in ("open", "high", "low")); mod = (b.ny.dt.hour * 60 + b.ny.dt.minute).to_numpy()
a5 = np.zeros(n); c = f.c.to_numpy(); inside = (c <= f.up.to_numpy()) & (c >= f.dn.to_numpy()); k = f.k.to_numpy(); dist = np.ceil(np.nan_to_num(2.0 * f.atr.to_numpy()) / tick - 1e-6) * tick
def minute_of(delay):
    want = end + np.timedelta64(delay, "m"); a = np.searchsorted(t, want); a = np.where((a < n) & (t[np.minimum(a, n - 1)] - want <= np.timedelta64(1, "m")), a, -1); return np.where((k >= 5) & (k <= 390), a, -1)
out_t = (day + pd.Timedelta(minutes=955)).to_numpy("datetime64[ns]"); Z = np.searchsorted(t, out_t); Z = np.where((Z < n) & (t[np.minimum(Z, n - 1)] - out_t <= np.timedelta64(5, "m")), Z, -1)
def one(i, z, s, d):
    r = E._trade(o, h, l, mod, a5, int(i), int(z), int(s), float(d), 0.0, tick); return r[0] / d, int(r[3])
def addons(base, rule, delay=1):
    at = minute_of(delay); rows = []; opposite = 0
    for j, tr in enumerate(base.itertuples()):
        q0 = f.index.get_loc(tr.signal); x0 = int(tr.x); s = int(tr.side); armed = False; hit = False
        for q in range(q0 + 1, len(f)):
            if day[q] != day[q0] or at[q] < 0 or at[q] >= x0: break
            if inside[q]: armed = True; continue
            if sig[q] == -s: opposite += 1
            ok = sig[q] == s and Z[q] > at[q] and (armed if rule == "rearm" else (end[q] - end[q0]) >= np.timedelta64(30, "m"))
            if ok:
                R, xb = one(at[q], Z[q], s, dist[q]); bp = dist[q] / o[at[q]] * 1e4
                rows.append(dict(first=j, day=tr.day, side=s, i=at[q], x=xb, stop=dist[q], R=R, cost=COST / bp, net=R - COST / bp, first_net=tr.net, first_at_add=s * (o[at[q]] - tr.price) / tr.stop)); break
    return pd.DataFrame(rows), opposite
def book(base, add, size_first, size_add):
    A = base[["day", "signal", "R", "cost", "net", "x"]].assign(w=size_first); B = add[["day", "R", "cost", "net", "x"]].assign(w=size_add)
    return pd.concat([A, B]).sort_values(["day", "x"]).reset_index(drop=True)
base = trades(); base_late = trades(delay=2); assert (minute_of(1)[[f.index.get_loc(z) for z in base.signal]] == base.i.to_numpy()).all()
out = {"base": metrics(base)}
for name, rule in (("add_rearm", "rearm"), ("add_later30", "later30")):
    G.allowed(ME, "F-E4", name); add, opp = addons(base, rule); late_add, _ = addons(base_late, rule, 2)
    share = len(add) / len(base); r = {"addons": len(add), "share_of_trades_with_addon": share, "opposite_signals_while_open": opp}
    r["addon_alone"] = dict(exp=float(add.net.mean()), total=float(add.net.sum()), win=float((add.net > 0).mean()), years={int(y): round(float(v), 1) for y, v in add.groupby(add.day.dt.year).net.sum().items()},
        later_exp=float(late_add.net.mean()), double_cost_exp=float((add.R - 2 * add.cost).mean()), without_best5pct=float(add.net.sort_values().iloc[:-max(1, len(add) // 20)].mean()))
    # independence
    r["independence"] = dict(corr_with_first=float(np.corrcoef(add.net, add.first_net)[0, 1]), add_win_if_first_wins=float((add.net[add.first_net > 0] > 0).mean()), add_win_if_first_loses=float((add.net[add.first_net <= 0] > 0).mean()),
        add_R_if_first_wins=float(add.net[add.first_net > 0].mean()), add_R_if_first_loses=float(add.net[add.first_net <= 0].mean()), median_first_open_R_at_add=float(add.first_at_add.median()),
        overlap_share_of_addon_time=float(((np.minimum(base.x.to_numpy()[add["first"]], add.x) - add.i).clip(0) / (add.x - add.i).clip(1)).mean()))
    # configurations at equal total risk deployed: baseline sized to (1 + share) against first 1 + add 1
    pyr = book(base, add, 1.0, 1.0); size = 1 + share; big = base.assign(w=size)
    r["pyramid_1_1"] = metrics(pyr); r["baseline_sized_equal_risk"] = metrics(big); r["split_05_05"] = metrics(book(base, add, .5, .5))
    r["paired_pyramid_vs_sized"] = paired(pyr, big)
    both = 2.0; r["max_open_risk_R"] = dict(pyramid=2.0, split=1.0, baseline_sized=round(size, 3))
    y = [r["pyramid_1_1"]["years"][k] > r["baseline_sized_equal_risk"]["years"][k] for k in r["pyramid_1_1"]["years"]]
    pl = book(base_late, late_add, 1, 1); bl = base_late.assign(w=1 + len(late_add) / len(base_late))
    ch = {"total_up_at_equal_risk": r["pyramid_1_1"]["total"] > r["baseline_sized_equal_risk"]["total"], "total_per_dd_not_worse": r["pyramid_1_1"]["total_per_dd"] >= out["base"]["total_per_dd"], "added_alone_positive": r["addon_alone"]["total"] > 0,
          "2_of_3_years": sum(y) >= 2, "later_better": float(daily(pl).sum()) > float(daily(bl).sum()), "double_cost_better": float(daily(pyr, mult=2).sum()) > float(daily(big, mult=2).sum())}
    r["checks"] = ch
    # control: add at a random minute while the first trade is open (every trade, before 15:00, known at the time: the trade is still open)
    g = np.random.default_rng(0); pools = []
    for tr in base.itertuples():
        hi = int(tr.x); cand = np.arange(int(tr.i) + 1, hi); cand = cand[mod[cand] < 900]; rr = []
        q = np.searchsorted(end, t[cand], side="right") - 1                         # last completed 5-minute bar
        z = Z[q]; keep = (z > cand) & (dist[q] > 0); cand, q, z = cand[keep], q[keep], z[keep]
        if len(cand):
            pick = g.choice(len(cand), size=min(60, len(cand)), replace=False)
            pools.append(np.array([one(cand[p], z[p], tr.side, dist[q[p]])[0] - COST / (dist[q[p]] / o[cand[p]] * 1e4) for p in pick]))
    sims = np.array([np.mean([p[g.integers(len(p))] for p in [pools[i] for i in g.choice(len(pools), size=len(add), replace=False)]]) for _ in range(2000)])
    r["random_addon_control"] = dict(mean=float(sims.mean()), q05=float(np.quantile(sims, .05)), q95=float(np.quantile(sims, .95)), share_of_random_at_least_as_good=float((sims >= add.net.mean()).mean()))
    out[name] = r; G.result(ME, "F-E4", name, {k: ({a: z for a, z in v.items() if a != "months"} if isinstance(v, dict) else v) for k, v in r.items()})
good = [n for n in ("add_rearm", "add_later30") if all(out[n]["checks"].values())]
G.verdict(ME, "F-E4", "INCONCLUSIVE" if good else "FAILED", "exploratory 2017-2019; passes all checks: " + (", ".join(good) if good else "none"))
json.dump(out, open("out_F-E4.json", "w"), indent=0, default=str)
def show(d): return {k: (round(v, 3) if isinstance(v, float) else show(v) if isinstance(v, dict) else v) for k, v in d.items() if k != "months"}
for n_, r in out.items(): 
    if n_ != "base": print(n_, json.dumps(show(r), default=str))
