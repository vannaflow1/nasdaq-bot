"""Experiments 1-3. Usage: run_filters.py F-E1|F-E2|F-E3"""
import sys, json; from lib import *; from volta6 import registry as G
ME = "m_freq"; hid = sys.argv[1]
def cut(minutes):
    """Frozen signals() stops at k < 330 (15:00). Bars between 330 and `minutes` get k = 100 in a COPY, so the unchanged function accepts them."""
    F = f.copy(); F.loc[(f.k >= 330) & (f.k < minutes), "k"] = 100; return dict(F=F)
assert (E.signals(cut(330)["F"]) == E.signals(f)).all()
V = {"F-E1": {"no_break": lambda: dict(sig=E.signals(f, use_break=False))}, "F-E2": {"er30": lambda: dict(sig=E.signals(f, er=.30)), "er35_neighbour": lambda: dict(sig=E.signals(f, er=.35))},
     "F-E3": {"cut1530": lambda: cut(360), "cut1515_neighbour": lambda: cut(345)}}[hid]
base = trades(); base_late = trades(delay=2); out = {"base": metrics(base)}
for name, make in V.items():
    G.allowed(ME, hid, name); kw = make(); x = trades(**kw); late = trades(delay=2, **kw); r = metrics(x); r["paired"] = paired(x, base)
    r["later_total"] = float(late.net.sum()); r["later_base"] = float(base_late.net.sum()); r["double_cost_total"] = float(daily(x, mult=2).sum()); r["double_cost_base"] = float(daily(base, mult=2).sum())
    key = lambda t: list(zip(t.signal, t.side)); move = lambda t: list(zip(t.day, t.side)); kb, kx = set(key(base)), set(key(x)); mb, mx = set(move(base)), set(move(x))
    part = {}
    for lab, t, ks, ms in (("variant", x, kb, mb), ("baseline", base, kx, mx)):
        same = np.array([k in ks for k in key(t)]); mv = np.array([m in ms for m in move(t)]) & ~same; new = ~same & ~mv
        for n, k in (("identical", same), ("same_day_same_side_other_time", mv), ("day_and_side_only_here", new)): part[f"{lab}:{n}"] = [int(k.sum()), round(float(t.net[k].sum()), 1)]
    r["parts"] = part; r["new_days"] = int(len(set(x.day) - set(base.day))); r["lost_days"] = int(len(set(base.day) - set(x.day)))
    lead = x.merge(base, on=["day", "side"], suffixes=("", "_b")); lead = lead[lead.signal != lead.signal_b].drop_duplicates(["signal"]); r["earlier_share_of_retimed"] = float((lead.signal < lead.signal_b).mean()) if len(lead) else None
    y = [r["years"][k] > out["base"]["years"][k] for k in r["years"]]
    added = part["variant:day_and_side_only_here"][1] + part["variant:same_day_same_side_other_time"][1] - part["baseline:same_day_same_side_other_time"][1] - part["baseline:day_and_side_only_here"][1]
    ch = {"total_up": r["total"] > out["base"]["total"], "total_per_dd_not_worse": r["total_per_dd"] >= out["base"]["total_per_dd"], "added_alone_positive": part["variant:day_and_side_only_here"][1] > 0,
          "2_of_3_years": sum(y) >= 2, "later_better": r["later_total"] > r["later_base"], "double_cost_better": r["double_cost_total"] > r["double_cost_base"]}
    r["checks"] = ch; out[name] = r
    G.result(ME, hid, name, {k: v for k, v in r.items() if k != "months"})
    if "neighbour" not in name: G.verdict(ME, hid, "INCONCLUSIVE" if all(ch.values()) else "FAILED", "exploratory 2017-2019: " + ", ".join(k for k, v in ch.items() if not v) if not all(ch.values()) else "passes all exploratory checks: INTERESTING only")
json.dump(out, open(f"out_{hid}.json", "w"), indent=0, default=str)
for n, r in out.items(): print(n, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "months"}, default=str))
