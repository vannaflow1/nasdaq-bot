from common import *
MK = ["NQ", "ES", "RTY"]
if not any(r["id"] == "A4-H3" for r in G._read(ME, "registrations")):
    G.register(ME, "A4-H3", mechanism="Large investors who fear (or stop fearing) more to come buy or sell volatility first; option dealers who sold it must then hedge in the index through the day. A VX move larger than the index move explains shows that demand.",
        hypothesis="The part of the VX move from the open not explained by the index (past-120-day regression) predicts the rest of the day with minus sign. Same as: index moves continue when VX confirms them more than usual, revert when it does not. Expected 0.08 sigma per 1 sd. Second look: momentum pays more when VIX is low against past realised volatility (fewer sellers of volatility leaning on moves).",
        instrument="NQ ES RTY with VX5 as signal", dataset="volta6.data, macro_daily.csv (VIX, dates before 2020)", sample_period="2017-2019 (ES 2017-2018, RTY from Jul 2017)", entry="one minute after 10:30 (primary), 11:30, 13:00", exit="15:59", known_at_decision="VX and index bars to the decision minute; regression on past days only", baseline="index move alone in the same regression; coin", costs="volta6.data.COST",
        variants=["effect_1030_NQ", "effect_1030_ES", "effect_1030_RTY", "effect_1030_pool", "effect_1130_pool", "effect_1300_pool", "effect_1130_pool_premium", "strat_NQ", "strat_RTY"], sample_unit="market-day, clustered by day", test="fwd/forecast sigma on minus residual, own move, market constants; t of minus residual",
        multiple_testing="primary effect_1030_pool; every look counted", validation="years, markets, one minute later", rejection="primary t<2 or top-minus-bottom third below 3x cost", forward_plan="none unless gate 1 passes", power="indexes are almost one bet: about 600 days, slope 0.10 sigma visible")
v = data.bars("VX5"); v["d"] = v.ny.dt.normalize(); v["m"] = v.ny.dt.hour * 60 + v.ny.dt.minute; print("contracts per day max", v.groupby("d").contract.nunique().max()); op = v[v.m == 570].set_index("d").open; g = {m: load(m) for m in MK}
c = pd.Series(np.log(g["NQ"]["c"][:, 4:390:5] / np.column_stack([g["NQ"]["o"][:, 0], g["NQ"]["c"][:, 4:385:5]])).ravel(), index=np.add.outer(g["NQ"]["dates"].to_numpy(), pd.to_timedelta(np.arange(570, 960, 5), "m").to_numpy()).ravel()); vv = np.log(v.set_index("ny").close / v.set_index("ny").open)
print("bar label check, corr VX bar with NQ bar shifted -1,0,+1:", [round(float(c.corr(vv.set_axis(vv.index + pd.Timedelta(minutes=5 * s)))), 2) for s in (-1, 0, 1)])
def table(m, k):
    x = g[m]; d = x["dates"]; vx = np.log(v[v.m == 570 + k - 5].set_index("d").close / op).reindex(d).to_numpy() * 1e4; mv = np.log(x["c"][:, k - 1] / x["o"][:, 0]) * 1e4; fw = np.log(x["o"][:, 389] / x["o"][:, k + 1]) * 1e4; u = np.full(len(d), np.nan); lv = np.array([np.nan] * len(d)); X = np.column_stack([np.ones(len(d)), mv, abs(mv)])
    for i in range(WARM, len(d)):
        q = np.arange(max(0, i - 120), i); q = q[np.isfinite(vx[q])]; w = np.linalg.lstsq(X[q], vx[q], rcond=None)[0]; u[i] = (vx[i] - X[i] @ w) / np.std(vx[q] - X[q] @ w)
    prem = np.log(vix_before(d) / np.sqrt(252) * 100 / pd.Series(x["full"]).rolling(22).mean().shift(1).to_numpy()); pz = (prem - pd.Series(prem).rolling(250, min_periods=60).mean().shift(1)) / pd.Series(prem).rolling(250, min_periods=60).std().shift(1)
    return pd.DataFrame({"m": m, "day": d, "u": u, "mv": mv, "fw": fw, "sig": x["sig"], "pz": pz.to_numpy()}).dropna()
def look(T, name, prem=False):
    y = (T.fw / T.sig).to_numpy(); D = pd.get_dummies(T.m).to_numpy(float); s = np.sign(T.mv).to_numpy(); a = (-s * T.pz.clip(-3, 3)).to_numpy() if prem else -T.u.clip(-3, 3).to_numpy(); X = [a, s if prem else (T.mv / T.sig).to_numpy()] + ([T.pz.to_numpy()] if prem else []); w, t = cols(y, np.column_stack(X + [D]), T.day)
    q = (abs(T.pz) > .43).to_numpy() if prem else abs(a) > .43; S = np.sign(a[q]) * T.fw.to_numpy()[q]; b, tb = cols(S, np.ones((q.sum(), 1)), T.day[q]); L, sh = np.sign(a[q]) > 0, np.sign(a[q]) < 0
    r = dict(n=len(T), slope=w[0], t=t[0], own_move=w[1], t_own=t[1], n_traded=int(q.sum()), bp=b[0], t_bp=tb[0], long_bp=S[L].mean(), short_bp=S[sh].mean(), always_long_bp=T.fw.mean(), by_year={int(k): round(float(z), 1) for k, z in pd.Series(S).groupby(T.day[q].dt.year.to_numpy()).mean().items()}); r = {k: round(float(z), 3) if isinstance(z, (float, np.floating)) else z for k, z in r.items()}; G.result(ME, "A4-H3", name, r); print(name, r)
if __name__ == "__main__":
    A = pd.concat([table(m, 60) for m in MK], ignore_index=True)
    for m in MK: look(A[A.m == m], f"effect_1030_{m}")
    look(A, "effect_1030_pool"); B = pd.concat([table(m, 120) for m in MK], ignore_index=True); look(B, "effect_1130_pool"); look(pd.concat([table(m, 210) for m in MK], ignore_index=True), "effect_1300_pool"); look(B, "effect_1130_pool_premium", True)
