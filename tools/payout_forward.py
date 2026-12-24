"""tools/payout_forward.py - daily paper test of the payout strategy ("steady" playbook in tools/payout_policy.py), no orders.

Runs by itself after the nightly bar archive: replays every complete NQ session since START through the published noise-band rule
with the day stop, then through paper LucidFlex 50K accounts, buying a new paper evaluation whenever one ends. Everything is
recomputed from the archive each night, so a missed run repairs itself. The rules below were written before the first test day:
  START        2026-12-28 (first session after the rules were fixed on 24 Dec 2026)
  REVIEW_AT    no verdict before this many sessions
  RETIRE_AT_R  stop if the running total falls this low, at any time
This is a paper record, not a family: it spends no alpha slot, and it cannot start an evaluation (knowledge/frozen/eval_rule.json
still governs F10 only; this strategy needs the owner's own decision). It shares days with F10, so never add the two together.
Output: knowledge/payout_forward.json, status.json["payout"]."""
import glob, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
import payout_policy as PP

ARCHIVE = os.path.join(HERE, "knowledge", "data", "archive"); OUT = os.path.join(HERE, "knowledge", "payout_forward.json"); STATUS = os.path.join(HERE, "status.json")
START, REVIEW_AT, RETIRE_AT_R, PLAN, PLAYBOOK = "2026-12-28", 120, -12.0, "lucid_flex_50k", "steady"
MIN_BARS, ROLL_JUMP = 380, 0.005


def archive_sessions(df):
    """Complete 08:30-15:00 Chicago sessions as arrays, plus the previous close (none on a contract-roll jump)."""
    df = df.drop_duplicates("ts", keep="last").set_index("ts").sort_index(); X, days, pc, prev, last = [], [], [], np.nan, df.index[0]
    jump = (df.open / df.close.shift(1) - 1).abs()
    for d, g in df.between_time("08:30", "14:59").groupby(lambda t: t.date()):
        if len(g) < MIN_BARS: prev, last = (np.nan if len(g) < 30 else float(g.close.iloc[-1])), g.index[-1]; continue      # holiday, early close or a gap in the archive
        g = g.reindex(pd.date_range(f"{d} 08:30", periods=390, freq="min")); g["close"] = g.close.ffill().bfill(); g["volume"] = g.volume.fillna(0.0)
        for c in ("open", "high", "low"): g[c] = g[c].fillna(g.close)
        roll = False
        if d.month % 3 == 0 and 8 <= d.day <= 22:                                                     # quarterly roll window: look for a price jump outside the session
            t1 = pd.Timestamp(d) + pd.Timedelta(hours=8.5); roll = bool((jump[(jump.index > last) & (jump.index <= t1)] > ROLL_JUMP).any())
        X.append(g[["open", "high", "low", "close", "volume"]].to_numpy(float)); days.append(str(d)); pc.append(np.nan if roll else prev); prev, last = float(g.close.iloc[-1]), g.index[-1]
    X = np.array(X); return (*[X[:, :, j] for j in range(5)], np.array(pc), np.array(days))


def run(bars, P, start=START):
    """Day results and the paper accounts from `start` on."""
    ses, lo, hi, end = PP.day_paths(bars=bars); _, res = PP.day_results((ses, lo, hi, end), PP.STOP, PP.CAPS + (PP.NO_CAP,)); O, H, L = bars[:3]
    rng = H.max(1) - L.min(1); a, cap, f = PP.PLAYBOOKS[PLAYBOOK]; days, accounts, acc = [], [], None
    for i in range(20, len(ses)):
        if ses[i] < start: continue
        usd = 2.0 * PP.STOP * rng[i - 20:i].mean(); n = max(int(PP.STOP * 1100 / usd), 1)                 # about $440 a day at risk, whole contracts
        if acc is None: acc = {"bought": str(ses[i]), "phase": "eval", "profit": 0.0, "peak": 0.0, "wins": 0, "payouts": [], "best_day": 0.0, "end": None}; accounts.append(acc)
        funded = acc["phase"] == "funded"; r, worst = res[PP.NO_CAP if funded else cap][i - 20]; floor = P["lock_over_start"] if acc["payouts"] else min(acc["peak"] - P["mll"], P["lock_over_start"])
        pnl = n * usd * r; dead = acc["profit"] + n * usd * worst <= floor; acc["profit"] += pnl; acc["peak"] = max(acc["peak"], acc["profit"])
        days.append({"session": str(ses[i]), "R": round(float(r), 3), "contracts": n, "usd_at_stop": round(n * usd), "pnl": round(float(pnl)), "phase": acc["phase"]})
        if dead: acc["end"] = "blown " + str(ses[i]); acc = None; continue
        if not funded:
            acc["best_day"] = max(acc["best_day"], pnl)
            if acc["profit"] >= P["target"] and acc["best_day"] <= P["eval_consistency"] * acc["profit"]: acc.update(phase="funded", profit=0.0, peak=0.0, passed=str(ses[i]))
            continue
        acc["wins"] += pnl >= P["day_min"]; wait = P["caps"][-1]
        if acc["wins"] >= P["payout_days"] and acc["profit"] >= wait:
            amt = min(P["payout_frac"] * acc["profit"], P["caps"][-1]); acc["profit"] -= amt; acc["payouts"].append({"session": str(ses[i]), "usd": round(amt * P["split"])}); acc["wins"] = 0
            if len(acc["payouts"]) >= P["payouts_to_live"]: acc["end"] = "5 payouts " + str(ses[i]); acc = None
    return days, accounts


def verdict(days):
    tot = np.cumsum([d["R"] for d in days]) if days else np.array([0.0])
    if tot.min() <= RETIRE_AT_R: return "RETIRED: the running total reached %.1fR" % tot.min()
    if len(days) < REVIEW_AT: return f"TESTING: {len(days)} of {REVIEW_AT} sessions"
    return "REVIEW: enough sessions, positive so far" if tot[-1] > 0 else "REVIEW: enough sessions, not positive"


def main():
    import prop_sim
    df = pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in sorted(glob.glob(os.path.join(ARCHIVE, "NQ_*.csv.gz")))])
    days, accounts = run(archive_sessions(df), prop_sim.plans(True)[PLAN]); fee = PP.FEES[PLAN]
    paid = sum(p["usd"] for a in accounts for p in a["payouts"]); total = round(sum(d["R"] for d in days), 2)
    out = {"strategy": f"noise band + day stop, {PLAYBOOK} playbook, {PLAN}", "start": START, "verdict": verdict(days), "sessions": len(days), "total_R": total,
           "paper_fees": fee * len(accounts), "paper_payouts": paid, "accounts": accounts, "days": days}
    json.dump(out, open(OUT, "w"), indent=1, default=float)
    s = json.load(open(STATUS)) if os.path.exists(STATUS) else {}
    s["payout"] = [f"PAYOUT STRATEGY (paper, no orders) - {out['verdict']}", f"{total:+.1f}R so far; {len(accounts)} paper evals (${out['paper_fees']:.0f} in fees), {sum('passed' in a for a in accounts)} passed, ${paid} paid out."]
    json.dump(s, open(STATUS, "w"), indent=1); print("\n".join(s["payout"]))


if __name__ == "__main__":
    main()
