"""Second look, separate code. (a) opposite positions minute by minute, every day, no gap filter. (b) stop widths rebuilt with the plain-loop version of phase 1."""
import pathlib, re
src = open(pathlib.Path(__file__).resolve().parents[1] / "freq/check.py").read().split("J = {}")[0].replace("__file__", repr(str(pathlib.Path(__file__).resolve().parents[1] / "freq/check.py")))
src = src.replace("def run(brk=True", "def run(SX=2.0, LOG=None, brk=True").replace("np.ceil(2 * atr[ts]", "np.ceil(SX * atr[ts]").replace("busy = xb; armed = False", "busy = xb; armed = False; LOG is not None and LOG.append((day, T[a], T[xb], s))")
exec(src)
log = []; run(LOG=log); clash = same = gone = 0; gaps = []
for day, t0, t1, s in log:
    g = bars_of[day]; w = g[(g.index >= day + pd.Timedelta("09:30:00")) & (g.index <= day + pd.Timedelta("15:55:00"))]; five_ = w.iloc[:5]; cs = np.sign(five_.close.iloc[-1] - five_.open.iloc[0])
    if cs == 0: continue
    r = w[w.index >= day + pd.Timedelta("09:35:00")]; hit = (r.low <= five_.low.min()) if cs > 0 else (r.high >= five_.high.max()); end = hit.idxmax() if hit.any() else r.index[-1]
    if cs == s: same += 1
    elif end > t0: clash += 1
    else: gone += 1; gaps.append((t0 - end).total_seconds() / 60)
print("video trades", len(log), "| same side as the candle", same, "| other side, candle already stopped", gone, "| OPPOSITE AND BOTH OPEN", clash, "| shortest time between candle stop and video entry, minutes", min(gaps))
for sx in (1.5, 2.0, 2.5, 3.0): r, _ = run(SX=sx); print("stop", sx, len(r), f"{sum(r):+.1f}R")
