"""payout/data.py - the only door to prices for new ideas. The years an idea may see depend on its stage; the lock is in the code, not in a prompt.

    from payout import data
    gold = data.bars("gold")                                 # EXPLORATION: 2017-2019, New York time, stamp = START of the minute
    gold = data.bars("gold", "CONFIRMATION", idea="id")      # 2020-2021, only for an idea listed as frozen in knowledge/payout/ideas.json
    gold = data.bars("gold", "FROZEN EXAM", idea="id")       # 2022 - Jan 2026, only with Yannis's yes written there ("approved_by_yannis": date)
Costs per round trip in 1/10,000 of the price (today's fees plus 2 ticks on the micro contract): never use one market's cost for another."""
import json, os
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); IDEAS = os.path.join(HERE, "knowledge", "payout", "ideas.json")
STAGES = ("IDEA", "EXPLORATION", "CONFIRMATION", "FROZEN EXAM", "FORWARD TEST", "APPROVED", "REJECTED"); NEXT = {a: {b, "REJECTED"} for a, b in zip(STAGES[:5], STAGES[1:6])}
SPAN = {"EXPLORATION": ("2017-01-01", "2020-01-01"), "CONFIRMATION": ("2020-01-01", "2022-01-01"), "FROZEN EXAM": ("2022-01-01", "2026-01-31")}
MARKETS = {"gold": ("gc_1m.parquet", 1.5, 10.0), "oil": ("cl_1m.parquet", 6.0, 100.0)}      # file, cost in bp, dollars per point of one micro contract
LIMIT = {"CONFIRMATION": 10, "FROZEN EXAM": 5}


class Sealed(Exception): pass


def ideas(): return json.load(open(IDEAS, encoding="utf-8"))


def allowed(stage, idea=None, book=None):
    """Raises Sealed unless this idea may see the years of this stage."""
    if stage not in SPAN: raise Sealed(f"no prices belong to stage {stage}")
    if stage == "EXPLORATION": return SPAN[stage]
    book = book or ideas(); e = book["ideas"].get(idea)
    if not e: raise Sealed(f"{idea} is not in ideas.json")
    if e["status"] != stage: raise Sealed(f"{idea} has status {e['status']}, not {stage}")
    if not e.get("code_sha256"): raise Sealed(f"{idea}: rules and code are not frozen (code_sha256 is missing)")
    if stage == "FROZEN EXAM" and not e.get("approved_by_yannis"): raise Sealed(f"{idea}: the exam needs Yannis's clear yes")
    if book["used"][stage] > LIMIT[stage]: raise Sealed(f"all {LIMIT[stage]} looks at stage {stage} are used")
    return SPAN[stage]


def move(book, idea, to):
    """The only legal way to change a status: one step at a time, never silently upwards. Looks at sealed years are counted."""
    e = book["ideas"][idea]
    if to not in NEXT.get(e["status"], ()): raise ValueError(f"{idea}: {e['status']} -> {to} is not allowed")
    if to in LIMIT:
        if book["used"][to] >= LIMIT[to]: raise Sealed(f"all {LIMIT[to]} looks at stage {to} are used")
        book["used"][to] += 1
    if to == "APPROVED" and not e.get("approved_by_yannis"): raise Sealed("only Yannis approves")
    e["status"] = to; return book


def bars(market, stage="EXPLORATION", idea=None):
    a, b = (pd.Timestamp(x) for x in allowed(stage, idea)); f = MARKETS[market][0]                # Chicago + 1 hour = New York; cut while loading
    d = pd.read_parquet(os.path.join(HERE, "knowledge", "data", f), columns=["t", "contract", "open", "high", "low", "close", "volume"], filters=[("t", ">=", a), ("t", "<", b)]); d["ny"] = d.t + pd.Timedelta(hours=1)
    return d[d.ny.dt.dayofweek < 5].drop(columns="t").reset_index(drop=True)
