"""ledger.py - the ONE global trial ledger: append-only JSONL, hash-chained.

Rule: a test is registered BEFORE its result exists, and every registered test counts, also the ones nobody reported.

    L = Ledger()                                        # research/ledger/trials.jsonl
    tid = L.register("filings", "Insider buying clusters precede 20d outperformance", "3 insiders, 30d window",
                     alternative="greater")
    L.record(tid, n=812, effect=0.004, se=0.0019, t=2.1, p=0.018, status="done")
    L.verify(); L.count(); L.trials()

One line = one event: "register", "result", or "legacy" (a block of old tests that only adds to the count). Each line holds
the hash of the line before it. Nothing is ever edited: one result per trial, and a correction is a new trial.
Every event is also saved as its own file in events/<hash>.json. Files with different names cannot overwrite each other in a
git merge, so if a merge (e.g. `git pull --rebase -X theirs`), a cut or a deleted trials.jsonl loses lines, the leftover
event files show it: every read then raises LedgerError and names the lost trials. Losing BOTH copies is only visible with
a head() stored elsewhere (a commit message), passed to verify(expected_head=...). Only one branch should write."""
import fcntl, hashlib, json, math, os
from datetime import datetime, timezone
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "ledger", "trials.jsonl")
GENESIS = "genesis"
STATUSES = ("done", "not_testable", "error", "abandoned")     # facts only; pass/fail comes from the ledger-wide correction
ALTERNATIVES = ("two-sided", "greater", "less")
COLUMNS = ["id", "domain", "hypothesis", "variant", "alternative", "plan", "preregistered_at", "date", "n", "effect", "se",
           "t", "p", "status", "note"]


class LedgerError(ValueError):
    pass


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _hash(ev):
    body = {k: v for k, v in ev.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _norm(s):
    return " ".join(str(s).lower().split())


def trial_id(domain, hypothesis, variant):
    """The same test always has the same id, so it cannot be registered twice."""
    return hashlib.sha256(json.dumps([_norm(domain), _norm(hypothesis), _norm(variant)]).encode()).hexdigest()[:16]


def _num(name, v, lo=None, hi=None):
    if v is None: return None
    v = float(v)
    if not math.isfinite(v) or (lo is not None and v < lo) or (hi is not None and v > hi):
        raise LedgerError(f"{name}={v} is not a valid number")
    return v


class Ledger:
    def __init__(self, path=PATH):
        self.path = path

    # ---------------------------------------------------------------- reading
    def events(self):
        """All events, chain checked on the way. Raises LedgerError at the first line that does not fit."""
        out, prev, text = [], GENESIS, ""
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8", newline="") as f: text = f.read()
        if text and not text.endswith("\n"): raise LedgerError("last line is incomplete")
        for i, line in enumerate(text.split("\n")[:-1]):         # not splitlines(): that also splits inside a text
            try: ev = json.loads(line)
            except ValueError: raise LedgerError(f"line {i + 1} is not JSON")
            if ev.get("seq") != i or ev.get("prev") != prev or ev.get("hash") != _hash(ev):
                raise LedgerError(f"chain broken at line {i + 1}: a line was edited, removed, inserted or reordered")
            prev = ev["hash"]; out.append(ev)
        self._check_copies({e["hash"] for e in out})
        return out

    @property
    def copies(self):
        return os.path.join(os.path.dirname(os.path.abspath(self.path)), "events")

    def _check_copies(self, chain):
        saved = {f[:-5] for f in os.listdir(self.copies) if f.endswith(".json")} if os.path.isdir(self.copies) else set()
        lost = sorted(saved - chain)
        if lost:
            ids = []
            for h in lost[:10]:
                with open(os.path.join(self.copies, h + ".json"), encoding="utf-8") as f: e = json.load(f)
                ids.append(f"{e['event']} {e.get('id', e.get('source'))}")
            raise LedgerError(f"{len(lost)} events were lost from the ledger (merge, cut or deletion), still in events/: {ids}")
        if chain - saved: raise LedgerError(f"{len(chain - saved)} event copies are missing from events/")

    def head(self):
        ev = self.events()
        return ev[-1]["hash"] if ev else GENESIS

    def verify(self, expected_head=None):
        """True if the chain is intact. expected_head = a head() stored earlier; it must still be in the chain."""
        seen = [GENESIS] + [e["hash"] for e in self.events()]
        if expected_head is not None and expected_head not in seen:
            raise LedgerError("the stored head is not in this ledger: it was cut or rebuilt")
        return True

    def trials(self):
        """One row per registered trial, result columns empty until recorded."""
        rows = {}
        for e in self.events():
            if e["event"] == "register": rows[e["id"]] = {k: e.get(k) for k in COLUMNS}
            elif e["event"] == "result": rows[e["id"]].update({k: v for k, v in e.items() if k in COLUMNS and k != "id"})
        T = pd.DataFrame(list(rows.values()), columns=COLUMNS); T["status"] = T["status"].fillna("registered")
        for c in ("n", "effect", "se", "t", "p"): T[c] = pd.to_numeric(T[c])
        return T

    def count(self):
        """All tests ever: registered here + legacy blocks. `total` is the m for every multiple-testing correction."""
        ev = self.events(); reg = sum(e["event"] == "register" for e in ev); res = sum(e["event"] == "result" for e in ev)
        leg = sum(e["n_tests"] for e in ev if e["event"] == "legacy")
        return {"registered": reg, "with_result": res, "open": reg - res, "legacy": leg, "total": reg + leg}

    # ---------------------------------------------------------------- writing (append only)
    def _append(self, make):
        """make(events) -> new event bodies. Lock, check the whole chain, then append."""
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path + ".lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            old = self.events(); prev = old[-1]["hash"] if old else GENESIS; lines = []; new = []
            for j, body in enumerate(make(old)):
                ev = {"seq": len(old) + j, **body, "prev": prev}; ev["hash"] = prev = _hash(ev)
                lines.append(json.dumps(ev, sort_keys=True, ensure_ascii=False, allow_nan=False)); new.append(ev["hash"])
            os.makedirs(self.copies, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write("".join(x + "\n" for x in lines)); f.flush(); os.fsync(f.fileno())
            for h, x in zip(new, lines):
                with open(os.path.join(self.copies, h + ".json"), "w", encoding="utf-8") as f: f.write(x + "\n")

    def register(self, domain, hypothesis, variant="base", alternative="two-sided", plan=None):
        return self.register_many([dict(domain=domain, hypothesis=hypothesis, variant=variant, alternative=alternative, plan=plan)])[0]

    def register_many(self, items):
        """Register a whole grid at once (every variant is its own trial). plan = any JSON: data window, costs, stop rule..."""
        new = []
        for x in items:
            d, h, v = x["domain"], x["hypothesis"], x.get("variant", "base"); alt = x.get("alternative", "two-sided")
            if not (_norm(d) and _norm(h) and _norm(v)): raise LedgerError("domain, hypothesis and variant are required")
            if alt not in ALTERNATIVES: raise LedgerError(f"alternative must be one of {ALTERNATIVES}")
            new.append({"event": "register", "id": trial_id(d, h, v), "domain": d, "hypothesis": h, "variant": v,
                        "alternative": alt, "plan": x.get("plan")})

        def make(old):
            have = {e["id"] for e in old if e["event"] == "register"}
            for e in new:
                if e["id"] in have: raise LedgerError(f"already registered: {e['domain']} / {e['hypothesis']} / {e['variant']}")
                have.add(e["id"]); e["preregistered_at"] = _now()          # set here, never by the caller: no backdating
            return new
        self._append(make)
        return [e["id"] for e in new]

    def record(self, id, **result):
        self.record_many([dict(id=id, **result)])

    def record_many(self, items):
        """Items: id, n, effect, se, t, p, status, note. "done" needs n and p. One result per trial, for ever."""
        new = []
        for x in items:
            bad = set(x) - {"id", "n", "effect", "se", "t", "p", "status", "note"}
            if bad: raise LedgerError(f"unknown fields {sorted(bad)}")
            st = x.get("status", "done")
            if st not in STATUSES: raise LedgerError(f"status must be one of {STATUSES}")
            e = {"event": "result", "id": x["id"], "n": _num("n", x.get("n"), 0), "effect": _num("effect", x.get("effect")),
                 "se": _num("se", x.get("se"), 0), "t": _num("t", x.get("t")), "p": _num("p", x.get("p"), 0, 1), "status": st, "note": x.get("note")}
            if st == "done" and (e["n"] is None or e["p"] is None): raise LedgerError("a finished test needs n and p")
            if st == "done" and e["n"] < 2: raise LedgerError("a finished test needs at least 2 observations")
            if e["p"] == 0: raise LedgerError("p = 0 is not a real p-value: report the smallest p the test can give")
            new.append(e)

        def make(old):
            reg = {e["id"]: e["alternative"] for e in old if e["event"] == "register"}; done = {e["id"] for e in old if e["event"] == "result"}
            for e in new:
                if e["id"] not in reg: raise LedgerError(f"{e['id']} was not registered before its result")
                if e["id"] in done: raise LedgerError(f"{e['id']} already has a result: edits are refused, register a new trial")
                sign = {"greater": 1, "less": -1}.get(reg[e["id"]], 0)
                if e["p"] is not None and e["p"] < 0.5 and any(sign * (e[k] or 0) < 0 for k in ("effect", "t")):
                    raise LedgerError(f"p={e['p']} does not fit: the effect points against the registered '{reg[e['id']]}'")
                done.add(e["id"]); e["date"] = _now()
            return new
        self._append(make)

    def add_legacy(self, domain, n_tests, source):
        """Count old tests run outside this ledger (e.g. the price-strategy search). They carry no p-values, only weight."""
        if int(n_tests) != n_tests or n_tests < 1: raise LedgerError("n_tests must be a positive whole number")

        def make(old):
            if any(e["event"] == "legacy" and _norm(e["source"]) == _norm(source) for e in old):
                raise LedgerError(f"legacy source already counted: {source}")
            return [{"event": "legacy", "domain": domain, "n_tests": int(n_tests), "source": source, "date": _now()}]
        self._append(make)
