"""a8 check 5: from the books, what could every look have seen, and does its 95% upper limit really exclude an effect of 3x cost? One-sided upper limit = effect + 1.645 se, effect counted in the REGISTERED direction."""
import json, re
import pandas as pd
R = "/home/claude/nasdaq-bot/knowledge/volta6/agents/"; COST = {"NQ": .71, "ES": 1., "YM": 1., "RTY": 1.6, "GC": 1.5, "CL": 6., "ZN": 2.}; out = []
KEY = {"a1_momentum": ("bp", "t"), "a2_reversion": ("fade_bp", "t_fade"), "a3_microstructure": ("mean", "t"), "a5_crossmarket": ("bp_per_sd", "t"), "a6_literature": ("bp", "t"), "m_round2": ("gross_bp", "t_gross"), "a4_volatility": ("quiet_bp", "t_quiet")}
for a, (e, t) in KEY.items():
    seen = {}
    for l in open(R + a + "/results.jsonl"): x = json.loads(l); seen[x["id"], x["variant"]] = x
    for (h, v), x in seen.items():
        E, T = x.get(e, x.get("slope_bp", x.get("bp", x.get("gross_bp")))), x.get(t, x.get("t_bp", x.get("t_gross", x.get("t"))))
        if E is None or not T: continue
        sg = -1 if h in ("A1-H3", "A5-H2", "A3-H2") and v not in ("eff_fear_blocks90_NQ", "eff_overnight_RTY", "strat_base", "NQ_breadth") or v == "NQ_breadth" else 1; m = [k for k in COST if re.search(rf"(^|_|-){k}($|_|-)", v)]; fix = {"A1-H2": 1.6, "L1": 6., "R2-H3": 2.2}.get(h) or {"band_ES_YM_RTY_mean": 1.2, "ES_YM_NQ_mean_vix_below20": .9, "pair_sides_and_legs": 2.3, "pair_hedged": 2.1}.get(v) or ({"A4-H2": 3.0, "A4-H3": 1.1}.get(h) if "pool" in v else None); c = fix or x.get("cost_bp") or (sum(COST[k] for k in m) if m else 1.0 if "mean" in v else .71); se = x["smallest_edge_seen_80pct"] / 2.49 * x["median_stop_bp"] if "smallest_edge_seen_80pct" in x else abs(E / T); T = E / se; out.append((a, h, v, x.get("n"), sg * E, sg * T, 3 * c, 2.84 * se, sg * E + 1.645 * se))
d = pd.DataFrame(out, columns=["agent", "hyp", "variant", "n", "effect", "t", "x3cost", "seen80_t2", "upper95"]); d["could_see_3x"] = d.seen80_t2 <= d.x3cost; d["excludes_3x"] = d.upper95 < d.x3cost; pd.set_option("display.width", 200); print(d.round(2).to_string()); print(d.groupby("hyp")[["could_see_3x", "excludes_3x"]].agg(["sum", "size"])); print("looks", len(d), "could have seen an effect of 3x cost with 80%:", int(d.could_see_3x.sum()), "| exclude 3x cost:", int(d.excludes_3x.sum()), "| median seen80 / 3x cost", round((d.seen80_t2 / d.x3cost).median(), 1))
