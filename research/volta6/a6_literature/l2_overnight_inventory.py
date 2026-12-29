from common import *
f = data.bars("NQ_flow"); m = f.ny.dt.hour * 60 + f.ny.dt.minute; w = f[m.between(915, 974)]; s = w.groupby(w.ny.dt.normalize())[["buy", "sell"]].sum(); n = w.groupby(w.ny.dt.normalize()).size(); s = s[n >= 50]; rsv = (s.buy - s.sell) / (s.buy + s.sell)
nq = data.bars("NQ"); es = data.bars("ES"); print("closing RSV: mean", rsv.mean().round(4), "sd", rsv.std().round(4), "nights", len(rsv), "share negative", (rsv < 0).mean().round(2))
vix = pd.read_csv("/home/claude/nasdaq-bot/knowledge/macro_daily.csv", usecols=["date", "vix"], parse_dates=["date"]); vix = vix[(vix.date < "2020-01-01") & (vix.date >= "2016-12-01")].set_index("date").vix


def nxt(d): d = pd.DatetimeIndex(d); return d + pd.to_timedelta(np.where(d.dayofweek == 4, 3, 1), unit="D")
D = pd.DatetimeIndex(rsv.index); N = nxt(D)
r = {h: px(nq, at(N, h + 1, 0)) / px(nq, at(N, h, 0)) - 1 for h in (0, 1, 2, 3, 4)}
q = ols(rsv.to_numpy(), r[2]); k = np.isfinite(r[2]); neg = rsv.to_numpy() < 0; V = vix.reindex(D).to_numpy()
q.update({f"h{h}_bp_per_sd": ols(rsv.to_numpy(), r[h])["bp_per_sd"] for h in r}); q.update(after_neg_bp=float(np.nanmean(r[2][neg]) * 1e4), after_pos_bp=float(np.nanmean(r[2][~neg]) * 1e4), median_vix=float(np.nanmedian(V)), after_neg_vix_over_20_bp=float(np.nanmean(r[2][neg & (V > 20)]) * 1e4), n_vix_over_20=int((neg & (V > 20) & k).sum()))
q["es_bp_per_sd"] = ols(rsv.to_numpy(), px(es, at(N, 3, 0)) / px(es, at(N, 2, 0)) - 1)["bp_per_sd"]; book("L2", "raw_rsv", q)


def T(b, nights, a, z): nights = nights[nights <= b.ny.max().normalize()]; p = px(b, at(nights, 1, 25)); return pd.DataFrame({"signal": at(nights, *a), "side": 1.0, "stop": 0.006 * p, "target": np.inf, "exit": at(nights, *z)})
strat("L2", "rep_OD_all", "NQ_flow", f, T(f, N, (1, 59), (3, 0))); strat("L2", "dip_flow_NQ", "NQ_flow", f, T(f, N[neg], (1, 29), (3, 30)))
strat("L2", "dip_flow_ES", "ES", es, T(es, N[neg], (1, 29), (3, 30)))      # nothing is held over a roll: entry and exit lie in one night
mm = nq.ny.dt.hour * 60 + nq.ny.dt.minute; w = nq[mm.between(915, 974)]; e = w.groupby(w.ny.dt.normalize()).agg(o=("open", "first"), c=("close", "last"), n=("open", "size")); e = e[e.n >= 50]; strat("L2", "dip_price_NQ", "NQ", nq, T(nq, nxt(e.index[e.c < e.o]), (1, 29), (3, 30)))
