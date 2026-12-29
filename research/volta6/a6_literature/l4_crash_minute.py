from common import *
Z = 3.09


def crashes(k, sign=-1):
    """Crash minutes: return at least 3.09 sd below the mean on both yardsticks. Last 60 regular minutes of the day (from minute 60 on) and the same minute of the last 60 days."""
    g = data.days(k); c, o = g["c"], g["o"]; r = np.c_[c[:, 0] / o[:, 0] - 1, c[:, 1:] / c[:, :-1] - 1]; R = pd.DataFrame(r); own = R.T.rolling(60, min_periods=60); a = ((R - own.mean().shift(1).T) / own.std().shift(1).T).to_numpy(); q = R.rolling(60, min_periods=60); z = ((R - q.mean().shift(1)) / q.std().shift(1)).to_numpy()
    hit = (a <= -Z) & (z <= -Z); ev = []
    for i in range(len(r)):
        last = -99
        for j in np.flatnonzero(hit[i]):
            if j - last >= 30 and j <= 389 - 7: ev.append((i, j)); last = j
    return g, r, np.array(ev)


def look(k):
    g, r, ev = crashes(k); i, j = ev.T; c, o, n = g["c"], g["o"], 389; day = g["dates"][i]; out = np.minimum(j + 32, n)
    x = {"next_min": c[i, j + 1] / c[i, j] - 1, "after_delay_5m": o[i, np.minimum(j + 7, n)] / o[i, j + 2] - 1, "after_delay_30m": o[i, out] / o[i, j + 2] - 1}; m = {a: mean(b * 1e4, day) for a, b in x.items()}
    y = g["dates"][i].year; q = {"n": len(i), "days": len(set(day)), "crash_bp": float(r[i, j].mean() * 1e4), "comes_back_next_min": float(-x["next_min"].mean() / r[i, j].mean())}
    for a in m: q[a + "_bp"], q[a + "_t"] = m[a]["bp"], m[a]["t"]
    q["by_year_30m"] = {int(u): (round(float(x["after_delay_30m"][y == u].mean() * 1e4), 2), int((y == u).sum())) for u in sorted(set(y))}; q["sees_80pct_bp_30m"] = float(2.49 * x["after_delay_30m"].std() * 1e4 / np.sqrt(len(i))); q["cost_bp"] = data.COST[k]; book("L4", "raw_" + k, q); return g, i, j


g, i, j = look("NQ"); look("RTY"); look("CL"); look("GC"); d = g["dates"][i]; s = d + pd.to_timedelta(570 + j + 1, unit="m")
strat("L4", "trade30_NQ", "NQ", data.bars("NQ"), pd.DataFrame({"signal": s, "side": 1.0, "stop": 0.004 * g["c"][i, j], "target": np.inf, "exit": np.minimum(s + pd.Timedelta(minutes=31), at(d, 15, 59))}))
