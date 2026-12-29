from common import *
MK = {"GC": (8, 20), "CL": (9, 0), "RTY": (9, 30)}
if not any(r["id"] == "A4-H2" for r in G._read(ME, "registrations")):
    G.register(ME, "A4-H2", mechanism="After a night much quieter than forecast, dealers and range traders hold tight stops and large sizes for a dead market; the forecast says volatility must still come. The first break in the New York session forces them out.",
        hypothesis="After the first 1-minute close outside the midnight-to-open range, price continues more when overnight volatility was low against its walk-forward forecast (slope on minus z positive; quiet third positive by itself). Expected 0.1 day-sigma; stronger in CL and RTY.",
        instrument="GC CL RTY", dataset="volta6.data", sample_period="2017-2019 (RTY from Jul 2017)", entry="one full minute after the first close outside the 00:00-open range, open to 12:00 (open: GC 08:20, CL 09:00, RTY 09:30)", exit="15:59", known_at_decision="overnight bars, bars to the break, past days, VIX of the evening before",
        baseline="same break after normal and loud nights; coin", costs="volta6.data.COST", variants=["effect_GC", "effect_CL", "effect_RTY", "effect_pool", "effect_pool_rangewidth", "strat_GC", "strat_CL", "strat_RTY"], sample_unit="market-day, clustered by day",
        test="fwd/forecast sigma on -z with market constants; t of slope and of the quiet-third mean", multiple_testing="primary effect_pool; every look counted", validation="years, markets, one minute later", rejection="pooled slope t<2 or quiet mean below 3x cost", forward_plan="none unless gate 1 passes", power="about 1,500 breaks: slope 0.065 sigma per z visible in the pool; quiet-third mean about 0.11 sigma")
def table(m):
    H0, M0 = MK[m]; k0 = H0 * 60 + M0; b = data.bars(m); g = data.days(m, "00:00", "16:00", need=.5, b=b); full = data.days(m, b=b)["dates"]; q = g["dates"].isin(full)
    for k in "ohlc": g[k] = g[k][q]
    d = g["dates"][q]; day = rv(g, k0, 960); ret = np.log(g["c"][:, -1] / g["o"][:, k0]) * 1e4; on = rv(g, 0, k0); f, z = forecast(on, day, ret, d); sig, _ = forecast(day, day, ret, d)
    hi, lo = g["h"][:, :k0].max(1), g["l"][:, :k0].min(1); _, zw = forecast(np.log(hi / lo) * 1e4, day, ret, d); R = []
    for i in range(len(d)):
        c = g["c"][i, k0:720]; e = np.flatnonzero((c > hi[i]) | (c < lo[i]))
        if len(e) == 0: continue
        k = k0 + e[0]; R.append((m, d[i], 1 if g["c"][i, k] > hi[i] else -1, k, z[i], zw[i], sig[i], np.log(g["o"][i, 959] / g["o"][i, k + 2]) * 1e4))
    print(m, "days", len(d), "breaks", len(R)); return pd.DataFrame(R, columns=["m", "day", "s", "k", "z", "zw", "sig", "fw"]).dropna()
def look(T, name, c="z"):
    P = (T.s * T.fw).to_numpy(); z = T[c].clip(-3, 3).to_numpy(); D = pd.get_dummies(T.m).to_numpy(float); w, t = cols(P / T.sig.to_numpy(), np.column_stack([-z, D]), T.day); r = dict(n=len(T), slope=w[0], t=t[0])
    for n, q in (("all", z > -99), ("quiet", z < -.43), ("mid", abs(z) <= .43), ("loud", z > .43)): a, tt = cols(P[q], np.ones((q.sum(), 1)), T.day[q]); r |= {f"n_{n}": int(q.sum()), f"{n}_bp": a[0], f"t_{n}": tt[0]}
    q = z < -.43; r["quiet_by_year"] = {int(k): round(float(v), 1) for k, v in pd.Series(P[q]).groupby(T.day[q].dt.year.to_numpy()).mean().items()}; r = {k: round(float(v), 3) if isinstance(v, (float, np.floating)) else v for k, v in r.items()}; G.result(ME, "A4-H2", name, r); print(name, r)
if __name__ == "__main__":
    A = pd.concat([table(m) for m in MK], ignore_index=True)
    for m in MK: look(A[A.m == m], f"effect_{m}")
    look(A, "effect_pool"); look(A, "effect_pool_rangewidth", "zw")
