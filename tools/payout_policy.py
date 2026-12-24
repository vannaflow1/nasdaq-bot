"""tools/payout_policy.py - how to trade a prop account so that it pays out, solved from the account rules (24 Dec 2026).

A prop evaluation is a contract: pay a fee, risk a drawdown that is not your money, collect capped payouts under rules. The best
stake and day cap therefore depend on where the account stands. Two answers are computed and compared:
  PLAYBOOKS  fixed rules a person can read (size, day stop, day cap, when to ask for a payout);
  Solver     the best state-dependent policy by dynamic programming. State: profit, highest end-of-day profit, winning days, payout
             number. Action: size x day cap, or a payout request. `day_cost` prices time; `first_bonus` favours being paid at all
             over rare large payouts.
What is traded each day: the published noise-band rule (tools/paper_replication.py) with a hard day stop of STOP x the mean range
of the last 20 sessions. The Solver only sees 2014-2021 and only half of the measured edge; 2022-2026 is the check.
`shift` removes part or all of the edge, so every result is shown for the measured edge, half of it and none.
Known limits: 2022-2026 was already looked at by earlier Volta families and the playbooks were compared on it, so it is not a clean
holdout. A payout is assumed to arrive 95% of the time. Payouts after the 5th and live accounts are counted as zero.
Nothing here touches a frozen rule, a family, a ledger or an alpha slot, and nothing places orders.
Run: python tools/payout_policy.py [mean 20-session range in points]   -> knowledge/research_out/payout_policy.json"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "knowledge", "research_out", "payout_policy.json")
DESIGN, TEST = ("2014", "2021-12-31"), ("2022", "2026-12-31")
CAPS = (0.33, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0)                # go flat for the day at +cap R (the day stop is -1R)
STEP = 50.0                                                      # account grid in dollars


def day_paths(cost_bp=0.8, stop_slip_bp=0.4, bars=None):
    """The published noise-band rule (tools/paper_replication.py) as equity paths inside each session, in units of the mean range
    of the previous 20 sessions, after costs: (sessions, worst, best, final), worst/best per minute.
    `bars` = other sessions in the format of paper_replication.sessions() (used by the daily paper test)."""
    import paper_replication as R
    O, H, L, C, V, pc, ses = bars or R.sessions(); rows = {}; n = len(O); rng = H.max(1) - L.min(1)
    for r in R.band(O, H, L, C, V, pc): rows.setdefault(r[0], []).append(r)
    lo, hi, end = np.zeros((n, 390)), np.zeros((n, 390)), np.zeros(n); unit = np.full(n, np.nan)
    for i in range(20, n):
        unit[i] = rng[i - 20:i].mean(); real = 0.0
        for _, s, k, x, ret in rows.get(i, []):
            e, c = O[i, k], cost_bp / 1e4 * O[i, k]
            a, b = ((L[i, k:x] - e, H[i, k:x] - e) if s > 0 else (e - H[i, k:x], e - L[i, k:x]))
            lo[i, k:x], hi[i, k:x] = (real - c - stop_slip_bp / 1e4 * e + a) / unit[i], (real - c + b) / unit[i]
            real += s * (O[i, x] - e) - c; lo[i, x:] = hi[i, x:] = real / unit[i]
        end[i] = real / unit[i]
    return ses, lo, hi, end


def day_results(paths, stop, caps=CAPS):
    """Day result in R (R = `stop` x mean range) if the bot goes flat for the day at -1R or at +cap R of open + closed P&L."""
    ses, lo, hi, end = paths; ok = np.arange(len(ses)) >= 20; out = {}
    for b in caps:
        a, t = lo <= -stop, hi >= b * stop; ia, it = np.where(a.any(1), a.argmax(1), 9999), np.where(t.any(1), t.argmax(1), 9999)
        r = np.where((ia == 9999) & (it == 9999), end / stop, np.where(ia <= it, np.minimum(-1.0, np.maximum(lo[np.arange(len(ses)), np.minimum(ia, 389)] / stop, -1.15)), b))
        stopat = np.minimum(np.minimum(ia, it), 389); worst = np.minimum(np.minimum.accumulate(lo, 1)[np.arange(len(ses)), stopat] / stop, r)
        out[b] = np.stack([r, np.maximum(worst, -1.15)], 1)[ok]                # result and worst point of the day, both in R
    return ses[ok], out


def shift(outcomes, keep=1.0):
    """The same days with only `keep` of the average daily result left (1 = as measured, 0 = no edge at all)."""
    return {b: np.stack([x[:, 0] - (1 - keep) * x[:, 0].mean(), x[:, 1]], 1) for b, x in outcomes.items()}


def kernels(outcomes, risks, cap=None, room=None):
    """For every (risk $, day cap): integer grid moves and probabilities. Off-grid results are split between the two neighbours
    (keeps the mean exact). With `room` ($ to the max-loss floor, smaller than the risk) a day whose worst point reaches the
    floor kills the account even if it would have recovered."""
    K = []
    for b, x in outcomes.items():
        for a in risks:
            d = a * x[:, 0]
            if cap is not None and d.max() > cap + STEP: continue
            if room is not None: d = np.where(a * x[:, 1] <= -room, -1e6, d)
            g = np.maximum(d, -1e4) / STEP; f = np.floor(g).astype(int); w = g - f; m = {}
            for k, p in zip(np.concatenate([f, f + 1]), np.concatenate([1 - w, w])): m[k] = m.get(k, 0.0) + p / len(d)
            ks = np.array(sorted(m)); K.append((a, b, ks, np.array([m[k] for k in ks]), room))
    return K


def menu(outcomes, risks, cap=None):
    """All actions: every size whose day stop fits in the room left, plus the smallest size when even one contract does not fit."""
    a = min(risks); return kernels(outcomes, risks, cap) + [k for r in np.arange(STEP, a, STEP) for k in kernels(outcomes, [a], cap, r)]


class Solver:
    """Value function of one plan. Money on a STEP grid; profit is relative to the starting balance."""
    def __init__(s, P, outcomes, risks, day_cost=0.0, reliability=0.95, top=None, first_bonus=0.0):
        s.P, s.day_cost, s.bonus = P, day_cost, first_bonus; s.mll = int(P["mll"] / STEP); s.lock = int(P["lock_over_start"] / STEP)
        s.top = int((top or 1.6 * P["caps"][-1] / P["payout_frac"]) / STEP); s.n = s.mll + s.top + 1       # index 0 = -mll
        s.pay = P["split"] * reliability * STEP; s.X = np.arange(s.n) - s.mll; s.npeak = s.mll + s.lock + 1
        s.outcomes, s.risks = outcomes, risks; s.K = menu(outcomes, risks)

    def _tables(s, K, peaks, X, target=None):
        """Next-state index of every (action, state, outcome) into Z = [V, V with one more winning day, dead, passed]."""
        M = max(len(k[2]) for k in K); S = len(peaks) * len(X); idx = np.full((len(K), S, M), 2 * S, np.int32); pr = np.zeros((len(K), M))
        ok = np.zeros((len(K), S), bool); fl = np.minimum(peaks - s.mll, s.lock)[:, None]; dmin = s.P["day_min"] / STEP
        room = (X[None, :] - fl) * STEP
        for a, (risk, _, ks, ps, left) in enumerate(K):
            pr[a, :len(ps)] = ps; ok[a] = (room >= risk if left is None else room == left).ravel()
            for c, m in enumerate(ks):
                nx = np.minimum(X + m, X[-1]) if target is None else X + m; j = np.clip(nx - X[0], 0, len(X) - 1)
                pk = np.minimum(np.maximum(peaks[:, None], nx[None, :]), peaks[-1]) - peaks[0]
                t = pk * len(X) + j[None, :] + (S if target is None and m >= dmin else 0); t = np.where(nx[None, :] <= fl, 2 * S, t)
                idx[a, :, c] = (t if target is None else np.where(nx[None, :] >= target, 2 * S + 1, t)).ravel()
        return idx, pr, ok

    def _solve(s, tab, up, stop=None, passed=0.0):
        """Modified policy iteration: pick the best action everywhere, then value that policy, until nothing changes."""
        idx, pr, ok = tab; S = idx.shape[1]; V = up.copy(); r = np.arange(S); stop = np.zeros(S) if stop is None else np.maximum(stop, 0.0)
        for _ in range(200):
            Z = np.concatenate([V, up, [0.0, passed]]); Q = np.einsum("asm,am->as", Z[idx], pr) - s.day_cost
            Q[~ok] = -1.0; a = Q.argmax(0); best = Q[a, r]; halt = stop >= best; new = np.where(halt, stop, best)
            if np.abs(new - V).max() < 0.05: break
            V = new; I, p = idx[a, r], pr[a]
            for _ in range(60):
                Z[:S] = V; V = np.where(halt, stop, (Z[I] * p).sum(1) - s.day_cost)
        return new, np.where(halt, np.where(stop > 0, -2, -1), a)

    def solve(s):
        P, X, n = s.P, s.X, s.n; need = P["payout_days"]; L = P["payouts_to_live"]; s.F, s.A, s.W = {}, {}, {}
        cap, mn = int(P["caps"][-1] / STEP), int(P["min_req"] / STEP)
        def request(k):                                           # value of the best payout request in every profit state
            q, w = np.zeros(n), np.zeros(n, int)
            for x in range(1, s.top + 1):
                for amt in range(mn, int(min(P["payout_frac"] * x, cap)) + 1):
                    if x - amt <= s.lock: continue
                    v = s.pay * amt + (0.0 if k else s.bonus) + (s.F[k + 1, 0][x - amt + s.mll] if k + 1 < L else 0.0)
                    if v > q[x + s.mll]: q[x + s.mll], w[x + s.mll] = v, amt
            return q, w
        late = s._tables(s.K, np.array([s.npeak - 1]), X); peaks = np.arange(s.npeak); early = s._tables(s.K, peaks, X)
        for k in range(L - 1, -1, -1):                            # after the first payout the floor sits at the locked level
            q, s.W[k] = request(k); tab = late if k else early; S = tab[0].shape[1]
            if not k: q = np.where(X[None, :] > np.minimum(peaks - s.mll, s.lock)[:, None], q[None, :], 0.0).ravel()
            for d in range(need, -1, -1):
                up = s.F[k, min(d + 1, need)] if d < need else np.zeros(S)
                t = tab if d < need else (np.where((tab[0] >= S) & (tab[0] < 2 * S), tab[0] - S, tab[0]), tab[1], tab[2])
                s.F[k, d], s.A[k, d] = s._solve(t, up, q if d == need else None)
        s.funded = float(s.F[0, 0][s.mll]); return s.solve_eval()        # fresh account: peak 0, profit 0

    def solve_eval(s):
        """Pass the evaluation. With a consistency rule no day may win more than that share of the target."""
        P = s.P; T = int(P["target"] / STEP); c = P["eval_consistency"]
        s.K_eval = menu(s.outcomes, s.risks, cap=c * P["target"] if c else None)
        s.Xe = np.arange(s.mll + T) - s.mll; tab = s._tables(s.K_eval, np.arange(s.npeak), s.Xe, target=T)
        s.E, s.AE = s._solve(tab, np.zeros(tab[0].shape[1]), passed=s.funded); s.value = float(s.E[s.mll]); return s

    # ---- the policy in use: what to do today ----
    def action(s, phase, profit, peak, days=0, paid=0):
        """('trade', risk $, reward/risk) | ('payout', $) | ('stop',) for an account standing at `profit` (dollars)."""
        pk = int(np.clip(round(peak / STEP), 0, s.npeak - 1)); i = max(round(profit / STEP), min(pk - s.mll, s.lock) + 1) + s.mll      # alive = at least one step of room
        if phase == "eval": a, K = s.AE[pk * len(s.Xe) + min(i, len(s.Xe) - 1)], s.K_eval
        else:
            i = min(i, s.n - 1); d = min(days, s.P["payout_days"]); a, K = (s.A[0, d][pk * s.n + i] if paid == 0 else s.A[paid, d][i]), s.K
        if a == -2: return ("payout", float(s.W[paid][i] * STEP))
        return ("stop",) if a < 0 else ("trade", K[a][0], K[a][1])


def simulate(solver, P, day_r, start, unit_usd, fee, reliability=0.95, max_days=500):
    """One evaluation from `start` on the real day-by-day results, whole contracts, the published rules. unit_usd = dollars one
    MNQ loses at the day stop. Returns (cash paid out, passed, sessions used, sessions to the first payout, payouts)."""
    phase, bal, peak, wins, paid, cash, evald, first, days = "eval", 0.0, 0.0, 0, 0, 0.0, [], None, 0; lock = P["lock_over_start"]; passed = False; locked = False
    for i in range(start, min(start + max_days, len(day_r))):
        while True:
            act = solver.action(phase, bal, lock + P["mll"] if locked else peak, wins, paid)
            if act[0] != "payout": break
            amt = min(act[1], P["payout_frac"] * bal, P["caps"][-1])
            if amt < P["min_req"]: return cash, passed, days, first, paid
            bal -= amt; cash += amt * P["split"] * reliability; paid += 1; wins = 0; locked = True; first = first or days
            if paid >= P["payouts_to_live"]: return cash, passed, days, first, paid
        if act[0] == "stop": return cash, passed, days, first, paid
        floor = lock if locked else min(peak - P["mll"], lock)
        n = max(int(act[1] / unit_usd + 0.5), 1); r, worst = day_r[i][act[2]]; days += 1; pnl = n * unit_usd * r; dead = bal + n * unit_usd * worst <= floor; bal += pnl
        if dead or bal <= floor: return cash, passed, days, first, paid
        peak = max(peak, bal)
        if phase == "eval":
            evald.append(pnl); c = P["eval_consistency"]
            if bal >= P["target"] and (not c or max(evald) <= c * bal): phase, passed, bal, peak, wins = "funded", True, 0.0, 0.0, 0
        elif pnl >= P["day_min"]: wins += 1
    return cash, passed, days, first, paid


def blocks(n, paths, horizon, block=10, seed=0):
    """Day indices of resampled histories: 10-session blocks of real days, so streaks survive but one lucky order does not decide."""
    rng = np.random.default_rng(seed); k = horizon // block + 1
    return ((rng.integers(0, n, (paths, k))[:, :, None] + np.arange(block)) % n).reshape(paths, -1)[:, :horizon]


def summary(rows, fee):
    c = np.array([r[0] for r in rows]); d = np.array([r[2] for r in rows]); f = [r[3] for r in rows if r[3]]
    return {"evals": len(rows), "pass": round(float(np.mean([r[1] for r in rows])), 3), "p_payout": round(float((c > 0).mean()), 3), "cash_per_eval": round(float(c.mean())),
            "net_per_eval": round(float(c.mean() - fee)), "payout_when_paid": round(float(c[c > 0].mean())) if (c > 0).any() else 0,
            "median_sessions_to_first_payout": int(np.median(f)) if f else None, "mean_sessions_per_eval": round(float(d.mean()), 1),
            "net_per_month_one_slot": round(float((c - fee).sum() / d.sum() * 21))}


class Playbook:
    """Fixed rules: contracts and day cap in the evaluation, contracts when funded, and the profit to wait for before a payout."""
    def __init__(s, P, eval_n, eval_cap, fund_n, wait, unit_usd): s.P, s.eval_n, s.eval_cap, s.fund_n, s.wait, s.u = P, eval_n, eval_cap, fund_n, wait, unit_usd

    def action(s, phase, profit, peak, days=0, paid=0):
        if phase == "eval": return ("trade", s.eval_n * s.u, s.eval_cap)
        if days >= s.P["payout_days"] and profit >= s.wait: return ("payout", min(s.P["payout_frac"] * profit, s.P["caps"][-1]))
        return ("trade", s.fund_n * s.u, NO_CAP)


STOP, NO_CAP = 0.4, 99.0
PLAYBOOKS = {"steady": (1, 2.0, 1), "faster": (2, 1.5, 1)}         # eval contracts, eval day cap in R, funded contracts
FEES = {"lucid_flex_25k": 89.0, "lucid_flex_50k": 146.0}          # list prices 8 Oct 2026 (discount codes take about 30% off)


def check(policy, P, results, unit_usd, fee, paths=1000):
    """Pass / payout / money of a policy at the measured edge, half of it and none, on resampled real days."""
    out = {}
    for name, keep in (("measured", 1.0), ("half", 0.5), ("none", 0.0)):
        q = shift(results, keep); days = [{b: tuple(q[b][i]) for b in q} for i in range(len(next(iter(q.values()))))]
        out[name] = summary([simulate(policy, P, [days[j] for j in b], 0, unit_usd, fee) for b in blocks(len(days), paths, 300)], fee)
    return out


def main():
    import prop_sim
    mean_range = float(sys.argv[1]) if len(sys.argv) > 1 else 540.0; unit = 2.0 * STOP * mean_range
    ses, res = day_results(day_paths(), STOP, CAPS + (NO_CAP,)); early = ses < TEST[0]; plans = prop_sim.plans(True)
    design, test = ({b: x[m] for b, x in res.items()} for m in (early, ~early)); out = {"mean_range_pts": mean_range, "usd_per_mnq_at_day_stop": round(unit), "plans": {}}
    for pid, fee in FEES.items():
        P = plans[pid]; pol = {k: Playbook(P, a, c, f, P["caps"][-1], unit) for k, (a, c, f) in PLAYBOOKS.items() if a * unit < P["mll"]}
        pol["solver"] = Solver(P, shift(design, 0.5), [k * unit for k in range(1, 9) if k * unit <= P["mll"]], day_cost=2.0, first_bonus=P["mll"]).solve()
        out["plans"][pid] = {"fee": fee, **{k: {"2022-2026": check(v, P, test, unit, fee), "2014-2021": check(v, P, design, unit, fee)} for k, v in pol.items()}}
    json.dump(out, open(OUT, "w"), indent=1)
    for pid, r in out["plans"].items():
        for k, v in r.items():
            if k != "fee": print(pid, k, {e: (x["pass"], x["p_payout"], x["net_per_eval"], x["median_sessions_to_first_payout"]) for e, x in v["2022-2026"].items()})


if __name__ == "__main__":
    main()
