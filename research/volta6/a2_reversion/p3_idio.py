"""A2-H4, chosen because H2 showed that a fast move as such does not come back: only the part that ONE market makes alone can be pure liquidity demand. Same event definition, on the residual RTY - beta x NQ."""
from lib import *
from p2_raw_tools import rec, yrs

def idio(w, sess, hold, k=4, look=20):
    Da, oa, ca, va, xa = grid("RTY"); Db, ob, cb, vb, xb = grid("NQ"); D = Da.intersection(Db); i, j = Da.get_indexer(D), Db.get_indexer(D); oa, ca, ob, cb, xb = oa[i], ca[i], ob[j], cb[j], xb[j]; news = scheduled(D)
    R = lambda c, u: np.c_[np.full((len(c), u), np.nan), c[:, u:] / c[:, :-u] - 1]
    a, b = R(ca, w), R(cb, w); b[:, w:][xb[:, w:] != xb[:, :-w]] = np.nan; a30, b30 = R(ca, 30), R(cb, 30); hb = np.arange(1440) // 30
    qs = np.concatenate([np.arange(lo, hi) for lo, hi in SESS[sess]]); st = np.concatenate([np.full(hi - lo, lo) for lo, hi in SESS[sess]]); bq = qs[qs % 30 == 29]; rows = []
    for d in range(look, len(D)):
        s = slice(d - look, d); y, z = a30[s][:, bq], b30[s][:, bq]; g = np.isfinite(y) & np.isfinite(z)
        if g.sum() < 60: continue
        be = (y[g] * z[g]).sum() / (z[g] ** 2).sum(); past = np.abs(a[s] - be * b[s]); med = np.full(48, np.nan)
        for h in np.unique(hb[qs]):
            u = past[:, hb == h]; u = u[np.isfinite(u)]
            if len(u) > 150: med[h] = np.median(u)
        res = a[d] - be * b[d]; last = -999
        for q, lo in zip(qs, st):
            if q < lo - 5 + w or 0 <= q - last < hold or not np.isfinite(res[q]) or news[d, q] or not np.isfinite(med[hb[q]]): continue
            if abs(res[q]) < k * max(med[hb[q]], 2 * data.TICK["RTY"] / ca[d, q]): continue
            e, z = q + 2, q + 2 + hold; last = q
            if z >= 1440 or not np.isfinite([oa[d, e], ob[d, e], oa[d, z], ob[d, z]]).all() or xb[d, e] != xb[d, z]: continue
            gr, net = two_leg(oa[d, e], oa[d, z], ob[d, e], ob[d, z], be, -np.sign(res[q]), data.COST["RTY"], data.COST["NQ"]); rows.append((D[d], q, be, np.sign(res[q]), abs(res[q]) * 1e4, gr, net, -np.sign(res[q]) * (oa[d, z] / oa[d, e] - 1) * 1e4, np.sign(res[q]) * be * (ob[d, z] / ob[d, e] - 1) * 1e4))
    return pd.DataFrame(rows, columns=["date", "q", "beta", "dir", "move_bp", "gross", "net", "rty_leg", "nq_leg"])


def look(v, x):
    e = x.gross - x.gross.mean(); se = np.sqrt((e.groupby(x.date).sum() ** 2).sum()) / len(x)
    rec("A2-H4", v, dict(n=len(x), days=x.date.nunique(), move_bp=x.move_bp.median(), fade_bp=x.gross.mean(), t_fade=x.gross.mean() / se, cost_bp=(x.gross - x.net).mean(), net_bp=x.net.mean(), t_net=x.net.mean() / se, sees=2.49 * se, rty_leg=x.rty_leg.mean(), nq_leg=x.nq_leg.mean(), after_rty_fall=x.gross[x.dir < 0].mean(), after_rty_rise=x.gross[x.dir > 0].mean(), years=yrs(x.date, x.gross)))


if __name__ == "__main__":
    G.register(ME, "A2-H4", mechanism="H2 showed that fast moves as such are information and stay. A move that RTY makes while NQ stands still can't be index news, so it is more likely one large order, for which the seller of liquidity is paid. That pay should rise with VIX (dealers' capital is short).",
      hypothesis="A 5 or 30 minute residual move of RTY against beta x NQ above 4 x its normal size gives back 10-30% of itself within 30/60 minutes, more in thin hours and with VIX above 20.", instrument="RTY against beta x NQ, two legs", dataset="volta6.data bars; VIX close of the day before from macro_daily.csv", sample_period="Aug 2017-2019", entry="both legs at the open one full minute after the move", exit="30 minutes later (5-minute move) or 60 (30-minute move)", known_at_decision="bars up to the signal, beta and normal size of the 20 days before, VIX of the day before", baseline="zero; day-clustered", costs="both legs from data.COST, about 2.1 bp", variants=["resid5_day", "resid5_thin", "resid30_day", "resid30_thin", "resid5_day_vix20"], sample_unit="day", test="day-clustered t of the gross two-leg return", multiple_testing="Holm over 5; 31 looks in all, so gate t 3.5", validation="years, sides, each leg alone", rejection="under 6 bp gross (3x cost) or t under 2", forward_plan="none before gate 1")
    X = {}
    for w, hold in ((5, 30), (30, 60)):
        for s in SESS: X[w, s] = idio(w, s, hold); look(f"resid{w}_{s}", X[w, s])
    m = pd.read_csv(os.path.join(ROOT, "knowledge/macro_daily.csv")); m.columns = [c.lower() for c in m]; dc = [c for c in m if "date" in c][0]; m = m[m[dc].astype(str) < "2020-01-01"]; vc = "vix" if "vix" in m else [c for c in m if "vix" in c][0]; s = pd.Series(m[vc].to_numpy(float), index=pd.to_datetime(m[dc])).dropna().sort_index()
    x = X[5, "day"]; p = np.searchsorted(s.index, x.date.to_numpy()) - 1; print("VIX column", vc); look("resid5_day_vix20", x[s.to_numpy()[p] >= 20]); print("tried", G.tried(ME))
