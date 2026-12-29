"""payout/forward.py - nightly paper test of the frozen payout policies on new sessions. No orders, no account, no money.

Runs after the nightly bar archive. Everything is recomputed from the archive, so a missed night repairs itself.
Rules: knowledge/payout/forward_rules.json (frozen). Output: knowledge/payout/forward.json and status.json["payout5"].
The gap rank needs the past 252 sessions: the repo's bars end on 30 Jan 2026 and the archive starts in October 2026, so it uses the sessions there are."""
import glob, json, os
import numpy as np, pandas as pd
from . import engine as E, strategies as S

K = os.path.join(E.HERE, "knowledge", "payout"); RULES, OUT, STATUS, SIM = os.path.join(K, "forward_rules.json"), os.path.join(K, "forward.json"), os.path.join(E.HERE, "status.json"), os.path.join(K, "sim_inputs.json")


def bars():
    import payout_forward as PF
    df = pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in sorted(glob.glob(os.path.join(PF.ARCHIVE, "NQ_*.csv.gz")))]); new = PF.archive_sessions(df); old = S.since(S.load(), "2025-01-01")
    return tuple(np.concatenate([np.asarray(a), np.asarray(b)]) for a, b in zip(old, new))


def gap_limit(past, look=252):
    """The next session is skipped when its gap is below this number: the same rule as strategies.gap_rank (bottom third of `look` sessions, itself included)."""
    p = np.asarray(past, float)[-(look - 1):]; p = np.sort(p[np.isfinite(p)]); return float(p[(len(p) + 1) // 3 - 1]) if len(p) >= 99 else float("nan")


def publish(b):
    """The one number the NinjaTrader simulation script needs each day. Sizes of past gaps only, no result of any trade."""
    g = gap_limit(S.gap_size(b)); ses = str(np.asarray(b[6])[-1])
    if np.isfinite(g): json.dump({"after_session": ses, "skip_gap_below": round(g, 6), "sessions_used": int(min(251, np.isfinite(S.gap_size(b)).sum())), "how_to_use": "gap = |09:30 open - last close| / mean day range of the last 14 sessions. No opening-candle trade when the gap is below skip_gap_below. Valid for the sessions right after after_session."}, open(SIM, "w"), indent=1)


def run(b, rules, news=None):
    ses = np.asarray(b[6]); live = np.where(ses >= rules["start"])[0]; names = sorted({s for p in rules["policies"].values() for s in p["eval"] + p["funded"]}); T = S.table(names, b)
    out = {"start": rules["start"], "sessions": len(live), "strategies": {}, "policies": {}}
    for k in names:
        t = T[k][live]; g = t[:, 0] < 1e8; r = (t[g, 1] - t[g, 5]) / (t[g, 0] + t[g, 5]); run_ = np.cumsum(r) if g.any() else np.zeros(1); low = float(run_.min()); limit = rules["retire_at_R"][k]
        out["strategies"][k] = {"trades": int(g.sum()), "total_R": round(float(run_[-1]), 2), "lowest_R": round(low, 2), "verdict": "RETIRED" if low <= limit else "TESTING" if len(live) < rules["review_at"] else "REVIEW",
                                "log": [{"session": s, "R": round(float(x), 3)} for s, x in zip(ses[live][g], r)]}
    for k, p in rules["policies"].items():
        if not len(live): out["policies"][k] = {**p, "accounts": 0, "cash": 0}; continue
        o, tr = E.play(p["plan"], [T[m] for m in p["eval"]], [p["eval_risk"] / len(p["eval"])] * len(p["eval"]), [T[m] for m in p["funded"]], [p["funded_risk"] / len(p["funded"])] * len(p["funded"]), live[None, :], news, trace=True)
        out["policies"][k] = {**p, "accounts": int(o[0, 7]), "passed": int(o[0, 8]), "payouts": int(o[0, 5]), "cash": round(float(o[0, 2])), "phase": "funded" if tr[-1, 1] else "evaluation", "profit_in_account": round(float(tr[-1, 2])),
                              "log": [{"session": s, "pnl": round(float(x[0])), "phase": "funded" if x[1] else "evaluation"} for s, x in zip(ses[live], tr)]}
    return out


def main():
    rules = json.load(open(RULES)); b = bars(); publish(b); out = run(b, rules, S.news_days(b[6])); json.dump(out, open(OUT, "w"), indent=1)
    s = json.load(open(STATUS)) if os.path.exists(STATUS) else {}
    s["payout5"] = [f"PAYOUT ENGINE (paper, no orders) - {out['sessions']} sessions since {rules['start']}"] + [f"{E.plans()[p['plan']]['name']}: ${p['cash']:+} after fees, {p['accounts']} accounts, {p.get('payouts', 0)} payouts" for p in out["policies"].values()]
    json.dump(s, open(STATUS, "w"), indent=1); print("\n".join(s["payout5"]))


if __name__ == "__main__": main()
