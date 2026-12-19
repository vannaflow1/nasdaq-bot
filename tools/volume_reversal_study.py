"""Deep research 2026-12-19, area 4 (microstructure from bars): do 30-minute NQ moves that come with ABNORMAL volume
revert (liquidity price pressure: Grossman-Miller, Campbell-Grossman-Wang, Choi-Larsen-Seppi 2020)?
Pre-registration and verdicts: knowledge/research_notes/2026-12-19-microstructure-volume-reversal.md.
DISCOVERY ONLY: END is hard-coded to 2021-12-31. Output: knowledge/research_out/volume_reversal_2014_21.json.
Run: python tools/volume_reversal_study.py"""
import json, os, sys
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = os.path.join(HERE, "knowledge")
sys.path.insert(0, os.path.join(HERE, "tools"))
import volume_features as VF
END = "2021-12-31"; REPS = 2000; PLACEBO = 200; TICK = 0.25; COMM = 0.25


def load():
    z = np.load(os.path.join(K, "strat_bars.npz")); S = pd.read_csv(os.path.join(K, "strat_sessions.csv"))
    m = (S.session <= END).values
    B = {k: z[k][m].astype(float) for k in "OHLCV"}; S = S[m].reset_index(drop=True)
    return B, S


def event_buckets(S):
    """Per session: set of 30-min bucket indices (0..12) with a red-folder release, the set of sessions with a release
    07:30-09:00 CT, and FOMC sessions."""
    e = pd.read_csv(os.path.join(K, "data", "econ_events_red.csv"))
    ts = pd.to_datetime(e.release_ts_utc, utc=True, errors="coerce").dt.tz_convert("America/Chicago")
    e = e.assign(d=ts.dt.strftime("%Y-%m-%d"), mn=(ts.dt.hour * 60 + ts.dt.minute - 510)).dropna(subset=["d"])
    bk, pre, fomc = {}, set(), set(e.loc[e.event == "fomc", "d"])
    for d, mn in zip(e.d, e.mn):
        if 0 <= mn < 390: bk.setdefault(d, set()).add(int(mn // 30))
        if -60 <= mn < 30: pre.add(d)
    return [bk.get(d, set()) for d in S.session], np.array([d in pre for d in S.session]), \
        np.array([d in fomc for d in S.session])


def cl_fit(y, X, g):
    """OLS with session-clustered SEs and a Newey-West (5 lags) SE on per-session score sums."""
    b, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ b
    XtXi = np.linalg.inv(X.T @ X); sc = X * e[:, None]
    G = pd.DataFrame(sc).groupby(g).sum().values; nG = len(G)
    V = XtXi @ (G.T @ G) @ XtXi * nG / (nG - 1)
    S0 = G.T @ G
    for L in range(1, 6):
        w = 1 - L / 6; C = G[L:].T @ G[:-L]; S0 = S0 + w * (C + C.T)
    Vnw = XtXi @ S0 @ XtXi
    return b, np.sqrt(np.diag(V)), np.sqrt(np.diag(Vnw))


def boot(y, X, g, j, rng, reps=REPS, block=5):
    """Moving-block bootstrap over sessions (blocks of 5 consecutive sessions) for coefficient j."""
    ug = np.unique(g); pos = {s: i for i, s in enumerate(ug)}; gi = np.array([pos[s] for s in g])
    rows = [np.flatnonzero(gi == i) for i in range(len(ug))]; n = len(ug); out = []
    for _ in range(reps):
        st = rng.integers(0, n - block + 1, size=n // block + 1)
        pick = np.concatenate([np.arange(s, s + block) for s in st])[:n]
        ix = np.concatenate([rows[i] for i in pick])
        b, *_ = np.linalg.lstsq(X[ix], y[ix], rcond=None); out.append(b[j])
    return np.percentile(out, [2.5, 97.5]).tolist()


def test(name, y, X, g, j, cols, rng, sign=-1, bootstrap=True):
    ok = np.isfinite(y) & np.isfinite(X).all(1); y, X, g = y[ok], X[ok], g[ok]
    b, se, senw = cl_fit(y, X, g); t = b[j] / se[j]
    p = float(stats.norm.cdf(t) if sign < 0 else stats.norm.sf(t))
    r = {"coef": cols[j], "est": round(float(b[j]), 4), "se_cluster": round(float(se[j]), 4),
         "t_cluster": round(float(t), 2), "t_nw": round(float(b[j] / senw[j]), 2), "p_one_sided": p,
         "n_pairs": int(len(y)), "n_sessions": int(len(np.unique(g))),
         "all_coefs": {c: round(float(v), 4) for c, v in zip(cols, b)}}
    if bootstrap: r["ci95_block_boot"] = [round(v, 4) for v in boot(y, X, g, j, rng)]
    print(name, r["est"], "t", r["t_cluster"], "nw", r["t_nw"], r.get("ci95_block_boot"), "n", r["n_sessions"])
    return r


def bh(ps, q=0.10):
    ps = np.asarray(ps); n = len(ps); o = np.argsort(ps); qv = np.empty(n)
    qv[o] = np.minimum.accumulate((ps[o] * n / np.arange(1, n + 1))[::-1])[::-1]
    return np.minimum(qv, 1), qv <= q


def main():
    rng = np.random.default_rng(20261219)
    B, S = load(); n = len(S)
    F = VF.bucket_frame(B["O"], B["C"], B["V"])      # r, z, u, sig per (session, bucket); causal
    sym = S.sym.values; ch = np.flatnonzero(sym[1:] != sym[:-1]) + 1
    bad = np.zeros(n, bool)
    for i in ch: bad[max(0, i - 2):i + 3] = True
    evb, pre, fomc = event_buckets(S)
    z, u, r = F["z"], F["u"], F["r"]
    P = np.c_[B["O"][:, :1], B["C"]]; lp = np.log(P)
    out = {"sample": {"first": S.session.iloc[0], "last": S.session.iloc[-1], "sessions": n,
                      "roll_window_dropped": int(bad.sum()), "contract_changes": int(len(ch))}, "tests": {}, "notes": []}

    # ---- H1 pairs
    rows = []
    for k in range(12):
        for i in range(n):
            if bad[i]: continue
            ev = (k in evb[i]) or (k + 1 in evb[i]) or fomc[i]
            rows.append((i, k, z[i, k], u[i, k], z[i, k + 1], ev))
    T = pd.DataFrame(rows, columns=["i", "k", "z0", "u0", "z1", "ev"])
    T = T[np.isfinite(T[["z0", "u0", "z1"]]).all(1)].reset_index(drop=True)
    T["yr"] = S.session.str[:4].values[T.i]
    cols = ["const", "z0", "z0u0", "u0"]
    def X1(D): return np.c_[np.ones(len(D)), D.z0, D.z0 * D.u0, D.u0]
    R = out["tests"]
    R["H1.1"] = test("H1.1", T.z1.values, X1(T), T.i.values, 2, cols, rng)
    R["H1.2"] = test("H1.2", T.z1.values, X1(T), T.i.values, 1, cols, rng, bootstrap=False)
    cuts = np.nanquantile(T.u0, [1 / 3, 2 / 3]); tm = ((T.u0 > cuts[0]) & (T.u0 <= cuts[1])).astype(float).values
    th = (T.u0 > cuts[1]).astype(float).values
    XD = np.c_[np.ones(len(T)), tm, th, T.z0, T.z0 * tm, T.z0 * th]
    R["H1.3"] = test("H1.3", T.z1.values, XD, T.i.values, 5, ["const", "mid", "hi", "z0", "z0mid", "z0hi"], rng)
    terc = {}
    for nm, msk in [("low", (1 - tm - th) > 0), ("mid", tm > 0), ("high", th > 0)]:
        D = T[msk]; b, se, _ = cl_fit(D.z1.values, np.c_[np.ones(len(D)), D.z0], D.i.values)
        terc[nm] = {"slope": round(float(b[1]), 4), "se": round(float(se[1]), 4), "n": int(len(D))}
    out["tercile_slopes"] = terc; out["tercile_cuts_u"] = [round(float(c), 3) for c in cuts]; print("terciles", terc)
    D = T[~T.ev]; R["H1.4"] = test("H1.4", D.z1.values, X1(D), D.i.values, 2, cols, rng)
    D = T[(T.k != 0) & (T.k != 11)]; R["H1.5"] = test("H1.5", D.z1.values, X1(D), D.i.values, 2, cols, rng)
    # H1.6 rest of session after bucket k
    rows = []
    for k in range(11):
        rr = lp[:, 390] - lp[:, 30 * (k + 1)]
        sg = np.sqrt(pd.Series(rr ** 2).shift(1).rolling(60, min_periods=60).mean().values)
        for i in range(n):
            if not bad[i]: rows.append((i, z[i, k], u[i, k], rr[i] / sg[i]))
    D6 = pd.DataFrame(rows, columns=["i", "z0", "u0", "z1"]); D6 = D6[np.isfinite(D6).all(1)]
    R["H1.6"] = test("H1.6", D6.z1.values, X1(D6), D6.i.values, 2, cols, rng)

    # ---- H2 open -> rest of day
    rod = lp[:, 390] - lp[:, 30]
    sg = np.sqrt(pd.Series(rod ** 2).shift(1).rolling(60, min_periods=60).mean().values)
    O2 = pd.DataFrame({"i": np.arange(n), "z0": z[:, 0], "u0": u[:, 0], "z1": rod / sg, "pre": pre})
    O2 = O2[~bad & np.isfinite(O2[["z0", "u0", "z1"]]).all(1)]
    R["H2.1"] = test("H2.1", O2.z1.values, X1(O2), O2.i.values, 2, cols, rng)
    R["H2.2"] = test("H2.2", O2.z1.values, X1(O2), O2.i.values, 1, cols, rng, bootstrap=False)
    D = O2[~O2.pre]; R["H2.3"] = test("H2.3", D.z1.values, X1(D), D.i.values, 2, cols, rng)

    fam = list(R.keys()); q, rej = bh([R[f]["p_one_sided"] for f in fam])
    for f, qq, rr in zip(fam, q, rej): R[f]["bh_q"] = round(float(qq), 4); R[f]["bh_reject_q10"] = bool(rr)

    # ---- placebos (H1.1 coefficient)
    def c_of(D, u_col, y_col):
        b, *_ = np.linalg.lstsq(np.c_[np.ones(len(D)), D.z0, D.z0 * u_col, u_col], y_col, rcond=None); return b[2]
    pl1, pl2 = [], []
    for _ in range(PLACEBO):
        us = T.groupby("k").u0.transform(lambda s: s.sample(frac=1, random_state=int(rng.integers(1e9))).values)
        pl1.append(c_of(T, us.values, T.z1.values))
        ys = T.groupby("k").z1.transform(lambda s: s.sample(frac=1, random_state=int(rng.integers(1e9))).values)
        pl2.append(c_of(T, T.u0.values, ys.values))
    obs = R["H1.1"]["est"]
    out["placebo"] = {"P1_shuffled_volume": {"mean": round(float(np.mean(pl1)), 4), "sd": round(float(np.std(pl1)), 4),
                                             "share_le_obs": float(np.mean(np.array(pl1) <= obs))},
                      "P2_shuffled_target": {"mean": round(float(np.mean(pl2)), 4), "sd": round(float(np.std(pl2)), 4),
                                             "share_le_obs": float(np.mean(np.array(pl2) <= obs))}}
    print("placebo", out["placebo"])

    # ---- per year
    py = {}
    for y, D in T.groupby("yr"):
        b, se, _ = cl_fit(D.z1.values, X1(D), D.i.values)
        Dh = D[D.u0 > cuts[1]]; bh_, seh, _ = cl_fit(Dh.z1.values, np.c_[np.ones(len(Dh)), Dh.z0], Dh.i.values)
        py[y] = {"c": round(float(b[2]), 4), "t": round(float(b[2] / se[2]), 2), "b": round(float(b[1]), 4),
                 "top_tercile_slope": round(float(bh_[1]), 4)}
    out["per_year"] = py; print("per year", py)
    out["per_pair_k"] = {}
    for k, D in T.groupby("k"):
        b, se, _ = cl_fit(D.z1.values, X1(D), D.i.values)
        out["per_pair_k"][int(k)] = {"b": round(float(b[1]), 4), "c": round(float(b[2]), 4), "t_c": round(float(b[2] / se[2]), 2)}
    print("per k", out["per_pair_k"])

    # ---- trade translation: fade top-tercile-volume buckets with |z| > 1
    flat = u.copy(); cutk = np.full(u.shape, np.nan)
    for k in range(13):
        cutk[:, k] = pd.Series(flat[:, k]).shift(1).rolling(250, min_periods=120).quantile(2 / 3).values
    trades = []
    for i in range(n):
        if bad[i]: continue
        for k in range(12):
            if not (np.isfinite(z[i, k]) and np.isfinite(cutk[i, k]) and np.isfinite(F["sig"][i, k + 1])): continue
            if u[i, k] <= cutk[i, k] or abs(z[i, k]) <= 1: continue
            side = -np.sign(r[i, k]); a = 30 * (k + 1); bb = a + 30
            ent = B["O"][i, a] + side * TICK; risk = F["sig"][i, k + 1] * ent; stop = ent - side * risk
            ex = B["C"][i, bb - 1]; hit = False
            for t in range(a, bb):
                if (side > 0 and B["L"][i, t] <= stop) or (side < 0 and B["H"][i, t] >= stop):
                    ex = stop - side * TICK; hit = True; break
            gross = side * (B["C"][i, bb - 1] - B["O"][i, a]) if not hit else side * (stop - B["O"][i, a])
            net = side * (ex - ent) - COMM
            trades.append((i, k, S.session.iloc[i][:4], gross / risk, net / risk, hit))
    TR = pd.DataFrame(trades, columns=["i", "k", "yr", "Rg", "Rn", "stop"])
    sess = TR.groupby("i")[["Rn", "Rg"]].agg(["sum", "count"])
    sn, cnt = sess[("Rn", "sum")].values, sess[("Rn", "count")].values; bs = []
    for _ in range(REPS):
        ix = rng.integers(0, len(sn), len(sn)); bs.append(sn[ix].sum() / cnt[ix].sum())
    out["trade"] = {"n_trades": int(len(TR)), "trades_per_year": round(len(TR) / 8, 1),
                    "mean_R_gross": round(float(TR.Rg.mean()), 4), "mean_R_net": round(float(TR.Rn.mean()), 4),
                    "ci95_net_session_boot": [round(float(v), 4) for v in np.percentile(bs, [2.5, 97.5])],
                    "stop_rate": round(float(TR.stop.mean()), 3),
                    "by_year_net": {y: round(float(v), 4) for y, v in TR.groupby("yr").Rn.mean().items()}}
    print("trade", out["trade"])
    json.dump(out, open(os.path.join(K, "research_out", "volume_reversal_2014_21.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
