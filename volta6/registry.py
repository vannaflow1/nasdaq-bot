"""volta6/registry.py - no registration, no test. Each agent has its own append-only file, so nobody overwrites anybody.

A registration is written BEFORE the run and holds all 17 fields. `harness.run` refuses to work without one and counts every variant."""
import datetime as dt, json, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.environ.get("VOLTA6_BOOK", os.path.join(HERE, "knowledge", "volta6", "agents"))
FIELDS = ("mechanism", "hypothesis", "instrument", "dataset", "sample_period", "entry", "exit", "known_at_decision", "baseline", "costs", "variants", "sample_unit", "test", "multiple_testing", "validation", "rejection", "forward_plan")
STATUS = ("PROMISING", "INCONCLUSIVE", "FAILED", "FORWARD VALIDATION")


def _file(agent, kind): os.makedirs(os.path.join(ROOT, agent), exist_ok=True); return os.path.join(ROOT, agent, kind + ".jsonl")


def _read(agent, kind): f = _file(agent, kind); return [json.loads(x) for x in open(f, encoding="utf-8")] if os.path.exists(f) else []


def _add(agent, kind, row):
    row = {"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), **row}
    with open(_file(agent, kind), "a", encoding="utf-8") as f: f.write(json.dumps(row, default=str) + "\n")
    return row


def register(agent, hid, **fields):
    """`variants` is the list of variant names that may be run. More can be added later with extend(), and they count too."""
    miss = [f for f in FIELDS if not fields.get(f)]
    if miss: raise ValueError(f"{hid}: missing {miss}")
    if not isinstance(fields["variants"], (list, tuple)): raise ValueError("variants must be a list of names")
    if any(r["id"] == hid for r in _read(agent, "registrations")): raise ValueError(f"{hid} is registered already; registrations are never changed")
    return _add(agent, "registrations", {"id": hid, **fields})


def extend(agent, hid, variants, why): return _add(agent, "registrations", {"id": hid, "extends": True, "variants": list(variants), "why": why})


def allowed(agent, hid, variant):
    r = [x for x in _read(agent, "registrations") if x["id"] == hid]
    if not r: raise ValueError(f"{hid} is not registered")
    if variant not in [v for x in r for v in x["variants"]]: raise ValueError(f"{hid}: variant '{variant}' was not registered beforehand")


def result(agent, hid, variant, numbers): return _add(agent, "results", {"id": hid, "variant": variant, **numbers})


def verdict(agent, hid, status, reason, revisit=""):
    if status not in STATUS: raise ValueError(status)
    return _add(agent, "verdicts", {"id": hid, "status": status, "reason": reason, "revisit": revisit})


def tried(agent=None):
    """Variants actually run (each counted once), for one agent or for everybody."""
    a = [agent] if agent else (sorted(os.listdir(ROOT)) if os.path.isdir(ROOT) else []); return len({(x, r["id"], r["variant"]) for x in a for r in _read(x, "results")})
