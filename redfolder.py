"""redfolder.py - today's red-folder (high-impact USD) events, live, for Volta's news filters.
Source: the free ForexFactory weekly calendar feed (nfs.faireconomy.media). Same columns as the history
(knowledge/data/econ_events_red.csv -> session table): k_red_any, k_red_count, k_red_premarket, k_red_session, k_fomc_day.
Surprises (k_*_surprise) are only filled in history. Any error -> no flags (strategies with news filters then skip)."""
import json, os, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, "knowledge", "redfolder_week.json")
NY = ZoneInfo("America/New_York")
URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
import re
# the same 12 event types as the history file (it counts weekly claims and consumer sentiment as red too)
RED = re.compile(r"\bCPI\b|Non-Farm|Nonfarm|Unemployment Claims|\bPPI\b|Retail Sales|\bGDP\b|ISM (Manufacturing|Services)|"
                 r"CB Consumer Confidence|Consumer Sentiment|JOLTS|FOMC|Federal Funds Rate", re.I)


DAYS = os.path.join(HERE, "knowledge", "data", "red_days.csv")   # one row per weekday: news slippage of the forward tests


def flags(d, day):
    ev = []
    for e in d:
        if e.get("country") != "USD" or not (str(e.get("impact", "")).lower() == "high" or RED.search(e.get("title", ""))): continue
        try: t = datetime.fromisoformat(e["date"]).astimezone(NY)
        except Exception: continue
        if str(t.date()) == day and t.hour * 60 + t.minute < 16 * 60: ev.append((t, e.get("title", "")))
    return ev


def _fomc(ev): return any("fomc" in t.lower() or "federal funds" in t.lower() for _, t in ev)


def remember(d):
    """Save every weekday of this calendar week. A later version of the same week replaces an earlier one."""
    import csv
    from datetime import timedelta
    ts = [datetime.fromisoformat(e["date"]).astimezone(NY).date() for e in d if e.get("date")]
    if not ts: return
    mid = sorted(ts)[len(ts) // 2]; mon = mid - timedelta(days=mid.weekday()); rows = {}
    if os.path.exists(DAYS):
        with open(DAYS, newline="") as f: rows = {r["session"]: r for r in csv.DictReader(f)}
    for i in range(5):
        day = str(mon + timedelta(days=i))                         # speeches are not in the history table, so they do not count here
        ev = [x for x in flags(d, day) if RED.search(x[1]) and not re.search(r"Speaks|Speech|Testif|Member", x[1], re.I)]
        rows[day] = {"session": day, "k_red_any": int(bool(ev)), "k_fomc_day": int(any(re.search(r"FOMC (Statement|Economic|Press)|Federal Funds Rate", t, re.I) for _, t in ev))}
    with open(DAYS, "w", newline="") as f:
        w = csv.DictWriter(f, ["session", "k_red_any", "k_fomc_day"], lineterminator="\n"); w.writeheader(); w.writerows(rows[k] for k in sorted(rows))


def week():
    try:
        d = json.loads(urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())
        json.dump(d, open(CACHE, "w"))
        try: remember(d)
        except Exception as e: print("red days not saved:", type(e).__name__, e)
        return d
    except Exception:
        return json.load(open(CACHE)) if os.path.exists(CACHE) else []


def today_flags(day=None):
    day = str(day or datetime.now(NY).date())
    ev = flags(week(), day)
    pre = [x for x in ev if x[0].hour * 60 + x[0].minute < 9 * 60 + 30]
    return {"k_red_any": float(bool(ev)), "k_red_count": float(len(ev)), "k_red_premarket": float(bool(pre)),
            "k_red_session": float(len(ev) > len(pre)), "k_fomc_day": float(_fomc(ev)),
            "red_events": [f"{t:%H:%M} ET {n}" for t, n in ev]}


if __name__ == "__main__":
    print(today_flags())
