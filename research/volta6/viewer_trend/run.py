import numpy as np, pandas as pd, engine as E
from volta6 import data, harness as H, registry as G
ME = "m_viewer"; KEEP = {}
def one(hid, name, market, B, late=True, **kw):
    G.allowed(ME, hid, name); b, f = B; sk = {k: kw.pop(k) for k in ("brk", "er", "band", "ma", "use_break") if k in kw}; s = E.signals(f, **sk); bd = sk.get("band", True); d = kw.pop("delay", 1)
    x = E.run(market, b, f, s, delay=d, band=bd, **kw); r = E.judge(x, market, E.run(market, b, f, s, delay=d + 1, band=bd, **kw)); G.result(ME, hid, name, r); KEEP[name] = x
    print(f"{name:20s} n {r['n']} gross {r['gross_R']:+.3f} net {r['net_R']:+.3f} (hard {r['hard_R']:+.3f}) total {r['total_net_R']:+.0f}R t {r['t_net']:.2f} coin day {r['coin_p']:.3f} trade {r['coin_trade_p']:.3f} (median coin {r['coin_median_gross_R']:+.0f}R gross) later {r['net_one_min_later']:+.3f} win {r['win']:.0%} PF {r['pf']:.2f} DD {r['maxdd_R']:.0f}R run {r['losing_run']} L {r['long_R']:+.2f} S {r['short_R']:+.2f} {r['by_year']}", flush=True); return r, x
nq = E.features("NQ")
r, x = one("VT-H1", "base", "NQ", nq); print(H.gate(r, 1)); r2, y = one("VT-H1", "notrail", "NQ", nq, trail=0); print(H.gate(r2, 2))
for q in (r, r2): print({k: q[k] for k in ("breakeven_bp", "median_stop_bp", "cost_R", "sees_net_R_at_t2.5", "net_R_90", "boot_p", "net_without_top10", "sharpe", "points_cost_05", "flip_gross_R")})
for n, kw in (("base_author_timing", dict(delay=0)), ("notrail_author_timing", dict(delay=0, trail=0)), ("base_break6", dict(brk=6)), ("base_break12", dict(brk=12)), ("base_er30", dict(er=.3)), ("base_er50", dict(er=.5)), ("base_trail25", dict(trail=2.5)), ("base_trail45", dict(trail=4.5)), ("drop_band", dict(band=False)), ("drop_er", dict(er=0)), ("drop_ma", dict(ma=False)), ("drop_break", dict(use_break=False))): one("VT-H1", n, "NQ", nq, **kw)
for m in ("ES", "YM", "RTY"):
    B = E.features(m); one("VT-H2", m + "_base", m, B); one("VT-H2", m + "_notrail", m, B, trail=0)
pd.to_pickle(KEEP, "/tmp/viewer_trades.pkl")
