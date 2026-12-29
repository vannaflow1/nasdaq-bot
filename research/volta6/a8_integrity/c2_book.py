"""a8 check 2: the books. Unregistered or unrun variants, results before registration, reruns whose numbers changed, missing verdicts."""
import json, os
R = "/home/claude/nasdaq-bot/knowledge/volta6/agents"; J = lambda a, k: [json.loads(x) for x in open(f"{R}/{a}/{k}.jsonl")]; tot = 0; H = 0
for a in sorted(os.listdir(R)):
    if not os.path.exists(f"{R}/{a}/results.jsonl"): continue
    g, s, v = J(a, "registrations"), J(a, "results"), J(a, "verdicts"); reg = {}; ids = [x["id"] for x in g if not x.get("extends")]; H += len(ids)
    for x in g:
        for k in x["variants"]: reg.setdefault((x["id"], k), x["at"])
    run = {}
    for x in s: run.setdefault((x["id"], x["variant"]), []).append(x)
    tot += len(run); print(f"\n{a}: hypotheses {len(ids)}, variants run {len(run)}, rows {len(s)}"); print("  run but not registered", [k for k in run if k not in reg]); print("  registered, never run", [k for k in reg if k not in run]); print("  result before registration", [k for k, x in run.items() if k in reg and x[0]["at"] < reg[k]]); print("  no verdict", [i for i in ids if i not in {x["id"] for x in v}])
    for k, x in run.items():
        for y in x[1:]:
            d = {q: (x[0].get(q), y.get(q)) for q in y if q != "at" and x[0].get(q) != y.get(q)}
            if d: print("  RERUN CHANGED", k, str(d)[:420])
print("\ntotal hypotheses", H, "variants", tot)
