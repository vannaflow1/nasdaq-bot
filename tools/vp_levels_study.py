"""Step 1 study: do the owner's volume-profile levels attract reactions more than random levels?

Spec: owner's prompt of 11 Dec 2026, "Backtest prompt: daily value-area lines + LVN edges on NQ".
This is a STUDY, not a strategy: no trading rules, no family, no alpha slot.

Levels
  A  daily value-area lines: VAH/VAL (40% VA, dual-row expansion from the POC) of the last N
     completed Luxembourg-midnight-to-midnight days (variant --rth: 08:30-15:00 CT days).
  B  LVN edges of a rolling 25-trading-day composite, recomputed once per trading week
     (composite = the 25 trading days before the week's first trading day).
  C  confluence: an A line within D pt of a B edge (the A line's price is used).

Touch / reaction (per level, per trading day, window 02:00-15:00 CT)
  Touch    = first time price reaches the level in the window (first touch only).
             Level above the 02:00 open -> approached from below (a "resistance" touch), else from above.
  Reaction = after the touch, price moves X pt away on the side it came from before moving
             Y pt through the level. The touch bar itself can only count as a break (conservative);
             a bar that does both counts as a break; nothing by 15:00 = no reaction.

Placebo
  For every real level, 200 random levels on the same side of the 02:00 open, with the distance
  from the open drawn uniformly in |d| +/- max(10 pt, 20% of |d|), at least 10 pt from every real
  level (A and B) that day, snapped to the 0.25 tick.

Result
  Placebo touches are re-weighted to the real touches' (half-hour of touch x approach side), because
  levels touched later have less time left to react (on a pure random walk the unmatched comparison
  showed a false +2.5 pp). Primary result: reaction rate (real) - reaction rate (matched placebo), per level type and X/Y, with a 5-day moving-block
  bootstrap 90% range over days. Design years 2014-2021. The holdout (2022 - Jan 2026) is only run
  with --holdout, once: a look record is written and a second look is refused.

Rolls: prices are back-adjusted at each front-contract switch so that profiles spanning a roll stay
comparable (contract key if the file has one, otherwise a gap heuristic; see detect_rolls).

Usage
  python tools/vp_levels_study.py                      # design years, defaults
  python tools/vp_levels_study.py --rth                # RTH daily-profile variant
  python tools/vp_levels_study.py --check-1h           # 1-hour vs 1-minute profile comparison
  python tools/vp_levels_study.py --holdout            # ONE look at 2022-Jan 2026
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

TICK = 0.25
CT = ZoneInfo("America/Chicago")
LUX = ZoneInfo("Europe/Luxembourg")
XY_SETS = [(15.0, 7.5), (20.0, 10.0), (30.0, 15.0)]
TYPES = ["A", "B", "C"]


# ----------------------------------------------------------------------------- data loading

def _pick(keys, names):
    low = {k.lower(): k for k in keys}
    for n in names:
        if n in low:
            return low[n]
    return None


def _parse_dates(arr):
    a = np.asarray(arr)
    if np.issubdtype(a.dtype, np.datetime64):
        return pd.to_datetime(a).normalize()
    if np.issubdtype(a.dtype, np.integer) or np.issubdtype(a.dtype, np.floating):
        a = a.astype(np.int64)
        if a.min() > 19000000 and a.max() < 21000000:
            return pd.to_datetime(a.astype(str), format="%Y%m%d")
        raise ValueError(f"cannot read numeric dates like {a[:3]}")
    return pd.to_datetime(a.astype(str)).normalize()


def _parse_ts(arr):
    a = np.asarray(arr)
    if np.issubdtype(a.dtype, np.datetime64):
        return pd.to_datetime(a)
    if np.issubdtype(a.dtype, np.integer) or np.issubdtype(a.dtype, np.floating):
        a = a.astype(np.int64)
        m = np.nanmedian(np.abs(a))
        unit = "ns" if m > 1e17 else "us" if m > 1e14 else "ms" if m > 1e11 else "s" if m > 1e8 else "m"
        return pd.to_datetime(a, unit=unit)
    return pd.to_datetime(a.astype(str))


def load_year(path):
    """Return a DataFrame with ts (naive wall clock as stored), o,h,l,c,v and optional contract."""
    z = np.load(path, allow_pickle=True)
    keys = list(z.keys())
    ko = _pick(keys, ["open", "o"])
    kh = _pick(keys, ["high", "h"])
    kl = _pick(keys, ["low", "l"])
    kc = _pick(keys, ["close", "c"])
    kv = _pick(keys, ["volume", "vol", "v"])
    kt = _pick(keys, ["ts", "time", "times", "timestamp", "timestamps", "datetime", "dt", "t"])
    kd = _pick(keys, ["dates", "date", "day", "days", "session", "sessions", "session_date"])
    kk = _pick(keys, ["contract", "contracts", "symbol", "symbols", "sym", "expiry", "front"])
    if None in (ko, kh, kl, kc, kv):
        raise SystemExit(f"{path}: cannot find OHLCV arrays. Keys are {keys}. Add the names to load_year().")
    o, h, l, c, v = (np.asarray(z[k], dtype=float) for k in (ko, kh, kl, kc, kv))
    contract = np.asarray(z[kk]) if kk else None
    ks = _pick(keys, ["syms", "symbols_list", "contract_names"])
    if contract is not None and ks is not None and np.issubdtype(contract.dtype, np.integer):
        contract = np.asarray(z[ks]).astype(str)[contract]  # per-file codes -> contract names

    if o.ndim == 2:  # session grid: (days, minutes from 17:00 CT)
        if kd is None:
            raise SystemExit(f"{path}: 2-D price grid but no dates key. Keys are {keys}.")
        dates = _parse_dates(z[kd])
        nd, nm = o.shape
        # CME convention: the session for trading date D starts 17:00 CT on the previous calendar day.
        # If the stored dates include Sundays they are session START dates instead.
        starts_are_dates = (dates.dayofweek == 6).any()
        start = dates + pd.Timedelta(hours=17) - (pd.Timedelta(0) if starts_are_dates else pd.Timedelta(days=1))
        ts = (np.asarray(start, dtype="datetime64[m]")[:, None] + np.arange(nm).astype("timedelta64[m]")[None, :]).ravel()
        if contract is not None and contract.ndim == 1 and len(contract) == nd:
            contract = np.repeat(contract, nm)
        elif contract is not None and contract.shape == o.shape:
            contract = contract.ravel()
        df = pd.DataFrame({"ts": ts, "o": o.ravel(), "h": h.ravel(), "l": l.ravel(), "c": c.ravel(), "v": v.ravel()})
    else:
        if kt is None:
            raise SystemExit(f"{path}: flat arrays but no timestamp key. Keys are {keys}.")
        df = pd.DataFrame({"ts": _parse_ts(z[kt]), "o": o, "h": h, "l": l, "c": c, "v": v})
    if contract is not None and len(contract) == len(df):
        df["contract"] = contract.astype(str)
    df = df[np.isfinite(df[["o", "h", "l", "c"]]).all(axis=1) & (df.h >= df.l)]
    df["v"] = df["v"].fillna(0.0).clip(lower=0)
    return df


def load_all(data_dir):
    files = sorted(glob.glob(os.path.join(data_dir, "NQ_1m_*.npz")))
    if not files:
        raise SystemExit(f"no NQ_1m_<year>.npz files in {data_dir}")
    df = pd.concat([load_year(f) for f in files], ignore_index=True)
    df = df.sort_values("ts").drop_duplicates("ts", keep="last").reset_index(drop=True)  # never trust file order
    # Clock check (bug catalogue: timezone look-ahead). In Chicago time, the US cash open is 08:30,
    # so the busiest clock hour must be 08:00 or 09:00. UTC data would peak at 13-15.
    hv = df.groupby(df.ts.dt.hour).v.mean()
    peak = int(hv.idxmax())
    if peak in (13, 14, 15):
        print(f"[clock] busiest hour {peak}:00 looks like UTC -> converting to Chicago time")
        df["ts"] = df.ts.dt.tz_localize("UTC").dt.tz_convert(CT).dt.tz_localize(None)
    elif peak not in (8, 9):
        raise SystemExit(f"[clock] busiest hour is {peak}:00; expected 8 or 9 in Chicago time. Fix the clock first.")
    else:
        print(f"[clock] busiest hour {peak}:00 CT - consistent with Chicago time")
    for col in ("o", "h", "l", "c"):
        df[col] = np.round(df[col] / TICK) * TICK
    return df


# ----------------------------------------------------------------------------- rolls

def detect_rolls(df):
    """Return a list of (bar index of first bar of new contract, gap = new open - old close)."""
    if "contract" in df.columns:
        ch = np.flatnonzero(df.contract.values[1:] != df.contract.values[:-1]) + 1
        rolls = [(int(i), float(df.o.values[i] - df.c.values[i - 1])) for i in ch]
        print(f"[rolls] {len(rolls)} contract switches from the contract key")
        return rolls
    # Heuristic: in each Mar/Jun/Sep/Dec, the session boundary (first bar at/after 17:00 CT) on
    # calendar days 5-16 with the largest |open - previous close| is taken as the roll.
    ts = df.ts
    gap_before = (ts.diff() >= pd.Timedelta(minutes=30)).values
    idx = np.flatnonzero(gap_before)
    rolls = []
    tsv = ts.values
    sel = pd.DataFrame({"i": idx, "t": pd.to_datetime(tsv[idx])})
    sel["g"] = df.o.values[idx] - df.c.values[idx - 1]
    sel = sel[sel.t.dt.month.isin([3, 6, 9, 12]) & sel.t.dt.day.between(5, 16)]
    for (_, _), grp in sel.groupby([sel.t.dt.year, sel.t.dt.month]):
        j = grp.g.abs().idxmax()
        rolls.append((int(grp.i[j]), float(grp.g[j])))
    print(f"[rolls] no contract key: {len(rolls)} rolls by gap heuristic (check these gaps look like basis):")
    for i, g in rolls[-8:]:
        print(f"         {pd.Timestamp(tsv[i])}  gap {g:+.2f}")
    return rolls


def back_adjust(df, rolls):
    """Shift all prices before each roll by that roll's gap (continuous back-adjusted series)."""
    adj = np.zeros(len(df))
    for i, g in rolls:
        adj[:i] += g
    for col in ("o", "h", "l", "c"):
        df[col] = df[col].values + adj
    return df


# ----------------------------------------------------------------------------- profiles

def tick_profile(lo, hi, vol):
    """Volume spread evenly over each bar's ticks. Returns (base_tick, array of volume per tick)."""
    tl = np.rint(lo / TICK).astype(np.int64)
    th = np.rint(hi / TICK).astype(np.int64)
    base = tl.min()
    n = th.max() - base + 2
    d = np.zeros(n)
    w = vol / (th - tl + 1)
    np.add.at(d, tl - base, w)
    np.add.at(d, th - base + 1, -w)
    return int(base), np.cumsum(d)[:-1]


def to_rows(base, prof, R):
    """Group a tick profile into rows of R points. Row r covers [r*R, (r+1)*R)."""
    tpr = int(round(R / TICK))
    ticks = base + np.arange(len(prof))
    rows = np.floor_divide(ticks, tpr)
    r0 = rows[0]
    return int(r0), np.bincount(rows - r0, weights=prof)


def add_profiles(profs):
    base = min(b for b, _ in profs)
    top = max(b + len(p) for b, p in profs)
    out = np.zeros(top - base)
    for b, p in profs:
        out[b - base:b - base + len(p)] += p
    return base, out


def value_area(r0, rv, R, pct=0.40):
    """Standard dual-row value area. Returns (VAL, VAH) in price."""
    if rv.sum() <= 0:
        return None
    poc = int(np.argmax(rv))
    lo = hi = poc
    tot, target, n = rv[poc], pct * rv.sum(), len(rv)
    while tot < target and (lo > 0 or hi < n - 1):
        up = rv[hi + 1:min(hi + 3, n)].sum() if hi < n - 1 else -1.0
        dn = rv[max(lo - 2, 0):lo].sum() if lo > 0 else -1.0
        if up >= dn:
            k = min(2, n - 1 - hi)
            hi += k
            tot += up
        else:
            k = min(2, lo)
            lo -= k
            tot += dn
    return (r0 + lo) * R, (r0 + hi + 1) * R


def lvn_edges(r0, rv, R, F=0.5, W=3):
    """Edges of low-volume nodes: runs of >= W rows with 3-row smoothed volume < F * median row
    volume, with higher-volume rows on both sides. Edge prices are the boundaries where volume drops
    off: lower edge of the first LVN row and upper edge of the last LVN row."""
    if len(rv) < W + 2:
        return []
    k = np.ones(3)
    sm = np.convolve(rv, k, "same") / np.convolve(np.ones_like(rv), k, "same")
    thr = F * np.median(rv)
    low = sm < thr
    edges = []
    i, n = 0, len(rv)
    while i < n:
        if low[i]:
            j = i
            while j + 1 < n and low[j + 1]:
                j += 1
            if j - i + 1 >= W and i > 0 and j < n - 1:  # bounded by higher-volume rows on both sides
                edges += [(r0 + i) * R, (r0 + j + 1) * R]
            i = j + 1
        else:
            i += 1
    return edges


# ----------------------------------------------------------------------------- level construction

def build_days(df):
    ct = df.ts
    lux_date = ct.dt.tz_localize(CT, ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert(LUX).dt.date
    df["lux_date"] = lux_date
    df["ct_date"] = ct.dt.date
    mins = ct.dt.hour * 60 + ct.dt.minute
    df["in_window"] = (mins >= 120) & (mins < 900)  # 02:00-15:00 CT
    df["in_rth"] = (mins >= 510) & (mins < 900)  # 08:30-15:00 CT = 09:30-16:00 NY
    # Trading date = CT date of the window (Mon-Fri with a real window)
    w = df[df.in_window]
    cnt = w.groupby("ct_date").size()
    tdates = sorted(d for d, n in cnt.items() if n >= 300 and pd.Timestamp(d).dayofweek < 5)
    return tdates


PROFILE_BARS = 1


def prof_of(g):
    if PROFILE_BARS == 60:
        g = hourly_bars(g)
    return tick_profile(g.l.values, g.h.values, g.v.values)


def daily_profiles(df, key, mask, min_bars=120):
    out = {}
    sub = df[mask] if mask is not None else df
    for d, g in sub.groupby(key):
        if len(g) < min_bars or g.v.sum() <= 0:
            continue
        out[d] = prof_of(g)
    return out


def hourly_bars(g):
    """1-hour bars aligned to the exchange clock hour (as a 1-hour chart shows them)."""
    hb = g.groupby(g.ts.dt.floor("h")).agg(h=("h", "max"), l=("l", "min"), v=("v", "sum"))
    return hb


def level_sets(df, tdates, args):
    R, N = args.row, args.ndays
    if args.rth:
        dprof = daily_profiles(df, "ct_date", df.in_rth.values)
    else:
        dprof = daily_profiles(df, "lux_date", None)
    pdays = sorted(dprof)
    va = {d: value_area(*to_rows(*dprof[d], R), R) for d in pdays}

    # trading-day profiles for the LVN composite (CME session = Lux-independent; use CT trading date
    # of each bar's session: bars from 17:00 CT belong to the next date)
    sess_date = (df.ts + pd.Timedelta(hours=7)).dt.date
    tprof = {}
    for d, g in df.groupby(sess_date):
        if len(g) >= 300 and g.v.sum() > 0:
            tprof[d] = prof_of(g)
    tp_days = sorted(tprof)

    levels = {}
    pdays_arr = np.array(pdays, dtype=object)
    week_cache = {}
    for D in tdates:
        # A: last N completed profiles strictly before D
        k = np.searchsorted(pdays_arr, D)  # pdays are dates; Lux day D is not complete at 02:00 CT D
        prev = [pdays[j] for j in range(max(0, k - N), k)]
        A = sorted({p for d in prev if va[d] for p in va[d]})
        # B: weekly composite of the 25 trading days before the week's first trading day
        monday = D - dt.timedelta(days=pd.Timestamp(D).dayofweek)
        if monday not in week_cache:
            j = np.searchsorted(np.array(tp_days, dtype=object), monday)
            lb = tp_days[max(0, j - args.lookback):j]
            if len(lb) < args.lookback:
                week_cache[monday] = None
            else:
                b, p = add_profiles([tprof[x] for x in lb])
                week_cache[monday] = sorted(set(lvn_edges(*to_rows(b, p, R), R, args.F, args.W)))
        B = week_cache[monday]
        if B is None or len(prev) < N:
            continue
        Barr = np.array(B)
        C = [a for a in A if len(Barr) and np.min(np.abs(Barr - a)) <= args.D]
        levels[D] = {"A": np.array(A), "B": Barr, "C": np.array(C)}
    return levels, va, dprof


# ----------------------------------------------------------------------------- touch / reaction engine

def grid_outcomes(o0, hi, lo, glo, ghi, X, Y):
    """Outcome for every tick level in [glo, ghi] (ticks). Returns arrays over that grid:
    touched (bool), react (bool). Bars hi/lo are window bars in time order, o0 = window open."""
    n = len(hi)
    levels = (np.arange(glo, ghi + 1) * TICK)
    touched = np.zeros(len(levels), bool)
    react = np.zeros(len(levels), bool)
    tidx = np.full(len(levels), n)
    cmax = np.maximum.accumulate(hi)
    cmin = np.minimum.accumulate(lo)
    # suffix helpers built lazily per touch bar
    above = levels > o0
    below = levels < o0
    # --- levels above the open: touched from below at t = first cmax >= L
    La = levels[above]
    t = np.searchsorted(cmax, La, side="left")
    ok = t < n
    brk = np.searchsorted(cmax, La + Y, side="left")  # first bar with high >= L+Y (>= t automatically)
    rea = np.full(len(La), n)
    for tt in np.unique(t[ok]):
        m = ok & (t == tt)
        if tt + 1 >= n:
            continue
        fm = np.minimum.accumulate(lo[tt + 1:])  # running min after the touch bar
        # first j > tt with low <= L - X
        rea[m] = tt + 1 + np.searchsorted(-fm, -(La[m] - X), side="left")
    ta = ok
    ra = ok & (rea < n) & (rea < brk)
    tidx[above] = t
    # --- levels below the open: touched from above at t = first cmin <= L
    Lb = levels[below]
    t = np.searchsorted(-cmin, -Lb, side="left")
    ok = t < n
    brk = np.searchsorted(-cmin, -(Lb - Y), side="left")
    rea = np.full(len(Lb), n)
    for tt in np.unique(t[ok]):
        m = ok & (t == tt)
        if tt + 1 >= n:
            continue
        fm = np.maximum.accumulate(hi[tt + 1:])
        rea[m] = tt + 1 + np.searchsorted(fm, Lb[m] + X, side="left")
    tb = ok
    rb = ok & (rea < n) & (rea < brk)
    tidx[below] = t
    touched[above], react[above] = ta, ra
    touched[below], react[below] = tb, rb
    return touched, react, tidx


def placebo_levels(real, all_real, o0, rng, ndraw, avoid=10.0):
    out = []
    for L in real:
        d = L - o0
        if d == 0:
            continue
        ad, s = abs(d), np.sign(d)
        band = max(10.0, 0.2 * ad)
        got = np.empty(0)
        for _ in range(20):
            cand = o0 + s * rng.uniform(max(TICK, ad - band), ad + band, ndraw * 3)
            cand = np.round(cand / TICK) * TICK
            if len(all_real):
                cand = cand[np.min(np.abs(cand[:, None] - all_real[None, :]), axis=1) >= avoid]
            got = np.concatenate([got, cand])
            if len(got) >= ndraw:
                break
        out.append(got[:ndraw])
    return np.concatenate(out) if out else np.empty(0)


NBUCK = 26  # half-hour buckets of the 02:00-15:00 window
NSTRAT = 2 * NBUCK  # x approach side


def run_study(df, levels, dates, args, rng):
    """Per day, type and stratum (touch half-hour x approach side): real touches, real reactions[xy],
    placebo touches, placebo reactions[xy], plus level counts."""
    win = df[df.in_window]
    groups = {d: g for d, g in win.groupby("ct_date")}
    nxy = len(XY_SETS)
    rec = {T: {"rt": [], "rr": [], "pt": [], "pr": [], "rn": [], "pn": []} for T in TYPES}
    used = []
    for D in dates:
        if D not in levels or D not in groups:
            continue
        g = groups[D]
        hi, lo = g.h.values, g.l.values
        o0 = g.o.values[0]
        L = levels[D]
        all_real = np.concatenate([L["A"], L["B"]])
        glo = int(np.floor(lo.min() / TICK)) - 1
        ghi = int(np.ceil(hi.max() / TICK)) + 1
        outs = [grid_outcomes(o0, hi, lo, glo, ghi, X, Y) for X, Y in XY_SETS]
        tgrid = outs[0][2]
        used.append(D)

        def tally(lv):
            idx = np.rint(lv / TICK).astype(np.int64) - glo
            idx = idx[(idx >= 0) & (idx <= ghi - glo)]
            tch = outs[0][0][idx]
            above = (np.arange(glo, ghi + 1)[idx] * TICK) > o0
            strat = above.astype(int) * NBUCK + np.minimum(tgrid[idx] // 30, NBUCK - 1)
            st = strat[tch]
            t_ = np.bincount(st, minlength=NSTRAT).astype(float)
            r_ = np.stack([np.bincount(st, weights=o[1][idx][tch].astype(float), minlength=NSTRAT) for o in outs], 1)
            return t_, r_

        for T in TYPES:
            real = L[T]
            real = real[real != o0]
            pl = placebo_levels(real, all_real, o0, rng, args.ndraw)
            a, b = tally(real), tally(pl)
            rec[T]["rt"].append(a[0]); rec[T]["rr"].append(a[1]); rec[T]["rn"].append(len(real))
            rec[T]["pt"].append(b[0]); rec[T]["pr"].append(b[1]); rec[T]["pn"].append(len(pl))
    for T in TYPES:
        for k in rec[T]:
            rec[T][k] = np.asarray(rec[T][k], dtype=float)
    return rec, used


def rates(rt, rr, pt, pr):
    """rt, pt: (S,), rr, pr: (S,) for one X/Y. Returns real, raw placebo, time-matched placebo,
    real restricted to strata the placebo covers."""
    real = rr.sum() / rt.sum()
    raw = pr.sum() / pt.sum()
    ok = pt > 0
    w = rt * ok
    with np.errstate(invalid="ignore", divide="ignore"):
        matched = np.nansum(w * pr / np.where(ok, pt, 1)) / w.sum()
    real_ok = rr[ok].sum() / rt[ok].sum()
    return real, raw, matched, real_ok


def block_boot(r, xy, nboot, block, rng):
    rt, rr, pt, pr = r["rt"], r["rr"][:, :, xy], r["pt"], r["pr"][:, :, xy]
    n = len(rt)
    nb = int(np.ceil(n / block))
    out_raw, out_m = np.empty(nboot), np.empty(nboot)
    for b in range(nboot):
        st = rng.integers(0, n, size=nb)
        idx = ((st[:, None] + np.arange(block)[None, :]) % n).ravel()[:n]
        real, raw, matched, real_ok = rates(rt[idx].sum(0), rr[idx].sum(0), pt[idx].sum(0), pr[idx].sum(0))
        out_raw[b], out_m[b] = real - raw, real_ok - matched
    return np.nanpercentile(out_raw, [5, 95]), np.nanpercentile(out_m, [5, 95])


def summarize(rec, used, args, rng, label):
    res = {"label": label, "days": len(used), "first": str(used[0]) if used else None,
           "last": str(used[-1]) if used else None, "types": {}}
    years = np.array([d.year for d in used])
    for T in TYPES:
        r = rec[T]
        if len(r["rt"]) == 0 or r["rt"].sum() == 0:
            res["types"][T] = None
            continue
        tt = {"levels_per_day": float(r["rn"].mean()), "real_touches": int(r["rt"].sum()),
              "real_touch_rate": float(r["rt"].sum() / max(r["rn"].sum(), 1)),
              "placebo_touch_rate": float(r["pt"].sum() / max(r["pn"].sum(), 1)), "xy": {}}
        for j, (X, Y) in enumerate(XY_SETS):
            real, raw, matched, real_ok = rates(r["rt"].sum(0), r["rr"][:, :, j].sum(0), r["pt"].sum(0), r["pr"][:, :, j].sum(0))
            ci_raw, ci_m = block_boot(r, j, args.nboot, args.block, rng)
            yrs = {}
            for y in np.unique(years):
                m = years == y
                if r["rt"][m].sum() > 0:
                    a = rates(r["rt"][m].sum(0), r["rr"][m, :, j].sum(0), r["pt"][m].sum(0), r["pr"][m, :, j].sum(0))
                    yrs[int(y)] = float(a[3] - a[2])
            tt["xy"][f"{X:g}/{Y:g}"] = {"real": float(real), "placebo_raw": float(raw), "diff_raw": float(real - raw),
                                       "ci90_raw": [float(ci_raw[0]), float(ci_raw[1])],
                                       "placebo_matched": float(matched), "real_matched_strata": float(real_ok),
                                       "diff": float(real_ok - matched), "ci90": [float(ci_m[0]), float(ci_m[1])],
                                       "years_positive": sum(v > 0 for v in yrs.values()), "years": len(yrs),
                                       "by_year": yrs}
        res["types"][T] = tt
    return res


def report_md(res, args):
    lines = [f"## {res['label']}: {res['days']} days ({res['first']} to {res['last']})", "",
             f"Settings: rows {args.row} pt, profiles from {args.profile_bars}-min bars, A = last {args.ndays} "
             f"{'RTH' if args.rth else 'Lux-day'} profiles, B = {args.lookback}-day composite F={args.F} W={args.W}, "
             f"confluence D={args.D} pt, {args.ndraw} placebo draws per level.", "",
             "Primary = placebo matched to the real touches' half-hour and approach side. Raw = unmatched.", "",
             "| Type | X/Y | levels/day | touches | real | placebo (matched) | real - placebo | 90% range | years + | raw diff | raw 90% |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for T in TYPES:
        t = res["types"][T]
        if not t:
            lines.append(f"| {T} | - | no levels | | | | | | | | |")
            continue
        for k, x in t["xy"].items():
            lines.append(f"| {T} | {k} | {t['levels_per_day']:.1f} | {t['real_touches']} | {x['real_matched_strata']:.1%} | "
                         f"{x['placebo_matched']:.1%} | {x['diff']*100:+.1f} pp | {x['ci90'][0]*100:+.1f} to {x['ci90'][1]*100:+.1f} pp | "
                         f"{x['years_positive']}/{x['years']} | {x['diff_raw']*100:+.1f} pp | "
                         f"{x['ci90_raw'][0]*100:+.1f} to {x['ci90_raw'][1]*100:+.1f} |")
    lines += ["", "Touch rates (share of levels touched in 02:00-15:00): " + ", ".join(
        f"{T} real {res['types'][T]['real_touch_rate']:.0%} vs placebo {res['types'][T]['placebo_touch_rate']:.0%}"
        for T in TYPES if res["types"][T])]
    return "\n".join(lines)


def verdict(res):
    """Gate for step 2, per type: the 20/10 matched 90% range is above 0, the 15/7.5 and 30/15
    differences are also positive, and more than half the design years are positive at 20/10."""
    passed = []
    for T in TYPES:
        t = res["types"][T]
        if not t:
            continue
        x = t["xy"]
        if (x["20/10"]["ci90"][0] > 0 and x["15/7.5"]["diff"] > 0 and x["30/15"]["diff"] > 0
                and x["20/10"]["years_positive"] * 2 > x["20/10"]["years"]):
            passed.append(T)
    return passed


# ----------------------------------------------------------------------------- 1h vs 1m check

def check_1h(df, dprof_1m, args, sample_days=400):
    R = args.row
    days = sorted(dprof_1m)
    days = [d for d in days if pd.Timestamp(d).year <= 2021]
    rng = np.random.default_rng(7)
    pick = sorted(rng.choice(len(days), size=min(sample_days, len(days)), replace=False))
    key = "ct_date" if args.rth else "lux_date"
    sub = df[df.in_rth] if args.rth else df
    byd = {d: g for d, g in sub.groupby(key)}
    dva, dlvn = [], []
    for i in pick:
        d = days[i]
        g = byd[d]
        hb = hourly_bars(g)
        v1 = value_area(*to_rows(*dprof_1m[d], R), R)
        v60 = value_area(*to_rows(*tick_profile(hb.l.values, hb.h.values, hb.v.values), R), R)
        if v1 and v60:
            dva += [abs(v1[0] - v60[0]), abs(v1[1] - v60[1])]
    # LVN edges on 25-day composites at a sample of Mondays
    sess_date = (df.ts + pd.Timedelta(hours=7)).dt.date
    tdays = sorted(set(sess_date))
    gb = {d: g for d, g in df.groupby(sess_date)}
    for j in range(args.lookback, len(tdays), 40):
        if pd.Timestamp(tdays[j]).year > 2021:
            break
        lb = tdays[j - args.lookback:j]
        p1 = add_profiles([tick_profile(gb[x].l.values, gb[x].h.values, gb[x].v.values) for x in lb])
        p60 = []
        for x in lb:
            hb = hourly_bars(gb[x])
            p60.append(tick_profile(hb.l.values, hb.h.values, hb.v.values))
        p60 = add_profiles(p60)
        e1 = np.array(lvn_edges(*to_rows(*p1, R), R, args.F, args.W))
        e60 = np.array(lvn_edges(*to_rows(*p60, R), R, args.F, args.W))
        if len(e1) and len(e60):
            dlvn.append(float(np.mean(np.min(np.abs(e1[:, None] - e60[None, :]), axis=1) <= R)))
    dva = np.array(dva)
    out = {"va_lines_compared": int(len(dva)), "va_median_abs_diff_pt": float(np.median(dva)) if len(dva) else None,
           "va_p90_abs_diff_pt": float(np.percentile(dva, 90)) if len(dva) else None,
           "va_share_identical": float(np.mean(dva == 0)) if len(dva) else None,
           "lvn_composites": len(dlvn), "lvn_share_1m_edges_matched_within_row": float(np.mean(dlvn)) if dlvn else None}
    out["material_difference"] = bool((out["va_median_abs_diff_pt"] or 0) > R or (out["lvn_share_1m_edges_matched_within_row"] or 1) < 0.7)
    return out


# ----------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="knowledge/data/nq_full")
    ap.add_argument("--out", default="knowledge/research_out")
    ap.add_argument("--row", type=float, default=5.0)
    ap.add_argument("--ndays", type=int, default=5)
    ap.add_argument("--lookback", type=int, default=25)
    ap.add_argument("--F", type=float, default=0.5)
    ap.add_argument("--W", type=int, default=3)
    ap.add_argument("--D", type=float, default=10.0)
    ap.add_argument("--ndraw", type=int, default=200)
    ap.add_argument("--nboot", type=int, default=2000)
    ap.add_argument("--block", type=int, default=5)
    ap.add_argument("--rth", action="store_true", help="RTH (08:30-15:00 CT) daily profiles for type A")
    ap.add_argument("--check-1h", action="store_true")
    ap.add_argument("--no-roll-adjust", action="store_true")
    ap.add_argument("--holdout", action="store_true", help="ONE look at 2022-Jan 2026")
    ap.add_argument("--profile-bars", type=int, default=1, choices=[1, 60],
                    help="build profiles from 1-min bars (default) or 1-hour bars")
    ap.add_argument("--tag", default="")
    ap.add_argument("--seed", type=int, default=20261211)
    args = ap.parse_args()
    global PROFILE_BARS
    PROFILE_BARS = args.profile_bars
    os.makedirs(args.out, exist_ok=True)
    rng = np.random.default_rng(args.seed)
    variant = ("rth" if args.rth else "lux") + ("_1h" if args.profile_bars == 60 else "") + (f"_{args.tag}" if args.tag else "")

    look_file = os.path.join(args.out, "vp_levels_holdout_look.json")
    if args.holdout:
        if os.path.exists(look_file):
            raise SystemExit(f"holdout already looked at ({look_file}). A second look would have to be disclosed as a peek; refusing.")
        design_file = os.path.join(args.out, f"vp_levels_step1_design_{variant}.json")
        if not os.path.exists(design_file):
            raise SystemExit("run the design years first")
        d = json.load(open(design_file))
        if not d.get("gate_passed_types"):
            raise SystemExit("design years did not beat placebo: per the spec, stop. No holdout look.")

    df = load_all(args.data)
    if not args.no_roll_adjust:
        df = back_adjust(df, detect_rolls(df))
    tdates = build_days(df)
    print(f"[data] {len(df):,} bars, {len(tdates)} trading days {tdates[0]} to {tdates[-1]}")
    levels, va, dprof = level_sets(df, tdates, args)

    if args.check_1h:
        c = check_1h(df, dprof, args)
        print(json.dumps(c, indent=2))
        json.dump(c, open(os.path.join(args.out, f"vp_levels_1h_vs_1m_{variant}.json"), "w"), indent=2)

    if args.holdout:
        dates = [d for d in tdates if d.year >= 2022]
        label = "HOLDOUT 2022 - Jan 2026 (single look)"
    else:
        dates = [d for d in tdates if d.year <= 2021]
        label = "Design years 2014-2021"
    rec, used = run_study(df, levels, dates, args, rng)
    res = summarize(rec, used, args, rng, label)
    res["settings"] = vars(args)
    res["gate_passed_types"] = verdict(res)
    md = report_md(res, args)
    md += "\n\nGate (20/10 lower 90% bound > 0, other X/Y positive, most years positive): " + (", ".join(res["gate_passed_types"]) or "NONE - stop, nothing to trade")
    print(md)
    name = "holdout" if args.holdout else "design"
    json.dump(res, open(os.path.join(args.out, f"vp_levels_step1_{name}_{variant}.json"), "w"), indent=2, default=str)
    open(os.path.join(args.out, f"vp_levels_step1_{name}_{variant}.md"), "w").write(md + "\n")
    if args.holdout:
        json.dump({"looked_at": dt.datetime.now(dt.timezone.utc).isoformat(), "variant": variant},
                  open(look_file, "w"), indent=2)


if __name__ == "__main__":
    main()
