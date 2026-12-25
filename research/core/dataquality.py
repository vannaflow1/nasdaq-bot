"""research/core/dataquality.py - reusable data checks for Volta's stored market data. Read-only: never changes a file.

Every check takes a table, returns a list of Finding and looks only at the record itself and EARLIER records, so the
same function can guard a live feed or a backtest (check_ratio_shift reports at the point where the shift is confirmed).
  error = using this data as it is gives a wrong result      warn = incomplete or suspicious      info = good to know

    check_timestamps        duplicates, wrong order, stamps that are not whole minutes
    check_session_bars      missing minutes / missing days in the cash session (half days and holidays known)
    check_ohlc              impossible bars, missing or non-positive prices
    check_volume            negative volume, zero-volume minutes in the cash session
    check_bad_prints        a wick far outside the previous close and the bar's own close; zero-volume price jumps
    check_session_clock     timezone / daylight-saving error: volume must jump at the cash open, not an hour beside it
    check_contract_rolls    contract change inside the cash session (needs a contract column)
    check_ratio_shift       unlabelled roll: price / reference makes a lasting step
    check_calendar          missing trading days, records on days the market is closed
    check_quotes            zero, one-sided and crossed option markets
    check_staleness         quote older than allowed at the time it was fetched, same quote saved again
    check_snapshot_schedule missing days, late first, early last, long gaps, snapshots outside the session
    check_point_in_time     any record whose available_at is after its use time (or has no available_at)
    check_inputs_present    sessions without a required input (e.g. the stop forecast: the test silently skips the day)

CLI: python research/core/dataquality.py [--root REPO] [--start YYYY-MM-DD] [--history] [--json] [--fail]
Times: bars are Chicago wall clock, chain folders New York wall clock, chain quote_ts UTC."""
import argparse, glob, json, math, os, sys
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CASH_CT = (510, 900)                                  # 08:30-15:00 Chicago, minutes from midnight
CASH_NY = (570, 960)                                  # 09:30-16:00 New York
FEED_DELAY_MIN = 15                                   # CBOE's free chain: newest trade is never younger than 15 minutes
RANK = {"error": 0, "warn": 1, "info": 2}


@dataclass
class Finding:
    check: str
    severity: str
    source: str
    count: int
    detail: str
    examples: list = field(default_factory=list)


@dataclass
class Report:
    findings: list = field(default_factory=list)
    checked: dict = field(default_factory=dict)       # source -> rows / files looked at

    def add(self, found, source=None, n=None):
        self.findings += found
        if source is not None: self.checked[source] = n
        return self

    def count(self, severity): return sum(f.severity == severity for f in self.findings)

    @property
    def ok(self): return self.count("error") == 0

    def to_dict(self):
        return {"ok": self.ok, "errors": self.count("error"), "warnings": self.count("warn"), "checked": self.checked,
                "findings": [asdict(f) for f in sorted(self.findings, key=lambda f: RANK[f.severity])]}

    def summary(self):
        out = [f"{self.count('error')} errors, {self.count('warn')} warnings, {self.count('info')} notes in {len(self.checked)} sources"]
        for f in sorted(self.findings, key=lambda f: (RANK[f.severity], f.source)):
            ex = ", ".join(map(str, f.examples[:4])) + (" ..." if len(f.examples) > 4 else "")
            out.append(f"{f.severity.upper():5} {f.source}: {f.check} x{f.count} - {f.detail}" + (f" [{ex}]" if ex else ""))
        return "\n".join(out)


def _hit(check, severity, source, items, detail, limit=12):
    """One Finding for a list of examples, or nothing when the list is empty."""
    items = list(items)
    return [Finding(check, severity, source, len(items), detail, [str(x) for x in items[:limit]])] if items else []


# ------------------------------------------------------------------ US stock-market calendar (rules, no yearly upkeep)
SPECIAL_CLOSED = {date(2018, 12, 5), date(2025, 1, 9)}               # national days of mourning


def _nth(y, m, wd, n):
    d = date(y, m, 1); return d + timedelta((wd - d.weekday()) % 7 + 7 * (n - 1))


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100; d, e = divmod(b, 4); g = (8 * b + 13) // 25; h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4); l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451
    mo, da = divmod(h + l - 7 * m + 114, 31); return date(y, mo, da + 1)


def holidays(y):
    """Full-day closures of the US stock market in year y."""
    out = {_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _easter(y) - timedelta(2), _nth(y, 9, 0, 1), _nth(y, 11, 3, 4)}
    last_may = date(y, 5, 31); out.add(last_may - timedelta(last_may.weekday()))
    for m, d in [(1, 1), (7, 4), (12, 25)] + ([(6, 19)] if y >= 2022 else []):
        h = date(y, m, d)
        if h.weekday() == 6: out.add(h + timedelta(1))
        elif h.weekday() == 5:
            if m != 1: out.add(h - timedelta(1))                      # a Saturday New Year's Day is not moved
        else: out.add(h)
    return out | {d for d in SPECIAL_CLOSED if d.year == y}


def is_trading_day(d):
    d = pd.Timestamp(d).date(); return d.weekday() < 5 and d not in holidays(d.year)


def is_half_day(d):
    """13:00 New York close: day after Thanksgiving, 24 December, 3 July (when they are trading days)."""
    d = pd.Timestamp(d).date()
    return is_trading_day(d) and (d == _nth(d.year, 11, 3, 4) + timedelta(1) or (d.month, d.day) in ((12, 24), (7, 3)))


def trading_days(start, end):
    return [d.strftime("%Y-%m-%d") for d in pd.date_range(start, end, freq="B") if is_trading_day(d)]


# ------------------------------------------------------------------ bars: columns ts, open, high, low, close, volume[, sym]
def _minute(ts): return ts.dt.hour * 60 + ts.dt.minute


def _cash(b):
    m = _minute(b.ts); wd = b.ts.dt.weekday < 5
    return b[wd & (m >= CASH_CT[0]) & (m < CASH_CT[1])]


def check_timestamps(b, source="bars"):
    ts = pd.Series(pd.to_datetime(b["ts"])).reset_index(drop=True)
    back = ts[ts.diff() < pd.Timedelta(0)]
    return (_hit("bad_timestamp", "error", source, np.flatnonzero(ts.isna()), "rows whose time cannot be read")
            + _hit("duplicate_timestamp", "error", source, ts[ts.duplicated() & ts.notna()], "the same minute is stored twice")
            + _hit("out_of_order", "error", source, back, "time goes backwards")
            + _hit("off_minute_stamp", "warn", source, ts[ts.notna() & (ts != ts.dt.floor("min"))],
                   "stamps that are not whole minutes: last-price stubs, not real bars"))


def check_session_bars(b, source="bars", max_missing=0, start=None, end=None):
    """Cash-session minutes per trading day. start/end = the days that must exist (default: first..last day in the table)."""
    r = _cash(b); have = r.assign(d=r.ts.dt.strftime("%Y-%m-%d"), m=_minute(r.ts)).groupby("d").m.nunique()
    if not len(b): return _hit("no_bars", "error", source, ["empty"], "no bars at all")
    days = trading_days(start or b.ts.min().normalize(), end or b.ts.max().normalize())
    miss, part = [], []
    for d in days:
        need = (720 if is_half_day(d) else CASH_CT[1]) - CASH_CT[0]; n = int(have.get(d, 0))
        if n == 0: miss.append(d)
        elif need - n > max_missing: part.append(f"{d} ({need - n} of {need} min)")
    return (_hit("missing_session", "error", source, miss, "trading days without any cash-session bar")
            + _hit("missing_minutes", "warn", source, part, "cash sessions with missing minutes (forward-filled by the loaders)"))


def check_ohlc(b, source="bars"):
    p = b[["open", "high", "low", "close"]]; bad = p.isna().any(axis=1) | ~np.isfinite(p.astype(float)).all(axis=1)
    imp = ~bad & ((b.high < p.max(axis=1)) | (b.low > p.min(axis=1)))
    return (_hit("missing_price", "error", source, b.ts[bad], "bars with a missing price")
            + _hit("impossible_bar", "error", source, b.ts[imp], "high below or low above the bar's other prices")
            + _hit("non_positive_price", "error", source, b.ts[~bad & (p.min(axis=1) <= 0)], "price at or below zero"))


def check_volume(b, source="bars", max_zero_share=0.01):
    r = _cash(b); z = r[r.volume.fillna(0) == 0]
    out = _hit("negative_volume", "error", source, b.ts[b.volume < 0], "negative volume")
    if len(r) and len(z) / len(r) > max_zero_share:
        out += _hit("zero_volume", "warn", source, z.ts, f"{len(z) / len(r):.1%} of cash-session minutes have no volume")
    return out


def check_bad_prints(b, source="bars", mult=15.0, min_bp=50.0, stub_bp=25.0, window=60):
    """Compares each bar with the median range of the `window` bars BEFORE it. A wick counts only when it lies outside both
    the previous close and the bar's own close, i.e. price jumped away and came back inside one minute."""
    if len(b) < 2: return []
    pc = b.close.shift(1); med = (b.high - b.low).shift(1).rolling(window, min_periods=10).median()
    up = b.high - np.maximum(pc, b.close); dn = np.minimum(pc, b.close) - b.low; w = np.maximum(up, dn)
    bad = (w / pc * 1e4 > min_bp) & (w > mult * med.clip(lower=1e-9))
    jump = ((b.close / pc - 1).abs() * 1e4 > stub_bp) & (b.volume.fillna(0) == 0) & (b.ts.diff() <= pd.Timedelta(minutes=5))
    cash = pd.Series(b.index.isin(_cash(b).index), index=b.index)
    lab = [f"{t} ({x:.0f} bp)" for t, x in zip(b.ts[bad & cash], (w / pc * 1e4)[bad & cash])]
    oth = [f"{t} ({x:.0f} bp)" for t, x in zip(b.ts[bad & ~cash], (w / pc * 1e4)[bad & ~cash])]
    return (_hit("bad_print", "error", source, lab, "suspect cash-session wick (away and back in one minute): can fake a stop or target, confirm against a second source")
            + _hit("bad_print_overnight", "warn", source, oth, "same, outside the cash session: distorts overnight highs / lows")
            + _hit("zero_volume_jump", "warn", source, b.ts[jump & ~bad], "price jump on a bar without volume"))


def check_session_clock(b, source="bars", min_ratio=1.5, min_days=5):
    """Per month: median volume of the open minute / the minute before it, at 08:30 and one hour to either side.
    08:30 must show the biggest jump: news at 07:30 also lifts volume, so a jump alone does not prove the clock is right."""
    m = _minute(b.ts); wd = b.ts.dt.weekday < 5; keep = [449, 450, 509, 510, 569, 570]
    x = b[wd & m.isin(keep)].assign(m=m, d=b.ts.dt.normalize())
    if not len(x): return []
    p = x.pivot_table(index="d", columns="m", values="volume", aggfunc="sum").reindex(columns=keep); bad = []
    for mo, g in p.groupby(p.index.strftime("%Y-%m")):
        if g[510].notna().sum() < min_days: continue
        q = g.median(); r = {k: q[k] / max(q[k - 1], 1) if np.isfinite(q[k]) and np.isfinite(q[k - 1]) else 0 for k in (450, 510, 570)}
        if r[510] < min_ratio or r[510] < max(r[450], r[570]): bad.append(f"{mo} (08:30 x{r[510]:.1f}, 07:30 x{r[450]:.1f}, 09:30 x{r[570]:.1f})")
    return _hit("session_clock", "error", source, bad, "no volume jump at the 08:30 Chicago open: wrong timezone or daylight-saving shift")


def check_contract_rolls(b, source="bars", col="sym"):
    if col not in b or len(b) < 2: return []
    ch = b[(b[col] != b[col].shift(1)) & b[col].shift(1).notna()]; inside = ch.index.isin(_cash(ch).index)
    return (_hit("roll_in_session", "error", source, ch.ts[inside], "contract changes inside the cash session")
            + _hit("contract_roll", "info", source, ch.ts[~inside], "contract changes outside the cash session: yesterday's levels are not comparable"))


def check_ratio_shift(when, price, ref, source="bars", thresh=0.005, window=5, confirm=2):
    """An unlabelled roll moves price / reference to a new level and keeps it there. Each point is compared with the median of
    the `window` accepted points before it; `confirm` points in a row beyond `thresh` on the same side = a shift."""
    r = pd.Series(np.asarray(price, float) / np.asarray(ref, float), index=list(when)).replace([np.inf, -np.inf], np.nan).dropna()
    base, run, out = [], [], []
    for t, x in r.items():
        if len(base) >= window:
            d = x / float(np.median(base[-window:])) - 1
            if abs(d) > thresh and (not run or d * run[-1][1] > 0):
                run.append((t, d, x))
                if len(run) >= confirm:
                    out.append(f"{run[0][0]} ({run[0][1]:+.2%})"); base = [v for _, _, v in run] * window; run = []
                continue
            if abs(d) > thresh: run = [(t, d, x)]; continue
        run = []; base.append(x)
    return _hit("unlabelled_roll", "error", source, out, "price steps to a new level against its reference and stays: contract splice")


def check_calendar(days, start=None, end=None, source="series"):
    have = sorted({pd.Timestamp(d).strftime("%Y-%m-%d") for d in days})
    if not have and not (start and end): return _hit("no_days", "error", source, ["empty"], "no days at all")
    need = trading_days(start or have[0], end or have[-1])
    return (_hit("missing_trading_day", "error", source, sorted(set(need) - set(have)), "trading days without a record")
            + _hit("closed_market_day", "warn", source, [d for d in have if not is_trading_day(d)], "records on days the US market is closed"))


# ------------------------------------------------------------------ option quotes
def check_quotes(q, source="chain", max_zero_ask=0.02):
    """q: bid, ask. A zero bid alone is normal for far strikes; a zero ask is not a tradable market."""
    n = max(len(q), 1); bid, ask = q.bid.astype(float), q.ask.astype(float); out = []
    if not len(q): return _hit("no_quotes", "error", source, ["empty"], "snapshot without quotes")
    za = int((~(ask > 0)).sum()); dead = int((~(ask > 0) & ~(bid > 0)).sum()); cr = int(((bid > ask) & (ask > 0)).sum())
    if dead == len(q): return [Finding("dead_chain", "error", source, dead, "every bid and ask is zero or missing")]
    if za / n > max_zero_ask: out.append(Finding("zero_ask", "warn", source, za, f"{za / n:.0%} of quotes have no ask"))
    if cr: out.append(Finding("crossed_market", "warn", source, cr, "bid above ask"))
    if int((bid < 0).sum() + (ask < 0).sum()): out.append(Finding("negative_quote", "error", source, int((bid < 0).sum() + (ask < 0).sum()), "negative bid or ask"))
    return out


def _utc(x):
    s = pd.Series(pd.to_datetime(pd.Series(list(x)), errors="coerce"))
    if s.dt.tz is None: raise ValueError("times must carry a timezone (tz-aware)")
    return s.dt.tz_convert("UTC")


def check_staleness(fetched_at, quote_ts, source="chain", max_age_min=5.0, labels=None):
    """Both timezone-aware. Also catches quotes stamped later than their fetch (clock or timezone error)."""
    f, q = _utc(fetched_at), _utc(quote_ts); age = (f - q).dt.total_seconds() / 60
    lab = pd.Series(list(labels) if labels is not None else f.astype(str))
    old = (age > max_age_min); rep = q.duplicated() & q.notna()
    return (_hit("stale_quote", "error", source, [f"{l} ({a:.0f} min)" for l, a in zip(lab[old], age[old])], f"quote more than {max_age_min:g} min older than its fetch")
            + _hit("repeated_quote", "warn", source, lab[rep], "the same quote time saved again")
            + _hit("quote_in_future", "error", source, lab[age < -max_age_min], "quote stamped after its fetch: clock or timezone error")
            + _hit("no_quote_time", "error", source, lab[q.isna() | f.isna()], "no readable quote or fetch time"))


def check_snapshot_schedule(stamps, days=None, source="chain", first_by=30, last_within=15, max_gap=30, delay=FEED_DELAY_MIN):
    """stamps: naive New York fetch times. days: days that must exist. Limits in minutes from the open / before the close."""
    s = pd.Series(pd.to_datetime(list(stamps))).sort_values(); g = {k: v for k, v in s.groupby(s.dt.strftime("%Y-%m-%d"))}
    need = list(days) if days is not None else (trading_days(s.min(), s.max()) if len(s) else [])
    late, early, gaps, outside, uncovered, preopen = [], [], [], [], [], []
    for d, v in sorted(g.items()):
        m = (v.dt.hour * 60 + v.dt.minute).to_numpy()
        if not is_trading_day(d): outside.append(f"{d} (closed, {len(m)})"); continue
        close = 780 if is_half_day(d) else CASH_NY[1]; x = m[m <= close + delay]
        if (m > close + delay).any(): outside.append(f"{d} ({int((m > close + delay).sum())} after {close // 60}:00)")
        if (m - delay < CASH_NY[0]).any(): preopen.append(d)
        if not len(x) or x[0] > CASH_NY[0] + first_by: late.append(f"{d} {v.iloc[0]:%H:%M}")
        if not len(x) or x[-1] < close - last_within: early.append(f"{d} {v.iloc[len(x) - 1] if len(x) else v.iloc[-1]:%H:%M}")
        if len(x) and x[-1] - delay < close - last_within: uncovered.append(d)
        if len(x) > 1 and np.diff(x).max() > max_gap: gaps.append(f"{d} ({int(np.diff(x).max())} min)")
    return (_hit("missing_day", "error", source, [d for d in need if d not in g], "trading days without a snapshot")
            + _hit("late_first_snapshot", "warn", source, late, f"first snapshot more than {first_by} min after the open")
            + _hit("early_last_snapshot", "warn", source, early, f"last snapshot more than {last_within} min before the close")
            + _hit("snapshot_gap", "warn", source, gaps, f"more than {max_gap} min between snapshots")
            + _hit("outside_session", "warn", source, outside, "snapshots while the market is closed: old quotes, not new data")
            + _hit("close_not_covered", "info", source, uncovered, f"with the {delay}-min feed delay the newest quotes end more than {last_within} min before the close")
            + _hit("preopen_content", "info", source, preopen, f"first snapshot holds quotes from before the open ({delay}-min feed delay)"))


# ------------------------------------------------------------------ point in time
def check_point_in_time(d, source="table", available="available_at", used="used_at", label=None):
    """A record may be used only when available_at <= used_at. Mixed naive / aware times are refused, not guessed."""
    if available not in d or used not in d: raise KeyError(f"needs columns {available} and {used}")
    a, u = pd.to_datetime(d[available], errors="coerce"), pd.to_datetime(d[used], errors="coerce")
    if (a.dt.tz is None) != (u.dt.tz is None): raise ValueError("one time has a timezone and the other has none")
    lab = d[label].astype(str) if label else pd.Series(d.index.astype(str), index=d.index)
    late = a > u
    return (_hit("used_before_available", "error", source, [f"{l} (available {x}, used {y})" for l, x, y in zip(lab[late], a[late], u[late])],
                 "record used before it was available: look-ahead")
            + _hit("unknown_availability", "error", source, lab[a.isna() | u.isna()], "no availability or use time: cannot be shown to be causal"))


def check_inputs_present(needed, have, source="inputs", what="input"):
    h = {str(x)[:10] for x in have}
    return _hit("missing_input", "error", source, [str(x)[:10] for x in needed if str(x)[:10] not in h], f"sessions without {what}: skipped by the test")


# ------------------------------------------------------------------ Volta's stored data
def load_archive(root, mk):
    fs = sorted(glob.glob(os.path.join(root, "knowledge", "data", "archive", f"{mk}_*.csv.gz")))
    return pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in fs], ignore_index=True) if fs else pd.DataFrame()


def load_history(root, year):
    z = np.load(os.path.join(root, "knowledge", "data", "nq_full", f"NQ_1m_{year}.npz"), allow_pickle=True)
    return pd.DataFrame({"ts": z["ts"].astype("datetime64[m]").astype("datetime64[ns]"), "open": z["o"], "high": z["h"], "low": z["l"],
                         "close": z["c"], "volume": z["v"], "sym": np.asarray(z["syms"])[z["sym"]]})


def bar_checks(b, source, start=None, end=None):
    out = check_timestamps(b, source)
    clean = b[b.ts == b.ts.dt.floor("min")].drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    for f in (check_ohlc, check_volume, check_bad_prints, check_session_clock, check_contract_rolls): out += f(clean, source)
    return out + check_session_bars(clean, source, start=start, end=end)


def scan_chains(root, sym, start=None):
    """All chain snapshots of one symbol -> (findings, files read)."""
    rows, out, src = [], [], f"chains {sym}"; per = {}
    for p in sorted(glob.glob(os.path.join(root, "knowledge", "data", "chains", sym, "*", "[0-9][0-9][0-9][0-9].csv.gz"))):
        day, hm = os.path.basename(os.path.dirname(p)), os.path.basename(p)[:4]
        if start and day < start: continue
        t = pd.Timestamp(f"{day} {hm[:2]}:{hm[2:]}")
        try: q = pd.read_csv(p, usecols=["quote_ts", "spot", "bid", "ask"])
        except Exception as e: out.append(Finding("unreadable_file", "error", src, 1, type(e).__name__, [f"{day}/{hm}"])); continue
        rows.append((t, q.quote_ts.iloc[0] if len(q) else None, q.spot.iloc[0] if len(q) else np.nan))
        for f in check_quotes(q, src): per.setdefault((f.check, f.severity), []).append(f"{day}/{hm}")
    names = {"dead_chain": "snapshots where every bid and ask is zero", "zero_ask": "snapshots with more than 2% of asks at zero",
             "crossed_market": "snapshots with a bid above its ask"}
    for (c, sev), ex in per.items(): out += _hit(c, sev, src, ex, names.get(c, c))
    if rows:
        t = pd.Series([r[0] for r in rows]); lab = t.dt.strftime("%Y-%m-%d/%H%M")
        out += check_staleness(t.dt.tz_localize("America/New_York"), pd.to_datetime(pd.Series([r[1] for r in rows]), utc=True), src, labels=lab)
        out += check_snapshot_schedule(t, source=src)
    return out, rows


def spot_series(rows):
    """Chain spot at the time it was valid: quote_ts minus the feed delay, Chicago wall clock."""
    s = pd.DataFrame(rows, columns=["fetch", "quote_ts", "spot"])
    q = pd.to_datetime(s.quote_ts, utc=True); f = s.fetch.dt.tz_localize("America/New_York").dt.tz_convert("UTC")
    ok = ((f - q).dt.total_seconds() / 60).between(-5, 5)
    s["ts"] = (q - pd.Timedelta(minutes=FEED_DELAY_MIN)).dt.tz_convert("America/Chicago").dt.tz_localize(None).dt.floor("min")
    return s[ok & s.spot.notna()][["ts", "spot"]].drop_duplicates("ts")


def run(root=ROOT, start=None, history=False):
    R = Report(); nq = pd.DataFrame()
    for mk in ("NQ", "ES", "YM", "RTY", "GC", "CL"):
        b = load_archive(root, mk)
        if start and len(b): b = b[b.ts >= start].reset_index(drop=True)
        if not len(b): continue
        if mk == "NQ": nq = b
        d0 = b.ts.min(); d0 = d0.normalize() + pd.Timedelta(days=int(_minute(pd.Series([d0]))[0] > CASH_CT[0]))
        R.add(bar_checks(b, f"archive {mk}", start=d0), f"archive {mk}", len(b))
    for sym in ("QQQ", "NDX"):
        out, rows = scan_chains(root, sym, start)
        if not rows: continue
        R.add(out, f"chains {sym}", len(rows))
        if sym == "QQQ" and len(nq):
            m = nq.merge(spot_series(rows), on="ts"); m = _cash(m)
            R.add(check_ratio_shift(m.ts, m.close, m.spot, "archive NQ vs QQQ spot"), "archive NQ vs QQQ spot", len(m))
    if len(nq):
        d0 = nq.ts.min().normalize() + pd.Timedelta(days=1); d1 = nq.ts.max().normalize()
        fp = os.path.join(root, "qqq_closes.csv")
        if os.path.exists(fp):
            q = pd.read_csv(fp); days = q.iloc[:, 0].astype(str).str[:10]; days = days[days >= f"{d0:%Y-%m-%d}"]
            R.add(check_calendar(days, d0, d1, "qqq_closes.csv"), "qqq_closes.csv", len(days))
        fp = os.path.join(root, "brain_preds.csv")
        if os.path.exists(fp):
            p = pd.read_csv(fp); have = []
            for nd, f in zip(p.next_date, p.feat):
                try:
                    if math.isfinite(float(json.loads(f)["l_bot"])): have.append(str(nd)[:10])
                except (ValueError, KeyError, TypeError): pass
            R.add(check_inputs_present([d for d in trading_days(d0, d1) if not is_half_day(d)], have, "brain_preds.csv", "a stop forecast"), "brain_preds.csv", len(p))
    if history:
        for f in sorted(glob.glob(os.path.join(root, "knowledge", "data", "nq_full", "*.npz"))):
            y = os.path.basename(f)[6:10]; b = load_history(root, y); R.add(bar_checks(b, f"NQ history {y}"), f"NQ history {y}", len(b))
    return R


def main(argv=None):
    a = argparse.ArgumentParser(description="Check Volta's stored bars and option chains (read-only)")
    a.add_argument("--root", default=ROOT); a.add_argument("--start", help="ignore data before this day")
    a.add_argument("--history", action="store_true", help="also check the 2014-2026 NQ minute history (slower)")
    a.add_argument("--json", action="store_true"); a.add_argument("--fail", action="store_true", help="exit code 1 when there are errors")
    o = a.parse_args(argv); R = run(o.root, o.start, o.history)
    if not R.checked: print(f"no data found under {o.root}"); return 2
    print(json.dumps(R.to_dict(), indent=1, default=str) if o.json else R.summary())
    return int(o.fail and not R.ok)


if __name__ == "__main__":
    sys.exit(main())
