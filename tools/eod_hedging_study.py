"""tools/eod_hedging_study.py - deep research 2026-12-10 (area 1, option-hedging flows into the cash close).

Pre-registered in knowledge/research_notes/2026-12-10-option-hedging-flows.md (Part A, committed before any outcome).
DISCOVERY DATA ONLY: NQ sessions 2014-01-03 .. 2021-12-31 (hard-coded; 2022+ is never read into the tests).
  H1  rest-of-day return (prev close -> 14:30 CT) predicts the last 30 minutes (14:30 -> 15:00 CT)
  H2  the slope is larger when dealers are short gamma (previous-close gamma readings)
  H3  cost realism of the sign trade 14:30 -> 15:00
Output: knowledge/research_out/eod_hedging_2014_21.json.  Run: python tools/eod_hedging_study.py [--reps 2000]"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = os.path.join(HERE, "knowledge"); sys.path.insert(0, HERE)
END = "2021-12-31"
REPS = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 2000
COST_PTS = 0.25 + 2 * 0.25          # commission + 1 tick in + 1 tick out (market orders)


def prev_reading(sessions, f, cols, date_col="date"):
    """Value of `cols` from the latest row dated strictly BEFORE each session (known at the previous close)."""
    X = pd.read_csv(f, parse_dates=[date_col]).sort_values(date_col).drop_duplicates(date_col, keep="last")
    left = pd.DataFrame({"session": pd.to_datetime(sessions)}).reset_index()
    out = pd.merge_asof(left.sort_values("session"), X[[date_col] + cols].rename(columns={date_col: "d"}),
                        left_on="session", right_on="d", allow_exact_matches=False).sort_values("index")
    return out[cols].reset_index(drop=True)


def build():
    import strategy_lab as S
    D = S.data("NQ"); M = D["M"]
    keep = (pd.to_datetime(M.session) <= END).values
    O, C, V = D["O"][keep], D["C"][keep], D["V"][keep]; M = M[keep].reset_index(drop=True)
    n = len(M); sym = M.sym.values
    prev = np.r_[np.nan, C[:-1, 389]]; prev[1:][sym[1:] != sym[:-1]] = np.nan          # rolls dropped
    v30 = V[:, 360:390].sum(1); med20 = pd.Series(v30).shift(1).rolling(20, min_periods=10).median().values
    early = v30 < 0.10 * med20
    T = pd.DataFrame({"session": M.session, "year": pd.to_datetime(M.session).dt.year, "s": M.ewma_sd.values,
                      "px": C[:, 359], "L30": np.log(C[:, 389] / C[:, 359]), "ROD": np.log(C[:, 359] / prev),
                      "FH": np.log(C[:, 29] / prev), "OD": np.log(C[:, 359] / O[:, 0]), "ON": np.log(O[:, 0] / prev),
                      "P12": np.log(C[:, 209] / prev), "P12y": np.log(C[:, 239] / C[:, 209]),
                      "P1330": np.log(C[:, 299] / prev), "P1330y": np.log(C[:, 329] / C[:, 299]),
                      "pts": C[:, 389] - O[:, 360], "early": early})
    T = T.join(prev_reading(M.session, os.path.join(HERE, "gex_history.csv"), ["gexn"]))
    T = T.join(prev_reading(M.session, os.path.join(HERE, "brain_memory.csv"), ["gex_rank"]))
    T = T.join(prev_reading(M.session, os.path.join(K, "options_pack.csv"), ["gex_near7", "atm30"]))
    T["sig_pts"] = np.sqrt(pd.Series(T.L30 ** 2).shift(1).rolling(60, min_periods=40).mean()) * T.px   # causal 1R
    return T[~T.early].reset_index(drop=True), int(early.sum())


def ols(y, X):
    X = np.column_stack([np.ones(len(y))] + list(X)); b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return b, X, y - X @ b


def nw_se(X, e, lags=5):
    n = len(e); XtXi = np.linalg.inv(X.T @ X); u = X * e[:, None]; Sm = u.T @ u
    for l in range(1, lags + 1):
        w = 1 - l / (lags + 1); G = u[l:].T @ u[:-l]; Sm += w * (G + G.T)
    return np.sqrt(np.diag(XtXi @ Sm @ XtXi))


def block_idx(n, rng, block=5):
    """Stationary block bootstrap indices (geometric blocks, mean length `block`), vectorised."""
    new = rng.random(n) < 1 / block; new[0] = True
    g = np.cumsum(new) - 1; starts = rng.integers(n, size=g[-1] + 1)
    pos = np.arange(n); first = np.maximum.accumulate(np.where(new, pos, 0))
    return (starts[g] + pos - first) % n


def fit(y, X, coef=1, reps=REPS, seed=0, perm_X=None):
    """Slope `coef`, NW t (+ one-sided normal p), block-bootstrap 95% CI, permutation p (one-sided, > 0).
    perm_X=None shuffles y against X; else perm_X(p) returns the regressors rebuilt from a permuted moderator
    (H2: shuffle the gamma label S across sessions, then recompute z_ROD*S).
    Caveat: shuffling y ignores volatility clustering (high-vol targets get paired with low-vol predictors), so that
    null is too narrow for raw returns; the bootstrap CI and the NW p are the primary inference."""
    y = np.asarray(y, float); X = [np.asarray(x, float) for x in X]
    b, XX, e = ols(y, X); se = nw_se(XX, e); rng = np.random.default_rng(seed); n = len(y)
    boot = np.empty(reps); perm = np.empty(reps)
    for r in range(reps):
        i = block_idx(n, rng); boot[r] = ols(y[i], [x[i] for x in X])[0][coef]
        if perm_X is None:
            perm[r] = ols(y[rng.permutation(n)], X)[0][coef]
        else:
            perm[r] = ols(y, perm_X(rng.permutation(n)))[0][coef]
    from statistics import NormalDist
    return {"b": float(b[coef]), "nw_t": float(b[coef] / se[coef]), "nw_p": float(1 - NormalDist().cdf(b[coef] / se[coef])), "ci95": [float(np.quantile(boot, .025)), float(np.quantile(boot, .975))],
            "perm_p": float((np.sum(perm >= b[coef]) + 1) / (reps + 1)), "n": int(n)}


def bh(ps, q=0.05):
    ps = np.asarray(ps); m = len(ps); o = np.argsort(ps); adj = np.empty(m)
    run = 1.0
    for k in range(m - 1, -1, -1):
        run = min(run, ps[o[k]] * m / (k + 1)); adj[o[k]] = run
    return adj


def spearman(a, b):
    ra, rb = pd.Series(a).rank().values, pd.Series(b).rank().values
    return float(np.corrcoef(ra, rb)[0, 1])


def main():
    T, n_early = build()
    z = lambda c: (T[c] / T.s).values
    base = T.dropna(subset=["L30", "ROD", "s"]).copy()
    assert pd.to_datetime(base.session).max() <= pd.Timestamp(END)
    out = {"window": [str(T.session.iloc[0]), str(T.session.iloc[-1])], "sessions": int(len(base)),
           "early_close_dropped": n_early, "rolls_dropped": int(T.ROD.isna().sum()), "reps": REPS, "tests": {}}
    tests = out["tests"]; pfam = {}

    # ---------------- H1
    for name in ("ROD", "FH", "OD", "ON"):
        d = T.dropna(subset=["L30", name, "s"])
        r = fit((d.L30 / d.s).values, [(d[name] / d.s).values], seed=1)
        r["per_year"] = {int(y): float(ols((g.L30 / g.s).values, [(g[name] / g.s).values])[0][1]) for y, g in d.groupby("year")}
        r["years_pos"] = int(sum(v > 0 for v in r["per_year"].values())); tests[f"H1_{name}_z"] = r; pfam[f"H1_{name}_z"] = r["nw_p"]
    d = base; r = fit(d.L30.values, [d.ROD.values], seed=2)
    r["per_year"] = {int(y): float(ols(g.L30.values, [g.ROD.values])[0][1]) for y, g in d.groupby("year")}
    r["years_pos"] = int(sum(v > 0 for v in r["per_year"].values())); tests["H1_ROD_raw"] = r; pfam["H1_ROD_raw"] = r["nw_p"]
    py = tests["H1_ROD_z"]["per_year"]; tests["H1_ROD_z"]["year_trend_spearman"] = spearman(list(py), list(py.values()))
    for nm, x, y in (("placebo_1200", "P12", "P12y"), ("placebo_1330", "P1330", "P1330y")):
        d = T.dropna(subset=[x, y, "s"]); tests[nm] = fit((d[y] / d.s).values, [(d[x] / d.s).values], seed=3)

    # ---------------- H2
    d = base.dropna(subset=["gexn", "gex_rank", "gex_near7", "atm30"]).copy()
    zR, zL = (d.ROD / d.s).values, (d.L30 / d.s).values
    atm_med = float(d.atm30.median()); hv = (d.atm30 > atm_med).astype(float).values
    shorts = {"a_gexn_neg": (d.gexn < 0).astype(float).values, "b_1_minus_rank": (1 - d.gex_rank).values,
              "c_near7_neg": (d.gex_near7 < 0).astype(float).values}
    for nm, Sx in shorts.items():
        r = fit(zL, [zR, zR * Sx, Sx], coef=2, seed=4, perm_X=lambda p, Sx=Sx: [zR, zR * Sx[p], Sx[p]]); r["share_short"] = float(np.mean(Sx > 0.5)) if nm != "b_1_minus_rank" else None
        tests["H2_" + nm] = r; pfam["H2_" + nm] = r["nw_p"]
    Sx = shorts["a_gexn_neg"]
    r = fit(zL, [zR, zR * Sx, Sx, zR * hv, hv], coef=2, seed=5, perm_X=lambda p: [zR, zR * Sx[p], Sx[p], zR * hv, hv]); tests["H2_d_gexn_neg_volctl"] = r; pfam["H2_d_gexn_neg_volctl"] = r["nw_p"]
    q = pd.qcut(d.gex_rank, 5, labels=False).values
    qs = [float(ols(zL[q == k], [zR[q == k]])[0][1]) for k in range(5)]
    tests["H2_rank_quintile_slopes"] = {"slopes_low_to_high_gamma": qs, "spearman": spearman(range(5), qs), "n_per_q": [int((q == k).sum()) for k in range(5)]}
    tests["H2_split_slopes"] = {"gexn<0": float(ols(zL[Sx > .5], [zR[Sx > .5]])[0][1]), "gexn>=0": float(ols(zL[Sx < .5], [zR[Sx < .5]])[0][1]),
                                "n_short": int((Sx > .5).sum()), "n_long": int((Sx < .5).sum())}

    # ---------------- FDR
    keys = list(pfam); adj = bh([pfam[k] for k in keys]); out["fdr_bh_on_nw_p"] = {k: float(a) for k, a in zip(keys, adj)}
    pp = [tests[k]["perm_p"] for k in keys]; out["fdr_bh_on_perm_p"] = {k: float(a) for k, a in zip(keys, bh(pp))}

    # ---------------- H3 (cost realism; reported for the primary predictor and the short-gamma subset)
    def strat(dd, label, seed):
        dd = dd.dropna(subset=["ROD", "pts", "sig_pts"]); dd = dd[np.sign(dd.ROD) != 0]
        side = np.sign(dd.ROD.values); gross = side * dd.pts.values; net = gross - COST_PTS; R = net / dd.sig_pts.values
        rng = np.random.default_rng(seed); n = len(R)
        boot = np.array([R[block_idx(n, rng)].mean() for _ in range(REPS)])
        plc = np.array([((rng.choice([-1, 1], n) * dd.pts.values - COST_PTS) / dd.sig_pts.values).mean() for _ in range(REPS)])
        se = float(boot.std(ddof=1)); from statistics import NormalDist
        yrs = pd.DataFrame({"y": dd.year.values, "R": R, "g": gross})
        return {"label": label, "trades": int(n), "gross_pts": float(gross.mean()), "net_pts": float(net.mean()),
                "net_R": float(R.mean()), "net_R_ci95": [float(np.quantile(boot, .025)), float(np.quantile(boot, .975))],
                "gross_R": float((gross / dd.sig_pts.values).mean()), "random_side_p": float((np.sum(plc >= R.mean()) + 1) / (REPS + 1)),
                "power_plus_0.05R": float(NormalDist().cdf(0.05 / se - 1.6449)) if se > 0 else None,
                "per_year_net_R": {int(k): float(v) for k, v in yrs.groupby("y").R.mean().items()},
                "per_year_gross_pts": {int(k): float(v) for k, v in yrs.groupby("y").g.mean().items()},
                "median_1R_pts": float(np.median(dd.sig_pts.values))}
    out["H3_all"] = strat(base, "sign(ROD) every session", 6)
    g = base.merge(d[["session"]].assign(short=Sx > .5), on="session", how="inner")
    out["H3_short_gamma"] = strat(g[g.short], "sign(ROD) only when gexn<0 (prev close)", 7)

    fn = os.path.join(K, "research_out", "eod_hedging_2014_21.json")
    json.dump(out, open(fn, "w"), indent=1); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
