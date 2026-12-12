"""Deep research 2026-12-12 (area 2): jumps vs diffusion, implied vs realized, VRP -> returns. NQ 2014-2021 ONLY.
Pre-registration and results: knowledge/research_notes/2026-12-12-volatility-jumps-vrp.md.
Output: knowledge/research_out/vol_jump_vrp_2014_21.json.  Run: python tools/vol_jump_vrp_study.py"""
import json, os, sys
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = os.path.join(HERE, "knowledge")
sys.path.insert(0, os.path.join(HERE, "tools"))
import realized_vol_table as R

END, OOS_START, REPS, SEED = "2021-12-31", "2016-01-04", 2000, 20261212


def nw_ols(y, X, lags=10):
    """OLS with Newey-West (Bartlett) covariance. X includes the constant."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; n = len(y)
    XtXi = np.linalg.inv(X.T @ X); u = X * e[:, None]; S = u.T @ u
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1); G = u[L:].T @ u[:-L]; S += w * (G + G.T)
    V = XtXi @ S @ XtXi
    return b, np.sqrt(np.diag(V)), e


def nw_mean(d, lags=5):
    d = np.asarray(d, float); d = d[np.isfinite(d)]; n = len(d); e = d - d.mean(); s = e @ e / n
    for L in range(1, lags + 1):
        s += 2 * (1 - L / (lags + 1)) * (e[L:] @ e[:-L]) / n
    return d.mean(), np.sqrt(s / n)


def stat_boot_idx(n, rng, block=10):
    idx = np.empty(n, int); i = 0
    while i < n:
        s = rng.integers(n); L = rng.geometric(1 / block)
        for k in range(L):
            if i >= n: break
            idx[i] = (s + k) % n; i += 1
    return idx


def boot_coef(y, X, j, rng, reps=REPS):
    out = np.empty(reps); n = len(y)
    for r in range(reps):
        ii = stat_boot_idx(n, rng); out[r] = np.linalg.lstsq(X[ii], y[ii], rcond=None)[0][j]
    return np.percentile(out, [2.5, 97.5]).tolist()


def boot_mean(d, rng, reps=REPS):
    d = np.asarray(d, float); n = len(d); out = np.empty(reps)
    for r in range(reps):
        out[r] = d[stat_boot_idx(n, rng)].mean()
    return np.percentile(out, [2.5, 97.5]).tolist()


def p_one(t, sign):          # one-sided p for "coefficient has sign `sign`"
    return float(stats.norm.sf(sign * t))


def walk_forward(y, X, start_mask):
    """Expanding OLS: forecast row i from rows < i with finite data; also returns the in-sample residual variance."""
    y = np.asarray(y, float); A = np.c_[np.ones(len(y)), np.asarray(X, float)]
    ok = np.isfinite(y) & np.isfinite(A).all(1); fc = np.full(len(y), np.nan); s2 = np.full(len(y), np.nan)
    p = A.shape[1]; XtX = np.zeros((p, p)); Xty = np.zeros(p); yy = 0.0; m = 0
    for i in range(len(y)):
        if start_mask[i] and ok[i] and m > 2 * p:
            b = np.linalg.solve(XtX, Xty); fc[i] = A[i] @ b
            s2[i] = (yy - 2 * b @ Xty + b @ XtX @ b) / (m - p)
        if ok[i]:
            XtX += np.outer(A[i], A[i]); Xty += A[i] * y[i]; yy += y[i] ** 2; m += 1
    return fc, s2


def qlike(lrv, fc, s2):
    F = np.exp(fc + s2 / 2); x = np.exp(lrv) / F
    return x - np.log(x) - 1


def dm(lossA, lossB, rng):
    """Model B better than A? d = A - B > 0. Returns mean, NW t, one-sided p, bootstrap CI, per-year means."""
    d = np.asarray(lossA) - np.asarray(lossB)
    m, se = nw_mean(d)
    return {"mean_gain": m, "t": m / se, "p": p_one(m / se, 1), "ci": boot_mean(d, rng),
            "rel_gain_pct": 100 * m / np.nanmean(lossA)}


def build():
    z = np.load(os.path.join(K, "strat_bars.npz")); M = pd.read_csv(os.path.join(K, "strat_sessions.csv"))
    keep = (M.session <= END).values
    O, C = z["O"][keep], z["C"][keep]; M = M[keep].reset_index(drop=True)
    m = R.measures(O, C)
    D = pd.DataFrame({"session": M.session, "sym": M.sym, "rv": m.rv, "bv": m.bv, "j": m.j, "c": m.c,
                      "close": C[:, -1]})
    D["lrv"] = np.log(D.rv); D["JS"] = D.j / D.rv; D["RJ"] = (D.rv - D.bv) / D.rv
    D["lrv5"] = np.log(D.rv.rolling(5).mean()); D["lrv22"] = np.log(D.rv.rolling(22).mean())
    H = R.har_design(D.c, D.j, D.rv); D = pd.concat([D, H], axis=1)
    # next-session targets
    D["y_lrv"] = D.lrv.shift(-1); D["next_session"] = D.session.shift(-1)
    same = D.sym.shift(-1) == D.sym
    D["y_ret"] = np.where(same, (D.close.shift(-1) / D.close - 1) * 100, np.nan)
    T = pd.read_csv(os.path.join(K, "session_table.csv"), usecols=["session", "k_red_session", "k_red_any", "k_fomc_day"])
    T = T.drop_duplicates("session").set_index("session")
    D["E_today"] = ((T.k_red_session.reindex(D.session).fillna(0).values > 0) |
                    (T.k_fomc_day.reindex(D.session).fillna(0).values > 0)).astype(float)
    D["E_next"] = ((T.k_red_any.reindex(D.next_session).fillna(0).values > 0) |
                   (T.k_fomc_day.reindex(D.next_session).fillna(0).values > 0)).astype(float)
    B = pd.read_csv(os.path.join(HERE, "brain_memory.csv"), parse_dates=["date"]).drop_duplicates("date", keep="last")
    B["session"] = B.date.dt.strftime("%Y-%m-%d"); B["next_date"] = B.date + pd.to_timedelta(B.gap_days, unit="D")
    B = B.set_index("session")
    for c in ("l_impl", "l_rng", "l_rng5", "l_rng20", "y_rng"):
        D[c] = B[c].reindex(D.session).values
    nd = B.next_date.reindex(D.session).dt.strftime("%Y-%m-%d").values
    D["brain_ok"] = nd == D.next_session.values           # brain's next day is the next NQ session
    for c in ("l_impl", "l_rng", "l_rng5", "l_rng20", "y_rng"):
        D.loc[~D.brain_ok, c] = np.nan
    D["l_impl_stale"] = D.l_impl.shift(22)
    D["y_lrng"] = np.log(D.y_rng)
    D["yr"] = D.session.str[:4]
    return D, O, C


def main():
    rng = np.random.default_rng(SEED); D, O0, C0 = build(); res = {"n_sessions": int(len(D))}
    HAR = ["lrv1", "lrv5", "lrv22"]; D["lrv1"] = D.lrv
    CJ = ["lc1", "lc5", "lc22", "lj"]
    tests = {}

    # ---------------- H1a / H1b / H1d (in-sample 2014-21)
    def insample(cols, focus, sign, name, extra_mask=None):
        S = D.dropna(subset=cols + ["y_lrv"]); y = S.y_lrv.values; X = np.c_[np.ones(len(S)), S[cols].values]
        b, se, _ = nw_ols(y, X); j = cols.index(focus) + 1
        per = {}
        for yr, g in S.groupby("yr"):
            Xg = np.c_[np.ones(len(g)), g[cols].values]
            per[yr] = float(np.linalg.lstsq(Xg, g.y_lrv.values, rcond=None)[0][j]) if g[focus].abs().sum() > 0 else None
        r = {"n": int(len(S)), "coef": float(b[j]), "t": float(b[j] / se[j]), "p": p_one(b[j] / se[j], sign),
             "ci": boot_coef(y, X, j, rng), "b": dict(zip(["const"] + cols, b.round(4).tolist())), "per_year": per,
             "years_right_sign": int(sum(1 for v in per.values() if v is not None and np.sign(v) == sign)),
             "years_with_data": int(sum(1 for v in per.values() if v is not None))}
        tests[name] = r; return S, r

    S1, r1 = insample(HAR + ["JS"], "JS", -1, "H1a_jumpshare")
    # placebo: permute JS within RV deciles
    dec = pd.qcut(S1.lrv1, 10, labels=False).values; y = S1.y_lrv.values; base = S1[HAR].values
    null = np.empty(500)
    for r in range(500):
        js = S1.JS.values.copy()
        for q in range(10):
            ii = np.where(dec == q)[0]; js[ii] = js[rng.permutation(ii)]
        null[r] = np.linalg.lstsq(np.c_[np.ones(len(y)), base, js], y, rcond=None)[0][-1]
    r1["placebo_perm_p"] = float((null <= r1["coef"]).mean()); r1["placebo_null_sd"] = float(null.std())
    insample(HAR + ["RJ"], "RJ", -1, "H1b_relative_jump")
    D["JSxE"] = D.JS * D.E_today
    _, r4 = insample(HAR + ["JS", "JSxE"], "JSxE", -1, "H1d_event_jumps")
    r4["event_jump_days"] = int(((D.JS > 0) & (D.E_today > 0)).sum()); r4["jump_days"] = int((D.JS > 0).sum())
    insample(CJ + ["l_impl"], "l_impl", +1, "H2a_implied_in_harcj")

    # ---------------- OOS forecasts
    start = (D.session >= OOS_START).values
    F = {}
    for name, cols in {"HAR": HAR, "HARCJ": CJ, "HARCJ_IV": CJ + ["l_impl"], "IV": ["l_impl"],
                       "HARCJ_IVstale": CJ + ["l_impl_stale"], "HAR_JS": HAR + ["JS"]}.items():
        F[name] = walk_forward(D.y_lrv.values, D[cols].values, start)
    common = np.isfinite(D.y_lrv.values) & start
    for k in F: common &= np.isfinite(F[k][0])
    res["oos_n"] = int(common.sum())
    L = {k: qlike(D.y_lrv.values[common], F[k][0][common], F[k][1][common]) for k in F}
    MSE = {k: (D.y_lrv.values[common] - F[k][0][common]) ** 2 for k in F}
    yrs = D.yr.values[common]

    def oos(a, b, name):
        r = dm(L[a], L[b], rng); r["log_mse_gain"] = dm(MSE[a], MSE[b], rng)
        dd = L[a] - L[b]; r["per_year"] = {y_: float(dd[yrs == y_].mean()) for y_ in sorted(set(yrs))}
        r["years_right_sign"] = int(sum(v > 0 for v in r["per_year"].values()))
        r["mean_qlike"] = {a: float(L[a].mean()), b: float(L[b].mean())}; tests[name] = r; return r
    oos("HAR", "HARCJ", "H1c_oos_harcj_vs_har")
    tests["H1c_oos_harcj_vs_har"]["also_HAR_JS_vs_HAR"] = dm(L["HAR"], L["HAR_JS"], rng)
    oos("HARCJ", "HARCJ_IV", "H2b_oos_iv_adds_to_harcj")
    oos("IV", "HARCJ_IV", "H2c_oos_realized_adds_to_iv")
    pl = dm(L["HARCJ"], L["HARCJ_IVstale"], rng); tests["H2b_oos_iv_adds_to_harcj"]["placebo_stale_iv"] = pl

    # H2d: Volta's range inputs + realized block, target log y_rng
    A = ["l_impl", "l_rng", "l_rng5", "l_rng20"]
    fa = walk_forward(D.y_lrng.values, D[A].values, start)[0]; fb = walk_forward(D.y_lrng.values, D[A + CJ].values, start)[0]
    ok = start & np.isfinite(fa) & np.isfinite(fb) & np.isfinite(D.y_lrng.values)
    ea = (D.y_lrng.values[ok] - fa[ok]) ** 2; eb = (D.y_lrng.values[ok] - fb[ok]) ** 2
    r = dm(ea, eb, rng); dd = ea - eb; yy = D.yr.values[ok]
    r["per_year"] = {y_: float(dd[yy == y_].mean()) for y_ in sorted(set(yy))}
    r["years_right_sign"] = int(sum(v > 0 for v in r["per_year"].values())); r["n"] = int(ok.sum())
    r["rmse_log_range"] = {"A_volta_inputs": float(np.sqrt(ea.mean())), "B_plus_realized": float(np.sqrt(eb.mean()))}
    tests["H2d_oos_realized_adds_to_volta_range"] = r

    # H2e: scheduled-event under-forecast
    e = D.E_next.values[common]; resid = D.y_lrv.values[common] - F["HARCJ"][0][common]
    resid_iv = D.y_lrv.values[common] - F["HARCJ_IV"][0][common]
    diff = resid[e > 0].mean() - resid[e == 0].mean()
    se = np.sqrt(resid[e > 0].var(ddof=1) / (e > 0).sum() + resid[e == 0].var(ddof=1) / (e == 0).sum())
    bs = []
    for _ in range(REPS):
        ii = stat_boot_idx(len(e), rng); ee, rr = e[ii], resid[ii]; bs.append(rr[ee > 0].mean() - rr[ee == 0].mean())
    tests["H2e_event_underforecast"] = {"diff_log": float(diff), "t": float(diff / se), "p": p_one(diff / se, 1),
        "ci": np.percentile(bs, [2.5, 97.5]).tolist(), "n_event": int((e > 0).sum()), "n_other": int((e == 0).sum()),
        "diff_after_iv": float(resid_iv[e > 0].mean() - resid_iv[e == 0].mean()),
        "per_year": {y_: float(resid[(yrs == y_) & (e > 0)].mean() - resid[(yrs == y_) & (e == 0)].mean()) for y_ in sorted(set(yrs))}}
    tests["H2e_event_underforecast"]["years_right_sign"] = int(sum(v > 0 for v in tests["H2e_event_underforecast"]["per_year"].values()))

    # ---------------- H3: VRP -> returns
    D["vrp"] = D.l_impl - 0.5 * F["HARCJ"][0]
    S = D[start & np.isfinite(D.vrp.values) & np.isfinite(D.y_ret.values)].copy()
    S["vz"] = (S.vrp - S.vrp.mean()) / S.vrp.std()
    b, se, _ = nw_ols(S.y_ret.values, np.c_[np.ones(len(S)), S.vz.values], lags=5)
    X = np.c_[np.ones(len(S)), S.vz.values]
    nullb = np.empty(REPS); n = len(S); blocks = [np.arange(i, min(i + 20, n)) for i in range(0, n, 20)]
    for r_ in range(REPS):
        perm = np.concatenate([blocks[k] for k in rng.permutation(len(blocks))])
        nullb[r_] = np.linalg.lstsq(np.c_[np.ones(n), S.vz.values[perm]], S.y_ret.values, rcond=None)[0][1]
    per = {yr: float(np.polyfit(g.vz, g.y_ret, 1)[0]) for yr, g in S.groupby("yr")}
    tests["H3a_vrp_next_day"] = {"n": int(n), "slope_pct_per_sd": float(b[1]), "t": float(b[1] / se[1]),
        "p": p_one(b[1] / se[1], 1), "ci": boot_coef(S.y_ret.values, X, 1, rng), "corr": float(np.corrcoef(S.vz, S.y_ret)[0, 1]),
        "placebo_block_perm_p": float((nullb >= b[1]).mean()), "per_year": per,
        "years_right_sign": int(sum(v > 0 for v in per.values()))}
    # 5-session non-overlapping (same-contract chained daily returns)
    S5 = S.iloc[::5].copy(); fwd = []
    allret = D.y_ret.values; pos = {s: i for i, s in enumerate(D.session)}
    for s in S5.session:
        i = pos[s]; seg = allret[i:i + 5]; fwd.append(np.nansum(seg) if np.isfinite(seg).sum() >= 4 else np.nan)
    S5["f5"] = fwd; S5 = S5.dropna(subset=["f5"])
    b5, se5, _ = nw_ols(S5.f5.values, np.c_[np.ones(len(S5)), S5.vz.values], lags=2)
    per5 = {yr: float(np.polyfit(g.vz, g.f5, 1)[0]) for yr, g in S5.groupby("yr")}
    tests["H3b_vrp_next_5d"] = {"n": int(len(S5)), "slope_pct_per_sd": float(b5[1]), "t": float(b5[1] / se5[1]),
        "p": p_one(b5[1] / se5[1], 1), "ci": boot_coef(S5.f5.values, np.c_[np.ones(len(S5)), S5.vz.values], 1, rng),
        "corr": float(np.corrcoef(S5.vz, S5.f5)[0, 1]), "per_year": per5, "years_right_sign": int(sum(v > 0 for v in per5.values()))}

    # ---------------- BH over the 11-test family
    fam = ["H1a_jumpshare", "H1b_relative_jump", "H1c_oos_harcj_vs_har", "H1d_event_jumps", "H2a_implied_in_harcj",
           "H2b_oos_iv_adds_to_harcj", "H2c_oos_realized_adds_to_iv", "H2d_oos_realized_adds_to_volta_range",
           "H2e_event_underforecast", "H3a_vrp_next_day", "H3b_vrp_next_5d"]
    p = np.array([tests[k]["p"] for k in fam]); o = np.argsort(p); q = np.empty(len(p)); prev = 1.0
    for rank in range(len(p) - 1, -1, -1):
        i = o[rank]; prev = min(prev, p[i] * len(p) / (rank + 1)); q[i] = prev
    for k, qq in zip(fam, q): tests[k]["bh_q"] = float(qq)
    res["tests"] = tests

    # ---------------- EXPLORATORY (post-hoc, added after seeing H1-H3; NOT in the FDR family; logged for the count)
    X = {}
    D["lbv1"] = np.log(D.bv); D["lbv5"] = np.log(D.bv.rolling(5).mean()); D["lbv22"] = np.log(D.bv.rolling(22).mean())
    D["lrpv1"] = 2 * np.log(np.abs(np.diff(np.log(np.c_[O0[:, :1], C0])[:, ::5], axis=1)).sum(1))   # (sum |r_5m|)^2, log
    extra = {"HAR_BV": ["lbv1", "lbv5", "lbv22"], "HAR_RPV": ["lrpv1", "lrv5", "lrv22"],
             "HARCJ_IV_E": CJ + ["l_impl", "E_next"]}
    for name, cols in extra.items():
        f, s2_ = walk_forward(D.y_lrv.values, D[cols].values, start); F[name] = (f, s2_)
    ok = common & np.isfinite(F["HAR_BV"][0]) & np.isfinite(F["HAR_RPV"][0]) & np.isfinite(F["HARCJ_IV_E"][0])
    Lx = {k: qlike(D.y_lrv.values[ok], F[k][0][ok], F[k][1][ok]) for k in ["HAR", "HAR_BV", "HAR_RPV", "HARCJ_IV", "HARCJ_IV_E"]}
    X["X1_har_bipower_vs_har"] = dm(Lx["HAR"], Lx["HAR_BV"], rng)
    X["X2_har_powervar_vs_har"] = dm(Lx["HAR"], Lx["HAR_RPV"], rng)
    X["X3_event_dummy_adds_to_harcj_iv"] = dm(Lx["HARCJ_IV"], Lx["HARCJ_IV_E"], rng)
    # X4: VRP level - options-implied next-day variance vs realized next-day QQQ squared return (brain y_r), 2014-21
    Bm = pd.read_csv(os.path.join(HERE, "brain_memory.csv"), parse_dates=["date"])
    Bm = Bm[Bm.date <= END].dropna(subset=["l_impl", "y_r"])
    iv_var = (np.exp(Bm.l_impl) / np.sqrt(2 / np.pi)) ** 2; rv_ = Bm.y_r ** 2
    X["X4_vrp_level"] = {"n": int(len(Bm)), "mean_implied_var_over_realized_sq_ret": float(iv_var.mean() / rv_.mean()),
                         "median_abs_move_over_implied_move": float((Bm.y_r.abs() / np.exp(Bm.l_impl)).median()),
                         "share_days_abs_move_below_implied": float((Bm.y_r.abs() < np.exp(Bm.l_impl)).mean())}
    res["exploratory"] = X
    print("EXPLORATORY", json.dumps(X, default=float))
    res["descriptive"] = {"jump_days": int((D.JS > 0).sum()), "jump_var_share": float(D.j.sum() / D.rv.sum()),
                          "median_rth_vol_pct": float(np.sqrt(D.rv).median() * 100)}
    os.makedirs(os.path.join(K, "research_out"), exist_ok=True)
    json.dump(res, open(os.path.join(K, "research_out", "vol_jump_vrp_2014_21.json"), "w"), indent=1, default=float)
    for k in fam:
        t = tests[k]; main_ = t.get("coef", t.get("mean_gain", t.get("diff_log", t.get("slope_pct_per_sd"))))
        print(f"{k:42s} est {main_:+.5f}  t {t['t']:+.2f}  p {t['p']:.4f}  q {t['bh_q']:.3f}  CI {np.round(t['ci'], 5).tolist()}  "
              f"yrs {t.get('years_right_sign')}")
    print(json.dumps({k: {kk: v for kk, v in tests[k].items() if kk not in ("ci",)} for k in fam}, indent=0, default=float)[:6000])


if __name__ == "__main__":
    main()
