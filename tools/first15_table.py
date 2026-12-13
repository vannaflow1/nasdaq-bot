"""First-15-minute outcome columns for knowledge/session_table.csv (wish #53, granted 13 Dec 2026).

Built only from NQ 1-minute bars 08:30-15:00 CT (knowledge/strat_bars.npz), with the same convention as the existing
y_first30_return / y_first_hour_return (open of the 08:30 bar -> close of the last bar in the window; verified to match
y_first30_return to 1e-5 % on all 2907 shared sessions). These are OUTCOMES (y_): question targets only. The leak guard in
test_engine.py keeps them off the signal side; p_ copies (yesterday's value) are made by test_engine.frame() automatically.

  y_first15_return   OUTCOME % return 08:30 open -> 08:44 close (first 15 minutes of the NY session)
  y_first15_range    OUTCOME % high-low range of the first 15 minutes (relative to the 08:30 open)
  y_rest_after_first15  OUTCOME % return 08:44 close -> 15:00 close
Run: python tools/first15_table.py   (rewrites only these columns in session_table.csv)"""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = os.path.join(HERE, "knowledge")
COLS = ["y_first15_return", "y_first15_range", "y_rest_after_first15"]


def compute(O, H, L, C, sessions):
    """O, H, L, C: (n_sessions, 390) bars from 08:30 CT. Each row uses only that session's bars."""
    O, H, L, C = (np.asarray(a, float) for a in (O, H, L, C))
    o = O[:, 0]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = (C[:, 14] / o - 1) * 100
        rng = (np.nanmax(H[:, :15], 1) - np.nanmin(L[:, :15], 1)) / o * 100
        rest = (C[:, 389] / C[:, 14] - 1) * 100
    return pd.DataFrame({"session": list(sessions), "y_first15_return": ret, "y_first15_range": rng,
                         "y_rest_after_first15": rest})


def main():
    z = np.load(os.path.join(K, "strat_bars.npz")); M = pd.read_csv(os.path.join(K, "strat_sessions.csv"))
    out = compute(z["O"], z["H"], z["L"], z["C"], M.session.values)
    P = os.path.join(K, "session_table.csv"); T = pd.read_csv(P)
    T = T.drop(columns=[c for c in COLS if c in T]).merge(out, on="session", how="left")
    T.to_csv(P, index=False, float_format="%.5g")
    print({c: int(T[c].notna().sum()) for c in COLS})


if __name__ == "__main__":
    main()
