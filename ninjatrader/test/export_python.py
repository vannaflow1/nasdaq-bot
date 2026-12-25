"""Writes what Volta's own Python simulation does on the archive bars, so the C# harness can be compared with it.
Usage: python export_python.py OUT_DIR     (reads the repo, writes only into OUT_DIR; no network)
The free proxy feed only supplies warm-up days for the band; it is replaced by "no data" here, so the first 14 full
archive sessions are the warm-up. Files: bars.csv, trades_<family>.csv, sessions.csv (forecast and slippage per day)."""
import glob, json, os, shutil, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
K = os.path.join(ROOT, "knowledge")
FAMILIES = ("F10", "F13")


def forward_spec(fid):
    import families as F
    fam = next(f for f in json.load(open(os.path.join(K, "families.json"))) if f["id"] == fid)
    return F.variants(fam)[int(fam["forward_variant"])]["sleeve"][0]


def python_side(exclude=()):
    """({family: trades}, installed market) from sealed.archive_trades, the function the forward test itself uses."""
    from tools import dukascopy as DK
    import sealed as SE, strategy_lab as S
    DK.fetch = lambda *a, **k: pd.DataFrame(columns=["ts", "o", "h", "l", "c", "v", "sym"])
    out = {fid: SE.archive_trades(S, None, [forward_spec(fid)], "2026-01-01", "2099-12-31", exclude=exclude) for fid in FAMILIES}
    return out, S.data("NQ_FWD"), S


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    trades, D, S = python_side()
    for fid, T in trades.items(): T[["session", "k", "side", "pnl", "R"]].to_csv(os.path.join(out_dir, f"trades_{fid}.csv"), index=False, float_format="%.10f")
    M = D["M"]
    pd.DataFrame({"session": M.session, "fc_frac": M.fc_frac, "slip_ticks": [S.slip_ticks(D, i) for i in range(len(M))],
                  "tradable": [int(i >= 14) for i in range(len(M))]}).to_csv(os.path.join(out_dir, "sessions.csv"), index=False)
    shutil.copy(os.path.join(K, "sim_inputs.json"), out_dir)   # the real published file must be readable by the script
    past = set(pd.read_csv(os.path.join(K, "strat_sessions.csv")).session)   # weekdays 2014-Jan 2026: was it a session for Volta?
    days = pd.bdate_range(min(past), max(past)).strftime("%Y-%m-%d")
    pd.DataFrame({"day": days, "session": [int(d in past) for d in days]}).to_csv(os.path.join(out_dir, "calendar.csv"), index=False)
    a = pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in sorted(glob.glob(os.path.join(K, "data", "archive", "NQ_*.csv.gz")))])
    a = a.drop_duplicates("ts").sort_values("ts"); start = a.ts.min().normalize() + pd.Timedelta(days=1)
    a = a[a.ts >= start - pd.Timedelta(hours=7)]             # the same first day sealed.archive_trades uses
    a[["ts", "open", "high", "low", "close"]].to_csv(os.path.join(out_dir, "bars.csv"), index=False, date_format="%Y-%m-%d %H:%M")
    print(f"python: {len(M)} sessions {M.session.min()}..{M.session.max()}, " + ", ".join(f"{k} {len(t)} trades" for k, t in trades.items()))


if __name__ == "__main__": main(sys.argv[1])
