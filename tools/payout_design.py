"""tools/payout_design.py - which account and which fixed rules turn the payout strategy into cash, and which reach it within a month?

Every plan in knowledge/prop_firms.json plus the daily-payout plans in DAILY x every combination of day stop, evaluation size and day cap, funded size and payout threshold,
run on resampled real days (10-session blocks). Contracts are whole, and each day's risk per contract follows that day's volatility
at today's price. Chosen on 2014-2021 only, with HALF of the measured edge. "steady" = most net cash per month among rules that reach a
payout in at least MIN_PAID of evaluations. "fast" = best chance of a first payout within MONTH sessions of buying, among rules whose
net result is above zero (if none is, the best chance anyway, flagged). Each winner is then shown on 2022-2026.
No orders, no families, no alpha.   Run: python tools/payout_design.py   -> knowledge/research_out/payout_design.json"""
import itertools, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
import payout_policy as PP

OUT = os.path.join(HERE, "knowledge", "research_out", "payout_design.json")
PRICE, PATHS, HORIZON, RELIABILITY, MIN_PAID, MONTH = 28143.0, 3000, 300, 0.95, 0.10, 21
DAILY = {   # not in prop_firms.json: Volta's other tools do not know the intraday trail. Rules read 24 Dec 2026, prices from third-party pages
    **{f"mffu_rapid_{s}": dict(name=f"MyFundedFutures Rapid {s.upper()}", fee=f, target=t, mll=m, lock_over_start=100, eval_consistency=0.5, eval_max_mnq=x, fund_consistency=None, fund_max_tiers=[[0, x]],
        payout_days=0, day_min=0, cycle_min=0, payout_frac=1.0, caps=[1e9], min_req=500, buffer=m, split=0.9, payouts_to_live=5, min_days=2, intraday="funded",
        note="bots allowed (help center); no trading during major news when funded; list price, half price advertised until 31 Dec 2026") for s, f, t, m, x in (("25k", 145.0, 1500, 1000, 30), ("50k", 209.0, 3000, 2000, 50))},
    **{f"lucid_daily_{s}{k}": dict(name=f"LucidDaily {s.upper()} {w}", fee=f, target=t, mll=m, lock_over_start=100, eval_consistency=0.4, eval_max_mnq=x, fund_consistency=None, fund_max_tiers=[[0, x]],
        payout_days=0, day_min=0, cycle_min=0, payout_frac=1.0, caps=[1e9], min_req=500, buffer=m, split=0.9, payouts_to_live=5, min_days=3, intraday=i,
        note="bots allowed (help center); flat 1 minute around major news when funded; list price 25 Nov 2026") for s, t, m, x, fees in (("25k", 1250, 1000, 20, (72.0, 86.0, 165.0)), ("50k", 3000, 2000, 40, (94.0, 122.0, 236.0)))
        for f, k, w, i in zip(fees, ("_intraday", "_eod_eval", "_eod"), ("intraday", "end-of-day evaluation", "end-of-day"), ("both", "funded", ""))}}
LIST_FEES = {"lucid_flex_25k": 89.0, "lucid_flex_50k": 146.0, "lucid_pro_25k": 123.0, "lucid_pro_50k": 192.0}   # third-party page, 8 Oct 2026


def day_data(paths, stop, caps, mean_pct):
    """{cap: result, worst, highest point, deepest fall from the day's high, level at that fall; all in R} and the dollars one MNQ risks."""
    ses, res = PP.day_results(paths, stop, caps); _, lo, hi, _ = paths; lo, hi = lo[20:] / stop, hi[20:] / stop; out = {}
    for b, x in res.items():
        over = np.where((lo <= -1).any(1), (lo <= -1).argmax(1), 389), np.where((hi >= b).any(1), (hi >= b).argmax(1), 389); end = np.minimum(*over)[:, None]; on = np.arange(390) <= end
        h = np.minimum(np.where(on, hi, -9).max(1), b).clip(0); top = np.maximum.accumulate(np.minimum(np.maximum(hi, 0), b), 1); fall = np.where(on, top - np.maximum(lo, -1.15), 0); j = fall.argmax(1)
        out[b] = np.column_stack([x, h, fall.max(1), np.maximum(lo[np.arange(len(lo)), j], -1.15)])
    return ses, out, 2.0 * stop * mean_pct[20:] * PRICE


def keep_edge(res, keep):
    """The same days with only `keep` of the average daily result left."""
    return {b: np.column_stack([x[:, 0] - (1 - keep) * x[:, 0].mean(), x[:, 1:]]) for b, x in res.items()}


def run(P, fee, ev, fu, usd, idx, risk_e, risk_f, wait):
    """Vectorised accounts: `ev`/`fu` = rows of day_data() used in the evaluation / when funded, idx = (paths, days) day numbers."""
    n = len(idx); z = np.zeros; bal, peak, best, cyc, cbest, cash, cost, days, first = (z(n) for _ in range(9)); wins, paid = z(n, int), z(n, int)
    alive, funded, passed, locked = np.ones(n, bool), z(n, bool), z(n, bool), z(n, bool); cost += fee
    monthly = "monthly" in P.get("billing", ""); lock, mll = P["lock_over_start"], P["mll"]; caps = np.array(P["caps"] + [P["caps"][-1]] * 9, float); c, fc = P["eval_consistency"], P["fund_consistency"]
    for t in range(idx.shape[1]):
        if not alive.any(): break
        i = idx[:, t]; f = funded; r, w = np.where(f, fu[0][i], ev[0][i]), np.where(f, fu[1][i], ev[1][i]); u = usd[i]
        if monthly and t and t % MONTH == 0: cost += fee * (alive & ~f)
        top = np.where(f, np.select([bal >= lo for lo, _ in P["fund_max_tiers"][::-1]], [m for _, m in P["fund_max_tiers"][::-1]], P["fund_max_tiers"][0][1]), P["eval_max_mnq"])
        k = np.minimum(np.maximum(np.rint(np.where(f, risk_f, risk_e) / u), 1), top); no_lock = ~f & (P.get("eval_lock", True) is False)
        for ph, lim in ((~f, P.get("eval_dll")), (f, P.get("fund_dll"))):                                 # a daily loss limit caps the size
            if lim: k = np.where(ph, np.minimum(k, np.maximum(lim // (u * 1.15), 1)), k)
        floor = np.where(locked, lock, np.where(no_lock, peak - mll, np.minimum(peak - mll, lock))); pnl = k * u * r * alive
        dead = alive & ((bal + k * u * w <= floor) | (bal + pnl <= floor)); trail = {"both": np.ones(n, bool), "funded": f}.get(P.get("intraday"), z(n, bool)); X = lambda j: k * u * np.where(f, fu[j][i], ev[j][i])
        dead |= alive & trail & ~locked & (X(3) >= mll) & (bal + X(4) <= lock); high = np.where(trail, np.maximum(bal + X(2), bal), bal); days += alive; bal += pnl; alive &= ~dead; peak = np.maximum(peak, np.maximum(bal, high))
        e = alive & ~f; best = np.where(e, np.maximum(best, pnl), best); ok = e & (bal >= P["target"]) & (t + 1 >= P.get("min_days", 1)); ok &= (best <= c * bal) if c else True
        g = alive & f; cyc += pnl * g; cbest = np.where(g, np.maximum(cbest, pnl), cbest); wins += g & (pnl >= max(P["day_min"], 0.01))
        q = g & (wins >= P["payout_days"]) & (cyc > P["cycle_min"]) & (bal >= wait); q &= (cbest <= fc * cyc) if fc else True
        keep = np.where(locked | bool(P.get("payout_locks_mll")), lock, np.minimum(peak - mll, lock)) + P["buffer"]
        amt = np.minimum(np.minimum(P["payout_frac"] * bal, caps[paid]), bal - keep); q &= amt >= P["min_req"]
        cash += np.where(q, amt * P["split"] * RELIABILITY, 0.0); first = np.where(q & (first == 0), days, first); bal -= np.where(q, amt, 0.0); paid += q
        wins[q] = 0; cyc[q] = cbest[q] = 0.0
        if P.get("payout_locks_mll"): locked |= q
        alive &= paid < P["payouts_to_live"]
        cost += np.where(ok, P.get("activation", 0), 0); passed |= ok; funded = f | ok; bal[ok] = peak[ok] = 0.0
    return {"pass": round(float(passed.mean()), 3), "p_payout": round(float((cash > 0).mean()), 3), "paid_in_month": round(float(((first > 0) & (first <= MONTH)).mean()), 3), "net_per_eval": round(float((cash - cost).mean())),
            "avg_cost": round(float(cost.mean())), "sessions_to_first_payout": int(np.median(first[first > 0])) if (first > 0).any() else None,
            "net_per_month": round(float((cash - cost).sum() / days.sum() * MONTH))}


GRIDS = {"steady": ((0.3, 0.4, 0.6), (0.1, 0.2, 0.3, 0.45), (1.0, 1.5, 2.0, 3.0, PP.NO_CAP), (0.1, 0.2, 0.3, 0.45), (0.5, 1.0, 1.5)),   # stop, eval risk / MLL, eval cap R, funded risk / MLL, payout at x MLL
         "fast": ((0.3, 0.4, 0.6), (0.3, 0.45, 0.7, 0.95), (1.0, 1.5, 2.0, 3.0, PP.NO_CAP), (0.2, 0.3, 0.45, 0.7, 0.95), (0.25, 0.5))}


def main():
    import paper_replication as R, prop_sim
    paths = PP.day_paths(); O, H, L, *_, ses = R.sessions(); rng = (H.max(1) - L.min(1)) / O[:, 0]
    pct = np.array([np.nan] * 20 + [rng[i - 20:i].mean() for i in range(20, len(rng))]); caps = (1.0, 1.5, 2.0, 3.0, PP.NO_CAP); D = {h: day_data(paths, h, caps, pct) for h in (0.3, 0.4, 0.6)}
    early = D[0.4][0] < "2022"; masks = {"2014-2021": early, "2022-2026": ~early}; idx = {k: PP.blocks(int(m.sum()), PATHS, HORIZON) for k, m in masks.items()}
    def score(P, fee, g, period, edge, n=PATHS):
        h, re_, cap, rf, w = g; _, res, usd = D[h]; m = masks[period]; s = keep_edge({b: res[b][m] for b in {cap, PP.NO_CAP}}, edge)
        return run(P, fee, s[cap].T, s[PP.NO_CAP].T, usd[m], idx[period][:n], re_ * P["mll"], rf * P["mll"], w * P["mll"] + P["buffer"])
    out = {"chosen_on": "2014-2021, half edge", "min_paid": MIN_PAID, "month_sessions": MONTH, "plans": {}}; only = sys.argv[1:]
    for pid, P in {**prop_sim.plans(True), **DAILY}.items():
        if only and pid not in only: continue
        fee = LIST_FEES.get(pid, P["fee"]); rec = out["plans"][pid] = {"fee": fee, "note": P.get("note", "")}
        for goal, axes in GRIDS.items():
            S = [(score(P, fee, g, "2014-2021", 0.5, 300), g) for g in itertools.product(*axes)]
            good = [x for x in S if (x[0]["p_payout"] >= MIN_PAID if goal == "steady" else x[0]["net_per_eval"] > 0)]
            g = max(good or S, key=lambda x: x[0]["net_per_month" if goal == "steady" else "paid_in_month"])[1]
            rec[goal] = {"rules": dict(zip(("day_stop", "eval_risk", "eval_cap_R", "funded_risk", "payout_at_x_mll"), g)), "tried": len(S), "condition_met": bool(good),
                         "results": {p: {e: score(P, fee, g, p, k) for e, k in (("full", 1.0), ("half", 0.5), ("none", 0.0))} for p in masks}}
            for p in masks: print(pid, goal, fee, g, bool(good), p, *[(e, v["pass"], v["p_payout"], v["paid_in_month"], v["net_per_eval"], v["sessions_to_first_payout"]) for e, v in rec[goal]["results"][p].items()], flush=True)
    path = OUT if not only else OUT.replace(".json", "." + only[0] + ".part"); json.dump(out, open(path, "w"), indent=1)
    return out


if __name__ == "__main__":
    main()
