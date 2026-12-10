"""End-of-day hedging-flow columns for knowledge/session_table.csv (deep research 2026-12-10, area 1).

Built only from NQ 1-minute bars 08:30-15:00 CT (knowledge/strat_bars.npz). Mechanism behind them: short-gamma dealers
and leveraged ETFs must trade WITH the day's move near the cash close, so the close should continue the move from the
previous close to 14:30 CT (Baltussen et al. 2021; Cheng & Madhavan 2009). The 2014-21 discovery verdict is NOT
SUPPORTED (knowledge/research_notes/2026-12-10-option-hedging-flows.md): these columns exist so the daily self-check can
ask follow-up questions about the mechanism without having to translate intraday data.

  y_rod_return        OUTCOME % return previous NY close -> 14:30 CT (same contract; NaN on roll days)
  y_last30_return     OUTCOME % return 14:30 -> 15:00 CT (the last 30 minutes of the cash session)
  y_eod_cont          OUTCOME sign(y_rod_return) * y_last30_return: did the close continue the day's move (%)
  y_last30_vol_share  OUTCOME share of the session's 08:30-15:00 volume traded 14:30-15:00
  k_eod_beta120       slope of y_last30_return on y_rod_return over the previous 120 sessions (known at the open)
  k_last30_vol_share20  mean y_last30_vol_share over the previous 20 sessions (known at the open)
p_ copies (yesterday's y_) are made by test_engine.frame() automatically.
Run: python tools/eod_flow_table.py   (rewrites only these columns in session_table.csv)"""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = os.path.join(HERE, "knowledge")
COLS = ["y_rod_return", "y_last30_return", "y_eod_cont", "y_last30_vol_share", "k_eod_beta120", "k_last30_vol_share20"]


def compute(O, C, V, sym, sessions):
    """O, C, V: (n_sessions, 390) bars from 08:30 CT. Row i uses only sessions <= i for y_ and < i for k_."""
    C, O, V = (np.asarray(a, float) for a in (C, O, V)); sym = np.asarray(sym)
    prev = np.r_[np.nan, C[:-1, 389]]; same = np.r_[False, sym[1:] == sym[:-1]]; prev[~same] = np.nan
    rod = (C[:, 359] / prev - 1) * 100; l30 = (C[:, 389] / C[:, 359] - 1) * 100
    tot = V.sum(1); share = np.where(tot > 0, V[:, 360:390].sum(1) / np.where(tot > 0, tot, 1), np.nan)
    x, y = pd.Series(rod), pd.Series(l30)
    ok = x.notna() & y.notna(); xm, ym = x.where(ok), y.where(ok)
    w = dict(window=120, min_periods=60)
    cov = (xm * ym).rolling(**w).mean() - xm.rolling(**w).mean() * ym.rolling(**w).mean()
    var = (xm * xm).rolling(**w).mean() - xm.rolling(**w).mean() ** 2
    beta = (cov / var.replace(0, np.nan)).shift(1)
    return pd.DataFrame({"session": list(sessions), "y_rod_return": rod, "y_last30_return": l30,
                         "y_eod_cont": np.sign(rod) * l30, "y_last30_vol_share": share,
                         "k_eod_beta120": beta.values,
                         "k_last30_vol_share20": pd.Series(share).rolling(20, min_periods=10).mean().shift(1).values})


def main():
    z = np.load(os.path.join(K, "strat_bars.npz")); M = pd.read_csv(os.path.join(K, "strat_sessions.csv"))
    out = compute(z["O"], z["C"], z["V"], M.sym.values, M.session.values)
    P = os.path.join(K, "session_table.csv"); T = pd.read_csv(P)
    T = T.drop(columns=[c for c in COLS if c in T]).merge(out, on="session", how="left")
    T.to_csv(P, index=False, float_format="%.5g")
    print({c: int(T[c].notna().sum()) for c in COLS})


if __name__ == "__main__":
    main()
