"""volta6/board.py - builds knowledge/volta6/LEADERBOARD.md and leaderboard.json from the books. Nothing is typed in by hand.   python -m volta6.board"""
import json, os
from . import registry as G

OUT = os.path.join(G.HERE, "knowledge", "volta6"); RANK = {"FORWARD VALIDATION": 0, "PROMISING": 1, "INCONCLUSIVE": 2, "FAILED": 3, "OPEN": 4}


def rows():
    out = []
    for a in sorted(os.listdir(G.ROOT)):
        ver = {v["id"]: v for v in G._read(a, "verdicts")}; res = G._read(a, "results")
        for r in G._read(a, "registrations"):
            if r.get("extends"): continue
            v = ver.get(r["id"], {}); n = len({x["variant"] for x in res if x["id"] == r["id"]}); out.append({"id": r["id"], "agent": a, "status": v.get("status", "OPEN"), "market": r["instrument"], "hypothesis": r["hypothesis"], "variants_run": n, "why": v.get("reason", ""), "again_if": v.get("revisit", "")})
    return sorted(out, key=lambda x: (RANK[x["status"]], x["id"]))


def main():
    R = rows(); json.dump(R, open(os.path.join(OUT, "leaderboard.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False); c = {s: sum(r["status"] == s for r in R) for s in RANK}; cut = lambda s, k: str(s).replace("|", "/").replace("\n", " ") if len(str(s)) <= k else str(s).replace("|", "/").replace("\n", " ")[:k].rsplit(" ", 1)[0] + " ..."
    T = ["# Volta 6 leaderboard: experiments, not validated strategies", "", f"{len(R)} hypotheses, {G.tried()} variants. " + ", ".join(f"{k}: {n}" for k, n in c.items() if n) + ".", "Built by `python -m volta6.board` from the agents' books. No entry has passed gate 1.", "", "| Id | Status | Market | Hypothesis | Variants | Why |", "|---|---|---|---|---|---|"]
    T += [f"| {r['id']} | {r['status']} | {cut(r['market'], 60)} | {cut(r['hypothesis'], 170)} | {r['variants_run']} | {cut(r['why'], 260)} |" for r in R]; open(os.path.join(OUT, "LEADERBOARD.md"), "w", encoding="utf-8").write("\n".join(T) + "\n"); print(c, G.tried())


if __name__ == "__main__": main()
