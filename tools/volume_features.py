"""Relative-volume and liquidity columns for knowledge/session_table.csv (deep research 2026-12-19, area 4).

Built only from NQ 1-minute bars 08:30-15:00 CT (knowledge/strat_bars.npz). Volume is compared with the NORMAL volume
for the same time of day (median of the previous 20 sessions), because NQ volume is U-shaped (the 08:30 half hour
carries ~17% of RTH volume, a midday half hour ~5%). Verdicts and numbers:
knowledge/research_notes/2026-12-19-microstructure-volume-reversal.md.

  y_open30_relvol  log(08:30-09:00 volume / median of the same window over the previous 20 sessions); known at 09:00 CT
  y_open30_z       08:30-09:00 log return / its causal sigma (root-mean-square of the previous 60 sessions); known 09:00
  y_rth_relvol     OUTCOME log(08:30-15:00 volume / median of the previous 20 sessions)
  k_relvol5        mean y_rth_relvol of the previous 5 sessions (participation state; known at the open)
  k_amihud20       log of the mean Amihud illiquidity of the previous 20 sessions: per session, mean over 5-minute bars of
                   |return in bp| / (volume in 1,000 contracts). Higher = each contract moves price more (thin liquidity).
                   Known at the open.
Sessions within 2 sessions of a contract change (strat_sessions.csv sym) get NaN relative-volume columns: the volume of
the tracked contract steps at a roll. p_ copies (yesterday's y_) are made by test_engine.frame() automatically.
Run: python tools/volume_features.py   (rewrites only these columns in session_table.csv)"""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = os.path.join(HERE, "knowledge")
COLS = ["y_open30_relvol", "y_open30_z", "y_rth_relvol", "k_relvol5", "k_amihud20"]
NB, W = 13, 30                               # 13 buckets of 30 minutes, 08:30-15:00 CT


def _past(x, fn, win, minp):
    """Rolling statistic over the PREVIOUS `win` rows (row i never sees itself or later rows), column-wise."""
    D = pd.DataFrame(np.asarray(x, float))
    R = D.shift(1).rolling(win, min_periods=minp)
    return getattr(R, fn)().values


def bucket_frame(O, C, V):
    """Per (session, 30-minute bucket): log return r, causal sigma sig (RMS of the same bucket over the previous 60
    sessions), z = r / sig, relative volume u = log(V / median V of the same bucket over the previous 20 sessions)."""
    O, C, V = (np.asarray(a, float) for a in (O, C, V))
    P = np.log(np.c_[O[:, :1], C]); r = np.diff(P[:, ::W], axis=1)
    Vb = V.reshape(len(V), NB, W).sum(2)
    sig = np.sqrt(_past(r ** 2, "mean", 60, 60))
    med = _past(Vb, "median", 20, 20)
    with np.errstate(divide="ignore", invalid="ignore"):
        u = np.where((Vb > 0) & (med > 0), np.log(Vb / med), np.nan)
    return {"r": r, "sig": sig, "z": r / sig, "u": u, "Vb": Vb}


def roll_mask(sym, pad=2):
    sym = np.asarray(sym); bad = np.zeros(len(sym), bool)
    for i in np.flatnonzero(sym[1:] != sym[:-1]) + 1: bad[max(0, i - pad):i + pad + 1] = True
    return bad


def compute(O, C, V, sessions, sym=None):
    """y_ columns use session i (and earlier sessions for the normalisers); k_ columns use sessions < i only."""
    O, C, V = (np.asarray(a, float) for a in (O, C, V))
    F = bucket_frame(O, C, V)
    tot = V.sum(1); med = _past(tot, "median", 20, 20).ravel()
    with np.errstate(divide="ignore", invalid="ignore"):
        rth = np.where((tot > 0) & (med > 0), np.log(tot / med), np.nan)
    P = np.log(np.c_[O[:, :1], C])
    r5 = np.abs(np.diff(P[:, ::5], axis=1)) * 1e4; v5 = V.reshape(len(V), 78, 5).sum(2) / 1e3
    with np.errstate(divide="ignore", invalid="ignore"):
        ami = np.nanmean(np.where(v5 > 0, r5 / v5, np.nan), axis=1)
    out = pd.DataFrame({"session": list(sessions), "y_open30_relvol": F["u"][:, 0], "y_open30_z": F["z"][:, 0],
                        "y_rth_relvol": rth})
    if sym is not None:
        bad = roll_mask(sym)
        out.loc[bad, ["y_open30_relvol", "y_rth_relvol"]] = np.nan
    out["k_relvol5"] = out.y_rth_relvol.shift(1).rolling(5, min_periods=3).mean().values
    out["k_amihud20"] = np.log(pd.Series(ami).shift(1).rolling(20, min_periods=15).mean()).values
    return out


def main():
    z = np.load(os.path.join(K, "strat_bars.npz")); M = pd.read_csv(os.path.join(K, "strat_sessions.csv"))
    out = compute(z["O"], z["C"], z["V"], M.session.values, sym=M.sym.values)
    P = os.path.join(K, "session_table.csv"); T = pd.read_csv(P)
    T = T.drop(columns=[c for c in COLS if c in T]).merge(out, on="session", how="left")
    T.to_csv(P, index=False, float_format="%.5g")
    print({c: int(T[c].notna().sum()) for c in COLS})


if __name__ == "__main__":
    main()
