"""Same entries (11:30, with the move since 09:30), five ways out. Neutral = mean of the trade and its mirror image, i.e. a coin without coin noise."""
from common import *
MK = ("NQ", "GC"); SC = ("fixed", "vol", "vol_tight", "vol_target", "vol_time")
if not any(r["id"] == "A4-H4" for r in G._read(ME, "registrations")):
    G.register(ME, "A4-H4", mechanism="None that pays by itself: on a driftless path no stop or target adds money (optional stopping). Value could only come from path persistence after a 1-sigma adverse move, or from equal risk per trade.",
        hypothesis="Volatility-scaled stops, targets and time exits change the shape (win rate, spread, drawdown) but not net R; only cost per R moves, because a wider stop makes the cost smaller. Expected paired difference below 0.03R.",
        instrument="NQ GC", dataset="volta6.data", sample_period="2017-2019", entry="11:30 + 1 minute, with the move since 09:30; and the mirror trade", exit="fixed: stop = expanding past median of the forecast; vol: 1 x forecast sigma 11:30-16:00; tight: half; target: 1 sigma; time: 13:30", known_at_decision="bars to 11:30, past days, VIX of the evening before",
        baseline="fixed stop, exit 15:59", costs="volta6.data.COST", variants=[f"{s}_{m}" for m in MK for s in SC], sample_unit="day", test="paired day differences against the fixed stop, for momentum and neutral entries", multiple_testing="10 variants, all counted", validation="two unrelated markets, years", rejection="no paired difference with t>=2.5 in net R", forward_plan="none", power="printed per comparison")
for m in MK:
    x = load(m); d = x["dates"]; rest = rv(x, 120, 390); s1, _ = forecast(rest, x["full"], x["ret"], d, np.log(rv(x, 0, 120))); med = pd.Series(s1).expanding(20).median().to_numpy(); px = x["c"][:, 119]; at = lambda h, k: d + pd.Timedelta(hours=h, minutes=k); side = np.sign(px - x["o"][:, 0]); med = np.where(np.isnan(med), np.nan, med)
    e = np.isfinite(s1); print(m, "corr forecast / realised rest-of-day sigma (log)", round(np.corrcoef(np.log(s1[e]), np.log(rest[e]))[0, 1], 2)); out = {}
    for s in SC:
        w = {"fixed": med, "vol": np.where(np.isnan(med), np.nan, s1), "vol_tight": np.where(np.isnan(med), np.nan, s1 / 2)}.get(s, np.where(np.isnan(med), np.nan, s1)); stop = w * 1e-4 * px
        T = pd.DataFrame({"signal": at(11, 30), "side": side, "stop": stop, "target": stop if s == "vol_target" else np.inf, "exit": at(13, 30) if s == "vol_time" else at(15, 59)}); r = H.run(ME, "A4-H4", f"{s}_{m}", m, x["b"], T); t = r["trades"].set_index("day"); F = T.copy(); F["side"] *= -1; fl = H.simulate(x["b"], F).set_index("day"); c = data.COST[m]
        o = pd.DataFrame({"net": t.R - c / t.stop_bp, "neu_gross": (t.R + fl.R) / 2, "cost": c / t.stop_bp}); o["neu"] = o.neu_gross - o.cost; out[s] = o.dropna(); q = out[s]; a = lambda k: f"{q[k].mean():+.3f} (t {q[k].mean() / q[k].std() * len(q) ** .5:+.1f})"
        print(f"{m} {s:10s}", H.show(r)); print(f"      neutral gross {a('neu_gross')} neutral net {a('neu')} sd net R {q.net.std():.2f} sharpe {r['sharpe']:.2f} kurt {q.net.kurt():.1f}")
        if s != "fixed":
            for k in ("net", "neu"): j = (out[s][k] - out["fixed"][k]).dropna(); se = j.std() / len(j) ** .5; print(f"      {k}: {s} minus fixed {j.mean():+.3f}R t {j.mean() / se:+.2f}, sees {2.49 * se:.3f}R")
