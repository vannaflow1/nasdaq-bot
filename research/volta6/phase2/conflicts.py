"""Line 0, no strategy test: how often are the video strategy and the opening candle (small gaps skipped) open in opposite directions? 2017-2019, frozen rules."""
import sys, pathlib; ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT), str(ROOT / "research/volta6/freq")]
from lib import *; from volta6 import harness as H; from payout import strategies as PS
g = S; d = SES; ses = np.array([str(x.date()) for x in d]); c, o, h, l = (g[k] for k in "cohl"); side = np.sign(c[:, 4] - o[:, 0]); p = o[:, 5]
far = np.where(side > 0, p - l[:, :5].min(1), h[:, :5].max(1) - p); gr = PS.gap_rank((o, h, l, c, g["v"], g["prev_close"], ses)); keep = ~(gr <= 1 / 3) & (far > 0)
def candle(tgt): return H.simulate(b, pd.DataFrame({"signal": d + pd.Timedelta(minutes=575), "side": side, "stop": far, "target": tgt * far, "exit": d + pd.Timedelta(minutes=955)})[keep], 0, .25)
v = trades(); H_, L_ = b.high.to_numpy(), b.low.to_numpy(); t = b.ny.to_numpy("datetime64[ns]")
def video(tgt):
    x = v.copy(); end = []
    for r in x.itertuples():
        i, z = int(r.i), int(r.x); good = (H_[i:z] - r.price) if r.side > 0 else (r.price - L_[i:z]); k = np.flatnonzero(good >= tgt * r.stop); end.append(i + k[0] if len(k) else z)
    return x.assign(e=t[np.array(end)])
def run(tc, tv, lab):
    C = candle(tc); C["e"] = C.entry + pd.to_timedelta(C.held, unit="m"); V = video(tv); M = V.merge(C[["day", "side", "entry", "e", "R", "stop_bp"]], on="day", suffixes=("", "_c"))
    ov = (M.entry < M.e_c) & (M.e > M.entry_c); opp = ov & (M.side != M.side_c); mins = ((np.minimum(M.e, M.e_c) - np.maximum(M.entry, M.entry_c)).dt.total_seconds() / 60)
    print(f"{lab}: candle trades {len(C)}, video trades {len(V)}, days with both {M.day.nunique()}, open together {int(ov.sum())}, OPPOSITE {int(opp.sum())} trades on {M.day[opp].nunique()} days = {M.day[opp].nunique() / 3:.0f} a year; median minutes opposite {mins[opp].median()}; candle always first: {bool((M.entry_c <= M.entry)[ov].all())}")
    print("   by year", M.day[opp].dt.year.value_counts().sort_index().to_dict(), "| any-direction clash later on the same day:", int((M.side != M.side_c).sum()), "trades")
    q = M[opp]; print(f"   blocking the later (video) trade: {len(q)} video trades skipped, together {q.net.sum():+.1f}R full-hold result of {v.net.sum():+.1f}R in all | closing the candle instead: its trades there {(q.R - .71 / q.stop_bp_c if 'stop_bp_c' in q else q.R).sum():+.1f}R full result")
run(1e9, 1e9, "no targets (upper limit)"); run(5, 5, "evaluation, 5R both"); run(2, 1.5, "funded, 2R / 1.5R")
