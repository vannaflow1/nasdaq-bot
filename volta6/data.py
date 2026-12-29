"""volta6/data.py - the only door to prices for Volta 6 research. The lock is in the code: exploration sees 2017-2019 and nothing else.

    from volta6 import data
    nq = data.bars("NQ")          # columns ny (New York time, START of the minute), open, high, low, close, volume, [contract], [buy, sell]
Markets: NQ GC CL (repo), ES YM ZN (private, 2017-2018 ONLY: their 2019 is still closed), RTY (private, 10 Jul 2017 - 2019).
NQ_flow = NQ 2017-2018 with buy/sell volume and order counts. VX5 (VIX futures) and TICK5 (NYSE breadth) are 5-minute bars, TICK5 only 09:30-16:00.
Sunday evenings are missing everywhere: Monday's overnight starts at 00:00. Private vendor bars live outside the repo and never go into it."""
import os
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); KD = os.path.join(HERE, "knowledge", "data")
PRIVATE = os.environ.get("VOLTA_PRIVATE", "/home/claude/private")
FIRST, LAST = pd.Timestamp("2017-01-01"), pd.Timestamp("2020-01-01")
SPAN = {"NQ": (FIRST, LAST), "GC": (FIRST, LAST), "CL": (FIRST, LAST), "RTY": (pd.Timestamp("2017-07-10"), LAST), "VX5": (FIRST, LAST), "TICK5": (FIRST, LAST),
        "ES": (FIRST, pd.Timestamp("2019-01-01")), "YM": (FIRST, pd.Timestamp("2019-01-01")), "ZN": (FIRST, pd.Timestamp("2019-01-01")), "NQ_flow": (FIRST, pd.Timestamp("2019-01-01"))}
# Base cost per round trip in 1/10,000 of the price: micro contract, about $1 of fees plus two ticks, at late-2026 price levels. The hard case is double.
COST = {"NQ": 0.71, "NQ_flow": 0.71, "ES": 1.0, "YM": 1.0, "RTY": 1.6, "GC": 1.5, "CL": 6.0, "ZN": 2.0}
# What one tick was worth then (median price of 2017-2019). Stops and targets closer than a few ticks can't be judged on minute bars.
TICK = {"NQ": 0.25, "NQ_flow": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.10, "GC": 0.10, "CL": 0.01, "ZN": 0.015625}


class Sealed(Exception): pass


def check(t, market):
    """Raises Sealed if any time stamp lies outside the years this market may show."""
    a, b = SPAN[market]
    if len(t) and (t.min() < a or t.max() >= b): raise Sealed(f"{market}: {t.min()} to {t.max()}, allowed {a.date()} to {b.date()}")


def bars(market):
    if market not in SPAN: raise Sealed(f"{market} is not an open data set")
    a, b = SPAN[market]
    if market == "NQ":
        d = pd.concat([pd.read_parquet(os.path.join(KD, "nq_full", f"NQ_1m_{y}.parquet")) for y in (2017, 2018, 2019)]); d["ny"] = pd.to_datetime(d.ts).astype("datetime64[us]") + pd.Timedelta(hours=1); d = d.rename(columns={"sym": "contract"})
    elif market in ("GC", "CL"):
        d = pd.read_parquet(os.path.join(KD, market.lower() + "_1m.parquet"), filters=[("t", ">=", a), ("t", "<", b)]); d["ny"] = d.t + pd.Timedelta(hours=1)
    else: d = pd.read_parquet(os.path.join(PRIVATE, market + ".parquet"))
    d = d[(d.ny >= a) & (d.ny < b) & (d.ny.dt.dayofweek < 5)].drop(columns=[c for c in ("t", "ts") if c in d]).drop_duplicates("ny").sort_values("ny").reset_index(drop=True); check(d.ny, market)
    return d[["ny"] + [c for c in d if c != "ny"]]


def days(market, start="09:30", end="16:00", need=0.9, b=None):
    """Bars of one daily window as matrices: dict with dates, o, h, l, c, v [days, minutes], contract, prev_close (last bar before `start`'s previous window end, NaN over a roll).
    Missing minutes are filled with the last price (volume 0); days with under `need` of the minutes are dropped."""
    import numpy as np
    b = bars(market) if b is None else b; m0, m1 = (int(x[:2]) * 60 + int(x[3:]) for x in (start, end)); mod = b.ny.dt.hour * 60 + b.ny.dt.minute; w = b[(mod >= m0) & (mod < m1)]; n = m1 - m0
    d = w.ny.dt.normalize(); g = {}; idx = pd.MultiIndex.from_arrays([d, (mod[w.index] - m0)]); cnt = d.value_counts().sort_index(); keep = cnt.index[cnt >= need * n]
    for k, c in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("v", "volume")): g[k] = pd.Series(w[c].to_numpy(float), index=idx).unstack().reindex(index=keep, columns=range(n)).to_numpy()
    cc = pd.DataFrame(g["c"]).ffill(axis=1).bfill(axis=1).to_numpy(); g["v"] = np.nan_to_num(g["v"])
    for k in "ohl": g[k] = np.where(np.isnan(g[k]), cc, g[k])
    g["c"] = cc; g["dates"] = keep; con = w.groupby(d).contract.last().reindex(keep).to_numpy() if "contract" in w else None; g["contract"] = con
    last = w.groupby(d).close.last(); lc = w.groupby(d).contract.last() if con is not None else None; j = last.index.get_indexer(keep) - 1      # the session before, half days included (fault found by agent 8 on 29 Dec 2026)
    pc = np.where(j >= 0, last.to_numpy(float)[j], np.nan)
    if con is not None: pc[(j >= 0) & (lc.to_numpy()[j] != con)] = np.nan
    else:                                                          # unmarked rolls: the 12 days before the third Friday of Mar, Jun, Sep, Dec; drop the roll gap (index futures) or month turn (ZN)
        for i in range(1, len(keep)):
            x = keep[i]
            if market != "ZN" and x.month % 3 == 0 and 6 <= x.day <= 15 and x.dayofweek in (0, 1, 2, 3, 4): pc[i] = np.nan
            if market == "ZN" and x.month % 3 in (2, 0) and (x.day >= 24 or x.day <= 3): pc[i] = np.nan
    g["prev_close"] = pc; return g
