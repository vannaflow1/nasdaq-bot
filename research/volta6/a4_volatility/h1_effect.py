from common import *
MK = ["NQ", "ES", "GC", "CL", "RTY"]; BASE = dict(sample_unit="market-day, standard errors clustered by day", known_at_decision="bars up to the decision minute; past days; VIX of the evening before", dataset="volta6.data")
if not any(r["id"] == "A4-H1" for r in G._read(ME, "registrations")):
    G.register(ME, "A4-H1", mechanism="Hedges, stops and vol-targeted sizes are set in the morning for the forecast day. A hotter day forces them to cut or re-hedge in the direction of the move; on a cooler day liquidity providers and overwriters lean against moves.",
        hypothesis="Continuation of the open-to-decision move grows with z = surprise of realised volatility so far against the walk-forward forecast (positive interaction sign(move) x z). Expected about 0.08 day-sigma per 1 z; stronger in indexes; weaker late.",
        instrument="NQ ES GC CL RTY", sample_period="2017-2019 (ES 2017-2018, RTY from Jul 2017)", entry="one minute after 10:30 (primary), 11:30, 13:00", exit="15:59", baseline="unconditional momentum, coin", costs="volta6.data.COST",
        variants=[f"effect_1030_{m}" for m in MK] + ["effect_1030_pool", "effect_1130_pool", "effect_1300_pool", "strat_NQ", "strat_RTY", "strat_GC", "strat_CL"],
        test="fwd/forecast sigma on sign(move), z, sign x z, market constants; t of the interaction", multiple_testing="primary is effect_1030_pool; all others counted; t>=3.5 for strategies above 20 variants", validation="years, markets, one minute later", rejection="pooled interaction t<2 or hot-with/cool-against return below 3x cost", forward_plan="none unless gate 1 passes",
        power="about 600 days: single market sees slope 0.10 sigma per z, pool about 0.06 (80% power, one-sided 5%)", **BASE)
g = {m: load(m) for m in MK}; TAU = {"1030": 60, "1130": 120, "1300": 210}
def table(m, k):
    x = g[m]; so = rv(x, 0, k); f, z = forecast(so, x["full"], x["ret"], x["dates"]); mv = np.log(x["c"][:, k - 1] / x["o"][:, 0]) * 1e4; fw = np.log(x["o"][:, 389] / x["o"][:, k + 1]) * 1e4
    if k == 60: e = np.isfinite(f); print(m, "forecast corr of log RV so far", round(np.corrcoef(np.log(f[e]), np.log(so[e]))[0, 1], 2), "sd fwd bp", round(fw.std(), 1))
    return pd.DataFrame({"m": m, "day": x["dates"], "s": np.sign(mv), "z": z, "fw": fw, "sig": x["sig"], "mv": mv}).dropna().query("s != 0")
def look(T, name):
    y = (T.fw / T.sig).to_numpy(); D = pd.get_dummies(T.m).to_numpy(float); s, z = T.s.to_numpy(), T.z.clip(-3, 3).to_numpy(); w, t = cols(y, np.column_stack([s * z, s, z, D]), T.day); P = T.s * T.fw; hot, cool = T.z > .43, T.z < -.43; S = np.where(hot, P, np.where(cool, -P, np.nan)); q = np.isfinite(S)
    r = dict(n=len(T), slope=w[0], t=t[0], mom=w[1], t_mom=t[1], n_hot=int(hot.sum()), n_cool=int(cool.sum()), hot_bp=P[hot].mean(), t_hot=tday(P[hot], T.day[hot]), cool_bp=P[cool].mean(), t_cool=tday(P[cool], T.day[cool]), combo_bp=S[q].mean(), t_combo=tday(S[q], T.day[q]), by_year={int(k): round(float(v), 1) for k, v in pd.Series(S[q]).groupby(T.day[q].dt.year.to_numpy()).mean().items()})
    r = {k: round(float(v), 3) if isinstance(v, (float, np.floating)) else v for k, v in r.items()}; G.result(ME, "A4-H1", name, r); print(name, r)
A = pd.concat([table(m, 60) for m in MK])
for m in MK: look(A[A.m == m], f"effect_1030_{m}")
look(A, "effect_1030_pool")
for t in ("1130", "1300"): look(pd.concat([table(m, TAU[t]) for m in MK]), f"effect_{t}_pool")
