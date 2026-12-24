"""tools/chain_series.py - intraday option mid-price series from the chain snapshots (wish #41, 15 Nov 2026).
tools/chain_snap.py (wish #23) stores one CBOE delayed chain per snapshot under knowledge/data/chains/<SYM>/<day>/<HHMM>.csv.gz.
This turns those snapshots into tidy time series for research:
  load(sym, start=None, end=None)   -> long table: one row per (quote_ts, contract) with mid, spread, rel_spread, moneyness
  atm_series(sym, ...)              -> one row per snapshot: spot, 0-DTE ATM call/put/straddle mid, ATM IV, spread, and the
                                       ATM call IV / put IV / put-call IV spread pc_atm_iv (wish #66, 24 Dec 2026)
  coverage(sym)                     -> per day: snapshots, first/last quote time, median / max gap in minutes
  vanna_series(sym, ...)            -> one row per snapshot: dealer net vanna (OI-weighted Black-Scholes), 25d risk reversal,
                                       ATM IV and their changes, and the vanna-implied hedge flow (wish #55, 11 Dec 2026)
  delta_series(sym, ...)            -> one row per snapshot: synthetic dealer net delta / gamma exposure and the implied
                                       delta-hedge flow, split into its spot (gamma) part and the rest (wish #62, 22 Dec 2026)
  oi_flow_series(sym, ...)          -> one row per DAY: delta-weighted open-interest change near the money (OI is daily, so
                                       this cannot be intraday) (wish #65, 24 Dec 2026)
Time axis = CBOE's own quote timestamp ('quote_ts'; observed to be UTC: the 09:59 NY fetch carries 14:59:16), never the
fetch time (no lookahead from fetch lag).
Mid is only computed for sane quotes (bid > 0, ask >= bid); otherwise NaN. Snapshots sharing a quote_ts are de-duplicated.
Honest limit: GitHub's 5-minute cron is heavily throttled - the first two weeks have ~5-8 snapshots per day (~50 min apart),
so this is an intraday series, not yet a true 5-minute one. coverage() reports the real cadence; never assume 5 minutes.
Research side only. Usage: python tools/chain_series.py [SYM]   (prints coverage + ATM series summary)"""
import glob, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(HERE, "knowledge", "data", "chains")


def _files(sym, start=None, end=None):
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, sym, "*", "*.csv.gz"))):
        if p.endswith("_surface.csv.gz"): continue
        day = os.path.basename(os.path.dirname(p))
        if (start and day < str(start)) or (end and day > str(end)): continue
        out.append(p)
    return out


def load(sym="QQQ", start=None, end=None):
    """Long table of every saved contract quote; one row per (quote_ts, expiration, cp, strike)."""
    parts = []
    for p in _files(sym, start, end):
        try: d = pd.read_csv(p)
        except Exception: continue                            # a truncated file never stops the series
        if d.empty: continue
        d["file"] = os.path.relpath(p, ROOT); parts.append(d)
    if not parts: return pd.DataFrame()
    d = pd.concat(parts, ignore_index=True)
    d["quote_ts"] = pd.to_datetime(d["quote_ts"], errors="coerce")
    d = d[d.quote_ts.notna()]
    ok = (d.bid > 0) & (d.ask >= d.bid)
    d["mid"] = np.where(ok, (d.bid + d.ask) / 2, np.nan)
    d["spread"] = np.where(ok, d.ask - d.bid, np.nan)
    d["rel_spread"] = d["spread"] / d["mid"]
    d["moneyness"] = d.strike / d.spot - 1
    d = d.sort_values(["quote_ts", "expiration", "strike", "cp", "file"])
    d = d.drop_duplicates(["quote_ts", "expiration", "cp", "strike"], keep="first")   # same CBOE quote fetched twice
    return d.reset_index(drop=True)


def atm_series(sym="QQQ", start=None, end=None, d=None):
    """One row per snapshot: nearest-expiry (0-DTE on expiry days) ATM call / put / straddle mid at the strike nearest spot."""
    d = load(sym, start, end) if d is None else d
    if d.empty: return pd.DataFrame()
    rows = []
    for ts, g in d.groupby("quote_ts"):
        g = g[g.expiration == g.expiration.min()]
        k = g.strike.iloc[(g.strike - g.spot).abs().argsort().iloc[0]]
        c, p = g[(g.strike == k) & (g.cp == "C")], g[(g.strike == k) & (g.cp == "P")]
        cm = float(c.mid.iloc[0]) if len(c) else np.nan; pm = float(p.mid.iloc[0]) if len(p) else np.nan
        rows.append({"quote_ts": ts, "spot": float(g.spot.iloc[0]), "expiration": g.expiration.iloc[0],
                     "dte": int(g.dte.iloc[0]), "atm_strike": k, "call_mid": cm, "put_mid": pm, "straddle_mid": cm + pm,
                     "atm_iv": float(pd.concat([c.iv, p.iv]).mean()) if len(c) + len(p) else np.nan,
                     "straddle_spread": float(c.spread.sum() + p.spread.sum()) if len(c) and len(p) else np.nan,
                     **_pc_iv(c, p)})
    return pd.DataFrame(rows)


def _pc_iv(c, p):
    """ATM call IV, put IV and their spread (put - call, vol points as fractions) at the atm_series strike (wish #66).
    An IV of 0 (CBOE's placeholder when it has no fit) counts as missing."""
    ci = float(c.iv.iloc[0]) if len(c) and c.iv.iloc[0] > 0 else np.nan
    pi = float(p.iv.iloc[0]) if len(p) and p.iv.iloc[0] > 0 else np.nan
    return {"call_iv": ci, "put_iv": pi, "pc_atm_iv": pi - ci}


def coverage(sym="QQQ", d=None):
    """Per day: number of distinct quote times, first / last quote time, median and max gap (minutes)."""
    d = load(sym) if d is None else d
    if d.empty: return pd.DataFrame()
    t = pd.Series(sorted(d.quote_ts.unique())); t = pd.to_datetime(t)
    rows = []
    for day, g in t.groupby(t.dt.date):
        gaps = g.diff().dt.total_seconds().dropna() / 60
        rows.append({"day": str(day), "snapshots": len(g), "first": g.iloc[0].strftime("%H:%M"),
                     "last": g.iloc[-1].strftime("%H:%M"),
                     "median_gap_min": round(float(gaps.median()), 1) if len(gaps) else np.nan,
                     "max_gap_min": round(float(gaps.max()), 1) if len(gaps) else np.nan})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ vanna proxy (wish #55)
# Vanna = d(delta)/d(vol) = -phi(d1) * d2 / sigma (Black-Scholes, r = q = 0; identical for calls and puts). Per contract it is
# computed from the snapshot's own spot, strike, IV and time to the 16:00 New York close of the expiry day, so nothing looks
# ahead. Dealer sign follows gexn / tools/options_daily.gex_norm (calls +, puts -), so the two series are comparable.
# Honest limits: (1) chain_snap keeps only a near-the-money subset of each chain (~200 QQQ rows), so this is the near-money
# vanna, not the whole book; (2) open interest is yesterday's (OCC updates it overnight), so intraday changes come from spot,
# IV and time, not new positions; (3) cadence = snapshot cadence (coverage(); ~15 min, never assume 5 min); (4) data start
# Nov 2026 only. A proxy for research questions - nothing here is a signal or tested against NQ.
from math import erf as _erf


def _vanna(spot, strike, iv, T):
    """Black-Scholes vanna per unit of vol (1.00 = 100 vol points); NaN when inputs are unusable."""
    spot, strike, iv, T = (np.asarray(x, float) for x in (spot, strike, iv, T))
    with np.errstate(divide="ignore", invalid="ignore"):
        st = iv * np.sqrt(T)
        d1 = (np.log(spot / strike) + 0.5 * iv * iv * T) / st
        d2 = d1 - st
        v = -np.exp(-0.5 * d1 * d1) / np.sqrt(2 * np.pi) * d2 / iv
    return np.where((iv > 0) & (T > 0) & (spot > 0) & (strike > 0), v, np.nan)


def _years_left(quote_ts, expiration):
    """Years from the (UTC) quote time to 16:00 New York on the expiry day; floored at 5 minutes."""
    q = pd.to_datetime(pd.Series(quote_ts)).dt.tz_localize("UTC")
    e = (pd.to_datetime(pd.Series(expiration)) + pd.Timedelta(hours=16)).dt.tz_localize("America/New_York").dt.tz_convert("UTC")
    sec = (e.values - q.values) / np.timedelta64(1, "s")
    return np.maximum(sec, 300.0) / (365.0 * 86400)


def _surface_rr(sym, start=None, end=None):
    """Per snapshot, first expiry with 7+ days left (from *_surface files): its ATM IV and 25-delta risk reversal (put25 - call25).
    A fixed 7+ day expiry keeps 0-DTE time decay out of the IV changes."""
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, sym, "*", "*_surface.csv.gz"))):
        day = os.path.basename(os.path.dirname(p))
        if (start and day < str(start)) or (end and day > str(end)): continue
        try: s = pd.read_csv(p)
        except Exception: continue
        s = s[(s.dte >= 7) & s.put25_iv.notna() & s.call25_iv.notna()]
        if s.empty: continue
        r = s.sort_values("dte").iloc[0]
        rows.append({"quote_ts": pd.to_datetime(r.quote_ts), "atm_iv": float(r.atm_iv), "rr25": float(r.put25_iv - r.call25_iv),
                     "iv_dte": int(r.dte)})
    cols = ["quote_ts", "atm_iv", "rr25", "iv_dte"]
    return pd.DataFrame(rows).drop_duplicates("quote_ts") if rows else pd.DataFrame(columns=cols)


def vanna_series(sym="QQQ", start=None, end=None, d=None):
    """One row per snapshot:
      net_vanna_sh   dealer delta change (shares) for +1 vol point: sum(sign * vanna * OI * 100 * 0.01)
      net_vanna_usd  the same in dollars (x spot)
      atm_iv, d_atm_iv   ATM IV of the first expiry with 7+ days left (iv_dte) and its change since the previous snapshot THAT DAY
      rr25, d_rr25   25d risk reversal of that expiry and its same-day change (skew dynamics)
      vanna_flow_usd previous snapshot's net_vanna_usd x d_atm_iv (vol points): the hedge flow the vol move implied
      gap_min        minutes since the previous snapshot that day (NaN for the first)
    IV of 0 (CBOE's placeholder for deep ITM 0-DTE) falls back to the other side's IV at the same strike/expiry, else dropped."""
    d = load(sym, start, end) if d is None else d
    if d.empty: return pd.DataFrame()
    d = d[(d.open_interest > 0)].copy()
    other = d.set_index(["quote_ts", "expiration", "strike", "cp"]).iv
    alt = d.assign(cp2=np.where(d.cp == "C", "P", "C"))
    alt_iv = other.reindex(pd.MultiIndex.from_frame(alt[["quote_ts", "expiration", "strike", "cp2"]])).values
    d["iv_used"] = np.where(d.iv > 0, d.iv, np.where(np.nan_to_num(alt_iv) > 0, alt_iv, np.nan))
    d["T"] = _years_left(d.quote_ts.values, d.expiration.values)
    d["vanna"] = _vanna(d.spot.values, d.strike.values, d.iv_used.values, d["T"].values)
    d = d[np.isfinite(d.vanna)]
    sign = np.where(d.cp == "C", 1.0, -1.0)
    d["vx"] = sign * d.vanna * d.open_interest * 100 * 0.01
    v = d.groupby("quote_ts").agg(spot=("spot", "first"), n=("vx", "size"), net_vanna_sh=("vx", "sum")).reset_index()
    v["net_vanna_usd"] = v.net_vanna_sh * v.spot
    v = v.merge(_surface_rr(sym, start, end), on="quote_ts", how="left")
    v = v.sort_values("quote_ts").reset_index(drop=True)
    day = v.quote_ts.dt.date
    v["gap_min"] = v.groupby(day).quote_ts.diff().dt.total_seconds() / 60
    v["d_atm_iv"] = v.groupby(day).atm_iv.diff()
    v["d_rr25"] = v.groupby(day).rr25.diff()
    v["vanna_flow_usd"] = v.groupby(day).net_vanna_usd.shift(1) * v.d_atm_iv * 100
    return add_vanna_spike(v)


SPIKE_LOOKBACK, SPIKE_MIN_HIST, SPIKE_K = 60, 20, 3.0


def add_vanna_spike(v, lookback=SPIKE_LOOKBACK, min_hist=SPIKE_MIN_HIST, k=SPIKE_K):
    """Vanna-spike columns (wish #64), trailing-only so nothing looks ahead:
      d_net_vanna_usd   change of net_vanna_usd since the previous snapshot THAT DAY (NaN for the day's first)
      abs_d_vanna_usd   its absolute value
      vanna_spike_ratio abs_d_vanna_usd / median of the previous `lookback` non-NaN abs changes (this row excluded);
                        NaN until `min_hist` earlier changes exist
      vanna_spike       True when vanna_spike_ratio >= k (False when the ratio is NaN)
    Honest limits: same as vanna_series - snapshot cadence (~15 min, not 5), near-money subset, data from Nov 2026 only,
    so a full-history spike flag cannot exist from free data. A descriptive research column, not a tested signal."""
    v = v.copy()
    day = v.quote_ts.dt.date
    v["d_net_vanna_usd"] = v.groupby(day).net_vanna_usd.diff()
    v["abs_d_vanna_usd"] = v.d_net_vanna_usd.abs()
    a = v.abs_d_vanna_usd.dropna()
    base = a.shift(1).rolling(lookback, min_periods=min_hist).median()
    v["vanna_spike_ratio"] = (a / base.where(base > 0)).reindex(v.index)
    v["vanna_spike"] = (v.vanna_spike_ratio >= k).fillna(False).astype(bool)
    return v


def delta_series(sym="QQQ", start=None, end=None, d=None):
    """Synthetic dealer delta exposure, one row per snapshot (wish #62). Uses CBOE's own delta/gamma per contract and the
    same dealer sign convention as vanna_series / GEX (dealers long calls, short puts: sign +1 calls, -1 puts):
      net_delta_sh     dealer net option delta in QQQ shares: sum(sign * delta * OI * 100)
      net_gamma_sh     dealer share-delta change per +$1 spot: sum(sign * gamma * OI * 100)
      net_delta_usd    net_delta_sh x spot
      d_spot           spot change since the previous snapshot THAT DAY
      hedge_flow_sh    shares dealers must trade to stay delta-flat since the previous snapshot = -(change in dealer delta)
                       on the n_matched contracts present in both snapshots (+ = dealers buy); NaN for the day's first
      gamma_flow_sh    its spot-driven part: -previous net_gamma_sh x d_spot
      other_flow_sh    the rest (charm, vanna, CBOE's own greek noise)
      hedge_flow_usd   hedge_flow_sh x spot;  gap_min  minutes since the previous snapshot that day
    Same honest limits as vanna_series: near-money subset only, yesterday's OI, the dealer sign is an assumption (not
    observed positioning), cadence ~15 min (never assume 5), data from Nov 2026 only. A research proxy, not a signal."""
    d = load(sym, start, end) if d is None else d
    if d.empty: return pd.DataFrame()
    d = d[(d.open_interest > 0) & d.delta.notna() & d.gamma.notna()].copy()
    sign = np.where(d.cp == "C", 1.0, -1.0)
    d["dx"] = sign * d.delta * d.open_interest * 100
    d["gx"] = sign * d.gamma * d.open_interest * 100
    v = d.groupby("quote_ts").agg(spot=("spot", "first"), n=("dx", "size"), net_delta_sh=("dx", "sum"),
                                  net_gamma_sh=("gx", "sum")).reset_index()
    v = v.sort_values("quote_ts").reset_index(drop=True)
    v["net_delta_usd"] = v.net_delta_sh * v.spot
    day = v.quote_ts.dt.date
    v["gap_min"] = v.groupby(day).quote_ts.diff().dt.total_seconds() / 60
    v["d_spot"] = v.groupby(day).spot.diff()
    # flows on MATCHED contracts only (same expiry/side/strike in both snapshots) so strikes entering or leaving the saved
    # near-money subset never show up as fake hedge flow
    prev = dict(zip(v.quote_ts, v.groupby(day).quote_ts.shift(1)))
    d["prev_ts"] = d.quote_ts.map(prev)
    key = ["expiration", "cp", "strike"]
    m = d.dropna(subset=["prev_ts"]).merge(d[key + ["quote_ts", "dx", "gx"]].rename(columns={"quote_ts": "prev_ts", "dx": "dx0",
                                                                                         "gx": "gx0"}), on=key + ["prev_ts"])
    m["d_spot"] = m.quote_ts.map(dict(zip(v.quote_ts, v.d_spot)))
    m["hf"] = -(m.dx - m.dx0); m["gf"] = -m.gx0 * m.d_spot
    f = m.groupby("quote_ts").agg(n_matched=("hf", "size"), hedge_flow_sh=("hf", "sum"), gamma_flow_sh=("gf", "sum")).reset_index()
    v = v.merge(f, on="quote_ts", how="left")
    v["other_flow_sh"] = v.hedge_flow_sh - v.gamma_flow_sh
    v["hedge_flow_usd"] = v.hedge_flow_sh * v.spot
    return v


def oi_flow_series(sym="QQQ", start=None, end=None, d=None, band=0.05):
    """Delta-weighted open-interest change, one row per DAY (wish #65, 24 Dec 2026).
    OCC publishes open interest once a day (overnight), so OI cannot give an intraday flow series: every snapshot of day D
    carries the OI as of D-1's close. This takes each day's FIRST snapshot and compares it with the previous saved day's
    first snapshot on the SAME contracts (expiry / side / strike present in both, expiry not yet passed):
      oi_delta_flow_sh  sum(delta_D * (OI_D - OI_prev)) * 100 over contracts with |strike/spot - 1| <= band, in shares.
                        Holder's view: + = net long delta was opened (calls bought / puts sold by whoever holds them);
                        dealers, if they are the other side, carry the negative.
      call_part_sh, put_part_sh   the same split by side;  d_oi_calls, d_oi_puts  raw OI changes (contracts)
      n_matched         contracts compared;  prev_day  the day compared against (gaps in the archive show up here)
    Row date D is known at D's first snapshot (OI from D-1's close), so nothing looks ahead. Honest limits: near-money subset
    only (chain_snap's saved rows), OI change mixes opening and closing trades, the trade side is not observed, data from
    Nov 2026 only. The intraday flow proxy remains delta_series (wish #62). A research series, not a tested signal."""
    d = load(sym, start, end) if d is None else d
    if d.empty: return pd.DataFrame()
    d = d[d.delta.notna()].copy()
    d["day"] = d.quote_ts.dt.date
    first = d.groupby("day").quote_ts.transform("min")
    f = d[d.quote_ts == first].copy()
    f = f[(f.strike / f.spot - 1).abs() <= band]
    key = ["expiration", "cp", "strike"]; days = sorted(f.day.unique()); rows = []
    for d0, d1 in zip(days[:-1], days[1:]):
        a, b = f[f.day == d0], f[f.day == d1]
        b = b[pd.to_datetime(b.expiration) >= pd.Timestamp(d1)]
        m = b.merge(a[key + ["open_interest"]].rename(columns={"open_interest": "oi0"}), on=key)
        if m.empty: continue
        m["doi"] = m.open_interest - m.oi0; m["x"] = m.delta * m.doi * 100
        c, p = m[m.cp == "C"], m[m.cp == "P"]
        rows.append({"date": str(d1), "prev_day": str(d0), "quote_ts": b.quote_ts.iloc[0], "spot": float(b.spot.iloc[0]),
                     "n_matched": len(m), "oi_delta_flow_sh": float(m.x.sum()), "call_part_sh": float(c.x.sum()),
                     "put_part_sh": float(p.x.sum()), "d_oi_calls": float(c.doi.sum()), "d_oi_puts": float(p.doi.sum())})
    v = pd.DataFrame(rows)
    if len(v): v["oi_delta_flow_usd"] = v.oi_delta_flow_sh * v.spot
    return v


if __name__ == "__main__":
    sym = sys.argv[1] if len(sys.argv) > 1 else "QQQ"
    d = load(sym)
    if d.empty: print(f"no {sym} snapshots under {ROOT}"); sys.exit(0)
    print(f"{sym}: {len(d)} contract quotes, {d.quote_ts.nunique()} snapshots, "
          f"{d.quote_ts.dt.date.nunique()} days, mid valid {d.mid.notna().mean():.0%}")
    print(coverage(sym, d).to_string(index=False))
    a = atm_series(sym, d=d)
    print(a.tail(8).to_string(index=False))
    v = vanna_series(sym, d=d)
    print(f"vanna proxy: {len(v)} snapshots, net_vanna_usd median {v.net_vanna_usd.median():,.0f}")
    print(v.tail(8).to_string(index=False))
    x = delta_series(sym, d=d)
    print(f"delta proxy: {len(x)} snapshots, net_delta_usd median {x.net_delta_usd.median():,.0f}, "
          f"corr(hedge flow, gamma part) {x.hedge_flow_sh.corr(x.gamma_flow_sh):.2f}")
    print(x.tail(8).to_string(index=False))
    o = oi_flow_series(sym, d=d)
    if len(o):
        print(f"OI delta-flow (daily): {len(o)} days, median |flow| {o.oi_delta_flow_sh.abs().median():,.0f} sh, "
              f"median contracts matched {o.n_matched.median():.0f}")
        print(o.tail(8).to_string(index=False))
