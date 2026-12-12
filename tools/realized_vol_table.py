"""Realized-variance decomposition columns for knowledge/session_table.csv (deep research 2026-12-12, area 2).

Built only from NQ 1-minute bars 08:30-15:00 CT (knowledge/strat_bars.npz). The day's regular-session variance is split
into a CONTINUOUS (diffusive) part and a JUMP part with the bipower-variation test of Barndorff-Nielsen & Shephard
(2004/2006) in the ratio form of Huang & Tauchen (2005), and a walk-forward HAR-CJ forecast (Corsi 2009; Andersen,
Bollerslev & Diebold 2007) of the next session's realized volatility is formed from past sessions only.
Verdicts and numbers: knowledge/research_notes/2026-12-12-volatility-jumps-vrp.md.

Sampling: 5-minute log returns of the 08:30-15:00 CT path (first price = the 08:30 open), averaged over the 5 possible
5-minute grids (subsampling) to use all 1-minute bars while keeping microstructure noise low. Overnight is NOT included.

  y_rv_vol        OUTCOME regular-session realized vol, % (sqrt of 5-min realized variance x 100)
  y_cv_vol        OUTCOME continuous (diffusive) part of it, % (sqrt(RV - significant jump) x 100)
  y_jump_share    OUTCOME share of the session's realized variance that is a significant jump (0 on no-jump days)
  y_jump_day      OUTCOME 1 if the jump test rejects at 99.9% (ratio statistic z > 3.09 on the 08:30-anchored 5-min
                  grid), else 0; the jump SIZE is (subsampled RV - subsampled BV)+
  k_cv_vol5       mean continuous variance of the previous 5 sessions, as vol %  (known at the open)
  k_cv_vol22      mean continuous variance of the previous 22 sessions, as vol % (known at the open)
  k_harcj_vol     walk-forward HAR-CJ forecast of this session's y_rv_vol, % (log model, refit each session on all
                  PREVIOUS sessions, >= 250 needed; known at the open)
  k_rvfc_vol      same walk-forward model PLUS the options-implied next-day move (brain_memory l_impl of the previous
                  session's close). Best 2014-21 out-of-sample forecaster of the four tested (QLIKE 11% below HAR-CJ,
                  10% below implied-only); NaN where the previous close has no l_impl.
p_ copies (yesterday's y_) are made by test_engine.frame() automatically.
Run: python tools/realized_vol_table.py   (rewrites only these columns in session_table.csv; reads brain_memory.csv)"""
import math, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = os.path.join(HERE, "knowledge")
COLS = ["y_rv_vol", "y_cv_vol", "y_jump_share", "y_jump_day", "k_cv_vol5", "k_cv_vol22", "k_harcj_vol", "k_rvfc_vol"]
STEP, ZCRIT = 5, 3.090232306167813          # 5-minute returns; one-sided 99.9% normal quantile
MU1 = math.sqrt(2 / math.pi)
MU43 = 2 ** (2 / 3) * math.gamma(7 / 6) / math.gamma(0.5)


def measures(O, C):
    """Per session: RV, BV, TQ (subsampled 5-min, scaled to the full 78-return grid) and the jump ratio statistic.
    Row i uses only session i's own bars."""
    O, C = np.asarray(O, float), np.asarray(C, float)
    P = np.log(np.c_[O[:, :1], C])                       # 391 prices: 08:30 open, then each 1-minute close
    n_full = (P.shape[1] - 1) // STEP                    # 78
    RV = np.zeros(len(P)); BV = np.zeros(len(P)); TQ = np.zeros(len(P)); grid0 = None
    for o in range(STEP):
        r = np.diff(P[:, o::STEP], axis=1); n = r.shape[1]; a = np.abs(r); sc = n_full / n
        rv = sc * (r ** 2).sum(1)
        bv = sc * (n / (n - 1)) / MU1 ** 2 * (a[:, 1:] * a[:, :-1]).sum(1)
        tq = sc * n_full * (n / (n - 2)) * MU43 ** -3 * (a[:, 2:] ** (4 / 3) * a[:, 1:-1] ** (4 / 3) * a[:, :-2] ** (4 / 3)).sum(1)
        RV += rv; BV += bv; TQ += tq
        if o == 0: grid0 = (rv, bv, tq)
    RV, BV, TQ = RV / STEP, BV / STEP, TQ / STEP
    # The TEST uses the single 08:30-anchored grid: its asymptotic variance (theta/n) is for one grid; averaging the
    # 5 grids shrinks the noise in RV-BV and would make the standard statistic far too conservative.
    theta = MU1 ** -4 + 2 * MU1 ** -2 - 5
    rv0, bv0, tq0 = grid0
    with np.errstate(invalid="ignore", divide="ignore"):
        z = ((rv0 - bv0) / rv0) / np.sqrt(theta / n_full * np.maximum(1.0, tq0 / bv0 ** 2))
    jump = np.where(np.isfinite(z) & (z > ZCRIT), np.maximum(RV - BV, 0.0), 0.0)
    return pd.DataFrame({"rv": RV, "bv": BV, "tq": TQ, "z": z, "j": jump, "c": RV - jump})


def har_design(c, j, rv):
    """HAR-CJ regressors known at the END of session t (to forecast t+1), in logs:
    log C_t, log mean C_{t-4..t}, log mean C_{t-21..t}, log(1 + J_t / mean RV_{t-21..t})."""
    c, j, rv = (pd.Series(np.asarray(x, float)) for x in (c, j, rv))
    m22 = rv.rolling(22, min_periods=22).mean()
    return pd.DataFrame({"lc1": np.log(c), "lc5": np.log(c.rolling(5, min_periods=5).mean()),
                         "lc22": np.log(c.rolling(22, min_periods=22).mean()), "lj": np.log1p(j / m22)})


def walk_forward_harcj(meas, min_train=250, extra=None):
    """Forecast of log RV for session i from a regression fitted on sessions < i only (targets up to i-1).
    extra: optional (n,) or (n,k) regressors known at the CLOSE of session t (e.g. the options-implied move), used like
    the HAR terms to forecast session t+1."""
    X = har_design(meas.c, meas.j, meas.rv); y = np.log(meas.rv.values)
    if extra is not None:
        E = np.asarray(extra, float).reshape(len(y), -1)
        for k in range(E.shape[1]): X[f"x{k}"] = E[:, k]
    Xs = X.shift(1).values                                # regressors known at the open of session i
    ok = np.isfinite(Xs).all(1) & np.isfinite(y)
    out = np.full(len(y), np.nan)
    A = np.c_[np.ones(len(y)), np.nan_to_num(Xs)]
    XtX = np.zeros((A.shape[1], A.shape[1])); Xty = np.zeros(A.shape[1]); m = 0; resid = []
    for i in range(len(y)):
        if m >= min_train and ok[i]:
            b = np.linalg.lstsq(XtX, Xty, rcond=None)[0]; out[i] = A[i] @ b   # lstsq: a jump-free history is singular
        if ok[i]:                                         # session i's outcome joins the fit only after forecasting it
            XtX += np.outer(A[i], A[i]); Xty += A[i] * y[i]; m += 1
    return out


def compute(O, C, sessions, l_impl=None):
    """O, C: (n_sessions, 390) bars from 08:30 CT. y_ columns use session i only; k_ columns use sessions < i only.
    l_impl: optional log options-implied next-day move known at the close of each session (brain_memory l_impl)."""
    m = measures(O, C)
    cv = pd.Series(m.c.values)
    with np.errstate(invalid="ignore", divide="ignore"):
        share = np.where(m.rv > 0, m.j / m.rv, np.nan)
    fc = walk_forward_harcj(m)
    # log model forecasts E[log RV]; report it as a vol in %: exp(fc/2)*100 (median-type forecast, no bias correction)
    return pd.DataFrame({"session": list(sessions),
                         "y_rv_vol": np.sqrt(m.rv.values) * 100, "y_cv_vol": np.sqrt(m.c.values) * 100,
                         "y_jump_share": share, "y_jump_day": (m.j.values > 0).astype(float),
                         "k_cv_vol5": np.sqrt(cv.rolling(5, min_periods=5).mean().shift(1).values) * 100,
                         "k_cv_vol22": np.sqrt(cv.rolling(22, min_periods=22).mean().shift(1).values) * 100,
                         "k_harcj_vol": np.exp(fc / 2) * 100,
                         "k_rvfc_vol": (np.exp(walk_forward_harcj(m, extra=l_impl) / 2) * 100 if l_impl is not None
                                        else np.full(len(m), np.nan))})


def main():
    z = np.load(os.path.join(K, "strat_bars.npz")); M = pd.read_csv(os.path.join(K, "strat_sessions.csv"))
    B = pd.read_csv(os.path.join(HERE, "brain_memory.csv")).drop_duplicates("date", keep="last").set_index("date")
    out = compute(z["O"], z["C"], M.session.values, l_impl=B.l_impl.reindex(M.session.values).values)
    P = os.path.join(K, "session_table.csv"); T = pd.read_csv(P)
    T = T.drop(columns=[c for c in COLS if c in T]).merge(out, on="session", how="left")
    T.to_csv(P, index=False, float_format="%.5g")
    print({c: int(T[c].notna().sum()) for c in COLS})


if __name__ == "__main__":
    main()
