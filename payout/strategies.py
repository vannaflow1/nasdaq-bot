"""payout/strategies.py - strategies as day tables for the payout engine. Add one: write a function that returns [days, 6] and register it.

Everything a day uses must be known when the order goes out. Prices are scaled to LEVEL, so a stop of 20 points means 20 points today."""
import os, sys
import numpy as np, pandas as pd
from .engine import NO_TRADE

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, "tools")) if p not in sys.path]
LEVEL, COST = 28128.0, 2.0                                        # NQ on 28 Dec 2026; points per round trip (fees, spread, slippage)


def load():
    """Complete NQ day sessions 2014 - Jan 2026 (09:30-16:00 New York): open, high, low, close, volume, yesterday's close, dates."""
    import paper_replication as R
    return R.sessions()


def since(bars, first):
    m = np.asarray(bars[6]) >= first; return tuple(b[m] for b in bars)


def rank(x, look=252, least=100):
    """Share of the past `look` sessions (today included) at or below today's value; NaN until there are `least` of them."""
    return pd.Series(x).rolling(look, min_periods=least).rank(pct=True).to_numpy()


def gap_size(bars):
    """Overnight gap in units of the mean day range of the 14 sessions before."""
    O, H, L, C, V, pc, ses = bars; r = pd.Series(H.max(1) - L.min(1)).rolling(14).mean().shift(1).to_numpy(); return np.abs(O[:, 0] - pc) / r


def gap_rank(bars): return rank(gap_size(bars))


def opening_candle(bars, stop=1.0, target=5.0, skip_small_gaps=True):
    """First 5-minute candle up = long, down = short, in at the open of minute 5. `stop` = share of the candle (1 = its far end), `target` in R."""
    O, H, L, C, V, pc, ses = bars; n = len(O); out = np.zeros((n, 6)); out[:, 0] = NO_TRADE; out[:, 5] = COST; g = gap_rank(bars) if skip_small_gaps else np.ones(n)
    hi, lo = H[:, :5].max(1), L[:, :5].min(1); side = np.sign(C[:, 4] - O[:, 0])
    for i in range(n):
        s, p = side[i], O[i, 5]; d = (p - (hi[i] - stop * (hi[i] - lo[i])) if s > 0 else lo[i] + stop * (hi[i] - lo[i]) - p) if s else 0.0
        if d <= 0 or g[i] <= 1 / 3: continue
        out[i, :5] = bracket(O[i, 5:], H[i, 5:], L[i, 5:], C[i, -1], p, s, d, target * d) * LEVEL / p
    return out


def bracket(o, h, l, last, p, s, d, tgt):
    """One trade with stop and target on 1-minute bars. Stop first when both fall in one minute; a gap through the stop fills at the open."""
    bad, good = ((l - p, h - p) if s > 0 else (p - h, p - l)); a, b = bad <= -d, good >= tgt; ia, ib = (a.argmax() if a.any() else 10 ** 6), (b.argmax() if b.any() else 10 ** 6)
    e = min(ia, ib, len(o)); run = np.maximum.accumulate(np.concatenate([[0.0], good[:e]])); low = min(0.0, bad[:e].min()) if e else 0.0; dd = (run[1:] - bad[:e]).max() if e else 0.0; peak = run[-1]
    if ia <= ib and ia < 10 ** 6: x = -d if ia == 0 else min(s * (o[ia] - p), -d); return np.array([d, x, min(low, x), peak, max(dd, peak - x)])
    if ib < 10 ** 6: return np.array([d, tgt, low, max(peak, tgt), max(dd, 0.0)])
    return np.array([d, s * (last - p), low, peak, dd])


def noise_band(bars, stop=0.4):
    """The published noise-band rule (tools/paper_replication.py) with a day stop of `stop` x the mean range of 20 sessions. Costs are already inside."""
    import payout_policy as PP
    ses, lo, hi, end = PP.day_paths(bars=bars); O, H, L = bars[:3]; n = len(O); out = np.zeros((n, 6)); out[:, 0] = NO_TRADE; rg = H.max(1) - L.min(1)
    for i in range(20, n):
        if not (np.any(lo[i]) or np.any(hi[i]) or end[i]): continue
        u = rg[i - 20:i].mean() * LEVEL / O[i, 0]; a = lo[i] <= -stop; e = a.argmax() + 1 if a.any() else 390; x = max(lo[i, e - 1], -1.15 * stop) if a.any() else end[i]
        run = np.maximum.accumulate(np.maximum(hi[i, :e], 0)); out[i, :5] = np.array([stop, x, min(np.maximum(lo[i, :e], -1.15 * stop).min(), x, 0), run[-1], (run - np.maximum(lo[i, :e], -1.15 * stop)).max()]) * u
    return out


REGISTRY = {
    "orb_paper":   ("opening candle, stop far end, 10R, every day", lambda b: opening_candle(b, 1.0, 10.0, False)),
    "orb_50_15":   ("opening candle, stop 50%, 15R, every day", lambda b: opening_candle(b, 0.5, 15.0, False)),
    "orb_50_15g":  ("opening candle, stop 50%, 15R, no small gaps", lambda b: opening_candle(b, 0.5, 15.0)),
    "orb_100_5g":  ("opening candle, stop far end, 5R, no small gaps", lambda b: opening_candle(b, 1.0, 5.0)),
    "orb_100_3g":  ("opening candle, stop far end, 3R, no small gaps", lambda b: opening_candle(b, 1.0, 3.0)),
    "noise_band":  ("noise band with day stop, several entries a day", noise_band),
}


def news_days(ses):
    """Days on which a LucidDaily funded account stays flat (major US releases during the session)."""
    e = pd.read_csv(os.path.join(HERE, "knowledge", "data", "econ_events_red.csv")); e = e[e.event.isin(["consumer_confidence", "consumer_sentiment", "ism", "jolts", "fomc", "fed_minutes"])]
    days = set(e.release_date.astype(str)); r = os.path.join(HERE, "knowledge", "data", "red_days.csv")               # red_days.csv grows by itself, for the paper test
    if os.path.exists(r): q = pd.read_csv(r, dtype={"session": str}); days |= set(q.session[(q.k_red_any == 1) | (q.k_fomc_day == 1)])
    return np.isin(np.asarray(ses), list(days))


def table(names, bars): return {k: REGISTRY[k][1](bars) for k in names}


def from_csv(path, ses):
    """Trades of a new idea -> day table. Columns: date, stop (points), result (points, before costs), low, peak, optional cost, all at LEVEL.
    One row per day; several trades a day are one row each with a different `leg` and become separate legs."""
    d = pd.read_csv(path, dtype={"date": str}); d["leg"] = d.get("leg", 0); pos = {s: i for i, s in enumerate(ses)}; legs = []
    for _, g in d.groupby("leg"):
        if g.date.duplicated().any(): raise ValueError("one row per date and leg")
        miss = set(g.date) - set(pos); t = np.zeros((len(ses), 6)); t[:, 0] = NO_TRADE; g = g[~g.date.isin(miss)]; i = [pos[x] for x in g.date]
        if len(miss) > 0.02 * (len(g) + len(miss)): raise ValueError(f"{len(miss)} trade dates are not in the session calendar")
        pk = np.maximum(g.peak, 0); t[i] = np.stack([g.stop, g.result, np.minimum(np.minimum(g.low, g.result), 0), pk, pk - np.minimum(g.low, g.result), g.get("cost", pd.Series(COST, g.index))], 1); legs.append(t)
    return legs
