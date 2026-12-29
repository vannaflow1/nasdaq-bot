"""volta6/search.py - has somebody tried this already? Searches the legacy registry and the new Volta 6 registrations and verdicts.

    python -m volta6.search "gold overnight"                     best match first
    python -m volta6.search "gamma" --status FAILED --theme options/gamma
    python -m volta6.search --count                              entries per status and theme (all, or of a search)"""
import argparse, collections, glob, json, math, os, re, textwrap

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BOOK = os.path.join(HERE, "knowledge", "volta6")
AGENTS = os.environ.get("VOLTA6_BOOK", os.path.join(BOOK, "agents")); WEIGHT = {"hypothesis": 4, "theme": 3, "market": 3, "mechanism": 2}      # every other field counts 1
SAME = {"nasdaq": "nq", "mnq": "nq", "crude": "oil", "cl": "oil", "gc": "gold", "orb": "opening", "gex": "gamma", "vol": "volatility", "fomc": "fed", "nfp": "jobs"}


def words(x): return [SAME.get(w, w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w) for w in re.findall(r"[a-z0-9]+", str(x).lower())]


def rows(path):
    if not os.path.exists(path): return
    for i, line in enumerate(open(path, encoding="utf-8"), 1):
        if line.strip():
            try: yield json.loads(line)
            except ValueError: print(f"(skipped unreadable line {i} of {path})")


def load():
    """Legacy entries, plus one entry per new hypothesis: its registration joined with its last verdict."""
    out = list(rows(os.path.join(BOOK, "legacy.jsonl")))
    for d in sorted(glob.glob(os.path.join(AGENTS, "*"))):
        new = {}; who = os.path.basename(d)
        for r in rows(os.path.join(d, "registrations.jsonl")):
            if r.get("extends") and r.get("id") in new: new[r["id"]]["variants"] = list(new[r["id"]].get("variants") or []) + list(r.get("variants") or [])
            else: new[r.get("id")] = {**r, "status": "REGISTERED", "market": r.get("instrument"), "source": f"agent {who}"}
        for v in rows(os.path.join(d, "verdicts.jsonl")): new.setdefault(v.get("id"), {"id": v.get("id"), "source": f"agent {who}"}).update(status=v.get("status"), reason=v.get("reason"), revisit_if=v.get("revisit"))
        out += new.values()
    return out


def search(query, items):
    q = set(words(query))
    if not q: return items
    docs = [{k: collections.Counter(words(v)) for k, v in e.items() if v is not None} for e in items]; full = [set().union(*d.values()) for d in docs]
    hit = lambda w, text: w in text or (len(w) > 4 and any(t.startswith(w) for t in text)); rare = {w: math.log(1 + len(items) / (1 + sum(hit(w, f) for f in full))) for w in q}; scored = []
    for i, (e, d, f) in enumerate(zip(items, docs, full)):
        found = [w for w in q if hit(w, f)]
        if found: scored.append((len(found) / len(q) * sum(rare[w] * max(WEIGHT.get(k, 1) for k, c in d.items() if hit(w, c)) for w in found), -i))
    return [items[-i] for _, i in sorted(scored, reverse=True)]


SHOW_CLOSED = False


def show(e):
    if e.get("shows_closed_years") and not SHOW_CLOSED: e = {**e, "result": "hidden: numbers from 2020 on or from an exam (--closed shows them, never use them for new ideas)", "reason": None}
    v = e.get("variants"); v = len(v) if isinstance(v, list) else v; what = " | ".join(str(x) for x in (e.get("market"), e.get("timeframe"), e.get("sample_period") or e.get("dataset"), f"{v} variants" if v else None) if x)
    out = [f"{e.get('id')}  {e.get('status')}  [{e.get('theme') or 'new'}]  {e.get('hypothesis') or ''}", what] + [f"{k}: {e[f]}" for k, f in (("result", "result"), ("why", "reason"), ("again if", "revisit_if"), ("source", "source")) if e.get(f)]
    return "\n".join(textwrap.fill(x, 150, initial_indent="" if n == 0 else "    ", subsequent_indent="      ") for n, x in enumerate(out) if x)


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m volta6.search", description="Search all earlier and new research."); p.add_argument("query", nargs="*"); p.add_argument("--status"); p.add_argument("--theme")
    p.add_argument("--count", action="store_true", help="only count per status and theme"); p.add_argument("--limit", type=int, default=10); p.add_argument("--closed", action="store_true", help="also show results from closed years"); a = p.parse_args(argv); items = load(); globals()["SHOW_CLOSED"] = a.closed
    if a.status: items = [e for e in items if str(e.get("status")).lower() == a.status.lower()]
    if a.theme: items = [e for e in items if a.theme.lower() in str(e.get("theme") or "").lower()]
    found = search(" ".join(a.query), items)
    if a.count:
        print(f"{len(found)} entries")
        for k in ("status", "theme"): print(f"{k}: " + ", ".join(f"{x or 'new'} {n}" for x, n in collections.Counter(e.get(k) for e in found).most_common()))
    elif not found: print("Nothing found.")
    else:
        print("\n\n".join(show(e) for e in found[:a.limit]))
        if len(found) > a.limit: print(f"\n{len(found) - a.limit} more (--limit {len(found)})")


if __name__ == "__main__": main()
