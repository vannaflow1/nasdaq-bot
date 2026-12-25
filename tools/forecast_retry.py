"""tools/forecast_retry.py - a second chance for tomorrow's forecast when the evening job failed or never ran.

Why (plain words): the forward tests F10/F12/F13 need the brain's forecast for a session BEFORE that session opens. It is
made once, by the evening job. On 11 Nov 2026 that job was cancelled while waiting in a queue, on 20 Nov CBOE refused the
download all evening - and the next sessions had to be skipped. This script notices that the row is missing and makes the
SAME forecast from the SAME closing option chain, quietly:
  * row already there               -> does nothing (so it can run as often as it likes)
  * never posts to Discord          -> it cannot post twice; the evening job still posts its own recap if it runs later
  * only for the coming session     -> a day whose session has opened stays skipped for ever (forward addendum, point 4)
  * only from the closing chain     -> CBOE republishes the file the next morning (quotes emptied, open interest renewed).
                                       A file stamped on a later New York date than the session is refused, not used.

Checked on 25 Dec 2026 with the saved history: CBOE's last stamp of the day is about 20:05 New York and then stands still
until the next morning (also over a holiday). The 25 Nov evening forecast, made again 24 h later on Thanksgiving, had all
15 inputs identical to 6 decimals.

Run:  python tools/forecast_retry.py --gate   prints need=yes / need=no (standard library only, no download)
      python tools/forecast_retry.py          makes the missing row in brain_preds.csv if it is needed and still allowed"""
import csv, json, math, os, sys, tempfile
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (HERE, os.path.join(HERE, "tools")):
    if p not in sys.path: sys.path.insert(0, p)
from watchdog import HOLIDAYS

PREDS = os.path.join(HERE, "brain_preds.csv")
NY, CT = ZoneInfo("America/New_York"), ZoneInfo("America/Chicago")
FIRST_TRY = time(17, 15)      # New York: after the evening job's own tries, and after the closing quotes have settled (~16:52)
SETTLED = time(16, 50)        # the chain must have been stamped after this on the session's own date
OPEN, MARGIN = time(8, 30), timedelta(minutes=5)      # Chicago; stop 5 minutes early so the row is also saved before the open


class Refused(Exception):
    """The forecast can no longer be made from the same inputs (or in time). The day stays skipped."""


def trading(d): return d.weekday() < 5 and d.isoformat() not in HOLIDAYS


def step(d, n):
    d += timedelta(days=n)
    while not trading(d): d += timedelta(days=n)
    return d


def before_open(nxt, now): return now < datetime.combine(nxt, OPEN, CT) - MARGIN


def target(now):
    """(session that just closed, next session) while a forecast is due and still allowed, else None."""
    ny = now.astimezone(NY); s = ny.date()
    if not trading(s) or ny.time() < FIRST_TRY: s = step(s, -1)
    nxt = step(s, 1)
    return (s, nxt) if before_open(nxt, now) else None


def has_row(s, nxt, path=PREDS):
    """True when the forecast for `nxt`, made from session `s`, exists and holds the stop input the forward tests read."""
    if not os.path.exists(path): return False
    with open(path) as fh: rows = list(csv.DictReader(fh))
    for r in rows:
        if r.get("date", "")[:10] == s.isoformat() and r.get("next_date", "")[:10] == nxt.isoformat():
            try:
                if math.isfinite(float(json.loads(r["feat"])["l_bot"])): return True
            except Exception: pass
    return False


def need(now, path=PREDS):
    t = target(now)
    if t is None: return None, "no forecast is due now (session open, or the evening job still has its turn)"
    if has_row(*t, path): return None, f"forecast for {t[1]} exists"
    return t, f"forecast for {t[1]} (from the {t[0]} close) is MISSING"


def holiday_repeat(now, path=PREDS):
    """True on a US holiday when the last session was already done: the evening job would only post the same recap again."""
    s = now.astimezone(NY).date()
    if s.weekday() > 4 or trading(s): return False
    last = step(s, -1); return has_row(last, step(last, 1), path)


def stamp_ny(stamp):
    """CBOE's file stamp ('2026-12-25 01:04:50', UTC) as New York time, or None if unreadable."""
    try: return datetime.fromisoformat(str(stamp)[:19]).replace(tzinfo=timezone.utc).astimezone(NY)
    except ValueError: return None


def republished(ts, stamp):
    """Reason text when the chain file was issued again after the evening of session `ts`, else None (also if unreadable)."""
    t = stamp_ny(stamp)
    if t and t.date() > ts: return f"option chain was republished {t:%d %b %H:%M} New York, not the {ts:%d %b} close"


def late(ts, nxt, stamp, now):
    """For the evening job: why this forecast must not be written, or None (always None on a normal evening)."""
    if not before_open(nxt, now): return f"the {nxt:%d %b} session has already opened"
    return republished(ts, stamp)


def check_chain(raw, s):
    """Raise Refused unless `raw` is the settled closing chain of session `s`, with quotes."""
    t = stamp_ny(raw.get("timestamp")); rows = raw["data"]["options"]
    if t is None: raise Refused("option chain has no readable time stamp")
    if t.date() != s or t.time() < SETTLED: raise Refused(f"option chain is stamped {t:%Y-%m-%d %H:%M} New York, not after the {s} close")
    last = max((str(r.get("last_trade_time") or "") for r in rows), default="")[:10]
    if last != s.isoformat(): raise Refused(f"newest option trade is from {last or 'never'}, not {s}")
    if sum((r.get("bid") or 0) > 0 and (r.get("ask") or 0) > 0 for r in rows) < 1000: raise Refused("closing quotes are gone")


def make(s, nxt, raw):
    """The evening job's own calculation, step for step (nasdaq_bot.evening -> brain_step -> brain.evening), without posts."""
    import brain, levels, nasdaq_bot as NB
    check_chain(raw, s)
    nqb, qb = brain.yahoo("NQ%3DF"), brain.yahoo("QQQ")       # first: if prices are missing nothing has been written yet
    with tempfile.TemporaryDirectory() as td:
        fp = os.path.join(td, "chain.json")
        with open(fp, "w") as fh: json.dump(raw, fh)
        text, ts, d, S = NB.run_qqq(fp)                       # gamma rank of the day (also adds the day to gex_history.csv)
    qn = NB._quintile(text); rng = levels.expected_range(d, S, ts, qn, S)
    im = rng["implied_pct"] / 100 if rng else float("nan")
    f = brain.features(d, S, ts, NB._rank(text), qn, im, nxt, nqb, qb)
    pr = brain.predict(f, float(nqb.close[ts]) if ts in nqb.index else None)
    if not before_open(nxt, datetime.now(timezone.utc)): raise Refused("the session opened while the forecast was being made")
    brain.log_pred(ts, nxt, f, pr)
    return f, pr


def main():
    if "--evening" in sys.argv: print("skip=" + ("yes" if holiday_repeat(datetime.now(timezone.utc)) else "no")); return 0
    t, why = need(datetime.now(timezone.utc)); print(why, file=sys.stderr)
    if "--gate" in sys.argv: print("need=" + ("yes" if t else "no")); return 0
    if not t: return 0
    import cboe
    try: f, pr = make(*t, cboe.chain("QQQ"))
    except Refused as e:
        print(f"::warning::no second-chance forecast for {t[1]}: {e}. The day stays skipped unless a later try succeeds."); return 0
    print(f"second-chance forecast written: {t[0]} -> {t[1]}, stop input {math.exp(f['l_bot']):.6f}, range {pr['pred']:.4f}")
    import sim_inputs
    return sim_inputs.main()


if __name__ == "__main__":
    sys.exit(main())
