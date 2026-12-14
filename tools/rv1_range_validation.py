"""RV1 validation (wish #56 part 2): does the realized-vol block improve Volta's next-day range forecast on 2022+?
Rule frozen BEFORE this ran: knowledge/frozen/RV1_range_design.json. Output: knowledge/research_out/rv1_range_validation.json
Run: python tools/rv1_range_validation.py"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = os.path.join(HERE, "knowledge")
sys.path.insert(0, os.path.join(HERE, "tools"))
import vol_jump_vrp_study as S

VAL_START, SEED = "2022-01-03", 20261214
A = ["l_impl", "l_rng", "l_rng5", "l_rng20"]; CJ = ["lc1", "lc5", "lc22", "lj"]


def main():
    S.END = "2099-12-31"                                     # use every session in strat_bars
    D = S.build()[0]
    for c in CJ: D[c + "_stale"] = D[c].shift(22)
    y = D.y_lrng.values; start = (D.session >= VAL_START).values
    fa = S.walk_forward(y, D[A].values, start)[0]
    fb = S.walk_forward(y, D[A + CJ].values, start)[0]
    fp = S.walk_forward(y, D[A + [c + "_stale" for c in CJ]].values, start)[0]
    ok = start & np.isfinite(fa) & np.isfinite(fb) & np.isfinite(fp) & np.isfinite(y)
    ea, eb, ep = (y[ok] - fa[ok]) ** 2, (y[ok] - fb[ok]) ** 2, (y[ok] - fp[ok]) ** 2
    rng = np.random.default_rng(SEED)
    r = S.dm(ea, eb, rng); pl = S.dm(ea, ep, rng)
    yy = D.yr.values[ok]; d = ea - eb
    per = {k: {"mean_gain": float(d[yy == k].mean()), "n": int((yy == k).sum())} for k in sorted(set(yy))}
    full = [k for k in ("2022", "2023", "2024", "2025")]
    yrs_ok = sum(per.get(k, {"mean_gain": -1})["mean_gain"] > 0 for k in full)
    checks = {"dm_p_lt_0.05": bool(r["p"] < 0.05), "ci_excludes_0": bool(r["ci"][0] > 0),
              "years_3_of_4": bool(yrs_ok >= 3), "beats_stale_placebo": bool(r["mean_gain"] > pl["mean_gain"])}
    out = {"design": "knowledge/frozen/RV1_range_design.json", "n": int(ok.sum()),
           "first": str(D.session.values[ok][0]), "last": str(D.session.values[ok][-1]),
           "rmse_log_range": {"A_volta_inputs": float(np.sqrt(ea.mean())), "B_plus_realized": float(np.sqrt(eb.mean())),
                              "placebo_stale_block": float(np.sqrt(ep.mean()))},
           "test": {k: (float(v) if not isinstance(v, (list, tuple)) else [float(x) for x in v]) for k, v in r.items()},
           "placebo": {"mean_gain": float(pl["mean_gain"]), "t": float(pl["t"])},
           "per_year": per, "full_years_right_sign": int(yrs_ok), "checks": checks,
           "verdict": "PASS" if all(checks.values()) else "FAIL"}
    os.makedirs(os.path.join(K, "research_out"), exist_ok=True)
    json.dump(out, open(os.path.join(K, "research_out", "rv1_range_validation.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
