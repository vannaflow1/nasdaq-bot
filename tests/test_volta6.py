"""Volta 6 foundation: the lock holds, nothing runs unregistered, fills are honest, noise finds nothing, a planted edge is found."""
import os, sys
import numpy as np, pandas as pd, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from volta6 import data, harness as H, registry as G


def bars(o, h, l, start="2017-03-01 09:30"): t = pd.date_range(start, periods=len(o), freq="min"); return pd.DataFrame({"ny": t, "open": o, "high": h, "low": l, "close": o, "volume": 1})


def trade(b, side=1, stop=2.0, target=4.0, sig=0, ex=-1): return pd.DataFrame({"signal": [b.ny.iloc[sig]], "side": [side], "stop": [stop], "target": [target], "exit": [b.ny.iloc[ex]]})


def test_repo_markets_stay_inside_2017_2019():
    for m in ("NQ", "GC", "CL"): d = data.bars(m); assert d.ny.min() >= data.FIRST and d.ny.max() < data.LAST and d.ny.is_monotonic_increasing
    with pytest.raises(data.Sealed): data.bars("NQ_2026")
    with pytest.raises(data.Sealed): data.check(pd.Series(pd.to_datetime(["2019-02-01"])), "ES")
    with pytest.raises(data.Sealed): data.check(pd.Series(pd.to_datetime(["2020-01-02"])), "NQ")


def test_entry_is_one_full_minute_after_the_signal(): 
    o = np.arange(100, 110.0); x = H.simulate(bars(o, o + .5, o - .5), trade(bars(o, o, o), stop=50, target=np.inf)); assert x.price[0] == 101 and x.points[0] == 8


def test_stop_first_and_gap_fill():
    o = np.array([100, 100, 100, 95, 95, 95.0]); h, l = o + .1, o - .1; x = H.simulate(bars(o, h, l), trade(bars(o, h, l))); assert x.points[0] == -5 and x.how[0] == 0
    h2 = h.copy(); l2 = l.copy(); h2[2], l2[2] = 110, 90; x = H.simulate(bars(o, h2, l2), trade(bars(o, h2, l2))); assert x.points[0] == -2
    x = H.simulate(bars(o, h, l), trade(bars(o, h, l), side=-1)); assert x.points[0] == 4 and x.how[0] == 1


def test_stops_sit_on_the_price_grid():
    o = np.full(6, 5000.0); l = o.copy(); l[3] = 4992.75; b = bars(o, o, l); x = H.simulate(b, trade(b, stop=7.10, target=np.inf), 1, 0.25); assert x.points[0] == -7.25


def test_contract_change_drops_the_trade():
    o = np.full(8, 100.0); b = bars(o, o + .1, o - .1); b["contract"] = ["A"] * 4 + ["B"] * 4; x = H.simulate(b, trade(b)); assert len(x) == 0 and x.attrs["dropped"] == 1


def test_nothing_runs_unregistered(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "ROOT", str(tmp_path)); o = np.full(9, 100.0); b = bars(o, o + .1, o - .1)
    with pytest.raises(ValueError): H.run("x", "h", "base", "NQ", b, trade(b))
    with pytest.raises(ValueError): G.register("x", "h", mechanism="only this")
    f = {k: "x" for k in G.FIELDS}; f["variants"] = ["base"]; G.register("x", "h", **f); H.run("x", "h", "base", "NQ", b, trade(b)); assert G.tried("x") == 1
    with pytest.raises(ValueError): H.run("x", "h", "other", "NQ", b, trade(b))
    with pytest.raises(ValueError): G.register("x", "h", **f)


def world(rng, drift=0.0, days=700):
    """Random-walk days of 120 minutes; the first 30 minutes carry a signal, the rest drifts with it by `drift` stops."""
    B, T = [], []
    for d in pd.bdate_range("2017-01-03", periods=days):
        s = rng.choice([-1, 1]); e = rng.normal(0, 1, 121); e[32:] += s * drift * 8 / 89; p = 10000 + np.cumsum(e); o = np.r_[10000, p[:-1]]; j = np.abs(rng.normal(0, .5, 121)); t = pd.date_range(d + pd.Timedelta(hours=9, minutes=30), periods=121, freq="min")
        B.append(pd.DataFrame({"ny": t, "open": o, "high": np.maximum(o, p) + j, "low": np.minimum(o, p) - j, "close": p, "volume": 1})); T.append((t[30], s, 8.0, 16.0, t[120]))
    return pd.concat(B, ignore_index=True), pd.DataFrame(T, columns=["signal", "side", "stop", "target", "exit"])


def test_noise_finds_nothing_and_a_planted_edge_is_found():
    rng = np.random.default_rng(4); t = [H._t(H._day(x, x.R)) for x in (H.simulate(*world(rng, 0.0, 300)) for _ in range(60))]; assert abs(np.mean(t)) < 0.45 and np.mean(np.abs(t) > 1.96) < 0.15
    b, T = world(rng, 0.6); x = H.simulate(b, T); r = H.report(x, "NQ", b, T, 300); assert r["t_gross"] > 3 and r["coin_p"] < 0.02


def test_search_hides_results_from_closed_years(capsys):
    from volta6 import search
    search.main(["noise band breakout re-entry", "--limit", "1"]); assert "hidden" in capsys.readouterr().out
    ids = [e["id"] for e in search.load()]; assert len(ids) == len(set(ids)) and len(ids) > 150


def test_yesterdays_close_survives_half_days():
    g = data.days("NQ"); i = list(g["dates"]).index(pd.Timestamp("2018-07-05")); b = data.bars("NQ"); x = b[(b.ny >= "2018-07-03 09:30") & (b.ny < "2018-07-04")]; y = b[(b.ny >= "2018-07-04 09:30") & (b.ny < "2018-07-04 16:00")]
    assert g["prev_close"][i] == (y if len(y) else x[x.ny < "2018-07-03 16:00"]).close.iloc[-1]


def test_trades_needed(): assert 1700 < H.trades_needed(0.08) < 1800


def test_no_research_script_opens_closed_files():
    import glob
    root = os.path.join(data.HERE, "research", "volta6")
    for f in glob.glob(root + "/**/*.py", recursive=True):
        if "a8_integrity" in f: continue
        s = open(f, encoding="utf-8").read(); assert not any(w in s for w in ("S.load()", "strat_bars", "session_table", "data/archive", "research_out")), f
