"""bad_days.py - forward-test days left out because the stored price is wrong (owner rule of 25 Dec 2026,
knowledge/forward_addendum_2026-12-25.md). Looks only at prices, never at trades or results.
  roll        NQ jumps > 0.5% against ES, YM and RTY within one cash-session minute and is still > 0.25% away 30 minutes later
  false price right after >= 5 missing minutes a price is > 1.5% off the last one and back within 0.5% two minutes later
A false price is NOT excluded when a second source confirmed it: put the day in CONFIRMED_REAL with that source."""
import glob, os
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR = os.path.join(HERE, "knowledge", "data", "archive")
CONFIRMED_REAL = {}                                              # "YYYY-MM-DD": "source"


def bars(mk, folder=DIR):
    f = sorted(glob.glob(os.path.join(folder, f"{mk}_*.csv.gz")))
    if not f: return pd.DataFrame(columns=["open", "high", "low", "close"])
    b = pd.concat([pd.read_csv(x, parse_dates=["ts"]) for x in f]).drop_duplicates("ts", keep="last").set_index("ts").sort_index()
    m = b.index.hour * 60 + b.index.minute; return b[(m >= 510) & (m < 900) & (b.index.dayofweek < 5)]


def false_prices(b):
    out = {}
    for day, g in b.groupby(b.index.strftime("%Y-%m-%d")):
        gap = g.index.to_series().diff().dt.total_seconds() / 60
        for t in g.index[(gap >= 6).values]:                     # 6 minutes apart = 5 missing
            last = g.close[g.index < t].iloc[-1]; x = g.loc[t]; far = max(abs(x[c] / last - 1) for c in ("open", "high", "low", "close"))
            back = g.close[(g.index >= t) & (g.index <= t + pd.Timedelta(minutes=2))]
            if far > 0.015 and (abs(back / last - 1) < 0.005).any(): out[day] = f"false price at {t:%H:%M} CT ({far:.1%} off)"
    return {d: w for d, w in out.items() if d not in CONFIRMED_REAL}


def rolls(b, others):
    out = {}; R = pd.concat([b.close / o.close for o in others], axis=1, sort=True).dropna()
    for day, g in R.groupby(R.index.strftime("%Y-%m-%d")):
        step = g.pct_change(); hit = step[(step > 0.005).all(axis=1) | (step < -0.005).all(axis=1)]
        for t in hit.index:
            before = g[g.index < t].tail(10).median(); later = g[g.index >= t + pd.Timedelta(minutes=30)]
            end = (later.iloc[0] if len(later) else g.iloc[-1]) / before - 1
            if (end > 0.0025).all() or (end < -0.0025).all(): out[day] = f"contract roll at {t:%H:%M} CT ({step.loc[t].mean():+.2%})"; break
    return out


def excluded(mk="NQ", folder=DIR):
    """{session: reason} for every stored day."""
    b = bars(mk, folder); others = [o for o in (bars(x, folder) for x in ("ES", "YM", "RTY") if x != mk) if len(o)]
    if not len(b): return {}
    return {**false_prices(b), **(rolls(b, others) if len(others) >= 2 else {})}


if __name__ == "__main__": print(excluded())
