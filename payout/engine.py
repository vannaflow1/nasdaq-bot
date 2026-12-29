"""payout/engine.py - complete prop-account lives: evaluation, funded account, payouts, blown, buy the next one.

One day of a strategy is a row [distance, exit, low, peak, retrace, cost], in points at today's price level:
  distance  entry to stop (NO_TRADE = no trade)     exit     result before costs (exit price minus entry, in trade direction)
  low       worst point of the day                  peak     best point          retrace  deepest fall from the running best point
  cost      points per round trip still to be charged (0 if the result already contains them)
A strategy is an array [days, 6]; several strategies in one account are stacked to [legs, days, 6], each with its own risk.
Contracts are whole micros and the cost counts as part of the risk. With several legs the worst points are added up, as if they
came at the same moment, so a mix looks slightly worse than it is, never better.
Accounts follow each other: a blown or finished account is replaced the same day and every fee is counted."""
import json, os
import numpy as np
try: import numba as nb
except ImportError:                                               # GitHub's small jobs run without numba: same code, slower
    class nb:
        prange = range
        @staticmethod
        def njit(*a, **k): return a[0] if a and callable(a[0]) else (lambda f: f)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PLANS_FILE = os.path.join(HERE, "knowledge", "payout", "plans.json")
NO_TRADE, MICRO, YEAR = 1e9, 2.0, 252                             # MICRO = dollars per point of one MNQ
RELIABILITY = 0.95                                                # share of requested payouts that arrives: an ASSUMPTION
KIND = {"flex": 0, "buffer": 1, "daily": 2}
COLS = ("cash_3m", "cash_6m", "cash_12m", "payouts_3m", "payouts_6m", "payouts_12m", "first_payout_day", "accounts", "passes", "lowest_cash",
        "fees", "withdrawn", "trading", "left_eval", "left_funded", "firm_absorbed", "funded_dead_unpaid", "funded_ended", "idle_closed", "broke_day", "gap_days", "gaps", "end_balance")
#  withdrawn / trading / left_* / firm_absorbed / end_balance are account dollars before the split. They must add up: see books().
EVENTS = ("none", "eval_blown", "eval_pass", "payout", "funded_blown", "finished", "idle_closed", "no_money", "denied")


def plans(): return {k: v for k, v in json.load(open(PLANS_FILE)).items() if not k.startswith("_")}


def pack(P):
    """A plan as plain numbers for the compiled loop."""
    c, t = P["caps"], P["tiers"] + [P["tiers"][-1]] * (3 - len(P["tiers"]))
    return np.array([P["target"], P["mll"], P["eval_consistency"], KIND[P["type"]], P["fee"], c[0], c[-1], P["split"], P.get("goal", 0), P.get("fund_consistency", 1.0),
                     P.get("win_day_min", 0), P.get("win_days", 0), P["max_micros"], t[0][1], t[1][0], t[1][1], t[2][0], t[2][1], P.get("daily_loss", 0), P.get("max_day", 0), P.get("idle_sessions", 0)], float)


@nb.njit(cache=True, parallel=True)
def _run(E, re, F, rf, idx, p, news, rel, out, trace, budget, per_year, deny, U):
    tgt, ml, ec, kind, fee, cap1, cap2, split, goal, fc, wmin, wdays, mmax, t0, b1, t1, b2, t2, dll, maxday, idle_max = p
    J, H = idx.shape
    for j in nb.prange(J):
        cash = 0.0; acc = 0.0; passes = 0.0; paid = 0.0; first = 0.0; worst = 0.0; fees = 0.0; wd = 0.0; trading = 0.0; le = 0.0; lf = 0.0; absorbed = 0.0; unpaid = 0.0; ended = 0.0; idle_n = 0.0
        broke = 0.0; gap = 0.0; gaps = 0.0; last = 0.0; need = True
        funded = False; b = 0.0; pk = 0.0; best = 0.0; cyc = 0.0; wins = 0; c = 0; lock = False; nd = 0; idle = 0
        for k in range(H):
            ev = 0
            if need:                                                                             # buy the next evaluation, if there is money and the yearly limit allows it
                if budget + cash >= fee and acc < per_year * (1 + k // 252):
                    cash -= fee; fees += fee; acc += 1; need = False; funded = False; b = 0.0; pk = 0.0; best = 0.0; cyc = 0.0; wins = 0; c = 0; lock = False; nd = 0; idle = 0
                else:
                    if broke == 0 and budget + cash < fee: broke = k + 1.0
                    ev = 7
            worst = min(worst, cash); x = 0.0; dead = False
            if not need:
                i = idx[j, k]; S = F if funded else E; R = rf if funded else re; m = mmax
                if funded: m = t2 if b >= b2 else (t1 if b >= b1 else t0)
                lo = 0.0; peak = 0.0; dd = 0.0; traded = False; risk = 0.0
                for a in range(S.shape[0]):
                    d = S[a, i, 0]; cost = S[a, i, 5]
                    if d > 1e8 or (funded and kind == 2 and news[i]): continue
                    q = np.floor(min(m, R[a] / (MICRO * (d + cost))))
                    if dll > 0: q = min(q, np.floor(max(dll - risk, 0.0) / (MICRO * (d + cost))))     # the day's stops must fit in the daily limit
                    if q <= 0: continue
                    m -= q; risk += q * MICRO * (d + cost); traded = True
                    x += MICRO * q * (S[a, i, 1] - cost); lo += min(0.0, MICRO * q * (S[a, i, 2] - cost)); peak += MICRO * q * S[a, i, 3]; dd += MICRO * q * (S[a, i, 4] + cost / 2)
                if funded and maxday > 0 and x > maxday: x = maxday; dd = min(dd, maxday)             # the bot goes flat below the live-review day
                idle = 0 if traded else idle + 1
                fl = 100.0 if lock else min(pk - ml, 100.0); dead = traded and (b + lo <= fl or b + x <= fl)
                if funded and kind == 2 and traded and not dead:                                     # loss limit trails open profit
                    fl = max(fl, min(b + peak - ml, 100.0)); dead = b + x <= fl or b + peak - dd <= fl; pk = max(pk, b + peak)
                if dead:
                    trading += fl - b; ev = 4 if funded else 1; ended += funded; unpaid += funded and c == 0; b = fl
                    if b < 0: absorbed -= b
                    elif funded: lf += b
                    else: le += b
                elif funded and idle_max > 0 and idle >= idle_max:
                    dead = True; ev = 6; idle_n += 1; ended += 1; unpaid += c == 0
                    if b < 0: absorbed -= b
                    else: lf += b
                else:
                    b += x; trading += x; cyc += x; best = max(best, x); pk = max(pk, b); nd += traded
                    if not funded:
                        if b >= tgt and best <= ec * b + 1e-9:
                            le += b; ev = 2; funded = True; passes += 1; b = 0.0; pk = 0.0; best = 0.0; cyc = 0.0; wins = 0; c = 0; lock = False; nd = 0; idle = 0
                    else:
                        if traded and x >= wmin: wins += 1
                        w = 0.0; buf = ml + 100
                        if kind == 0:
                            if wins >= wdays and b >= 1000 and cyc > 0: w = min(cap1, b / 2)
                        elif kind == 2:
                            if b - buf >= 500 and cyc > 0: w = min(cap1, b - buf)
                        elif b - buf >= 500 and cyc >= goal and best <= fc * cyc + 1e-9 and nd >= 2: w = min(cap1 if c == 0 else cap2, b - buf)
                        if w > 0 and deny > 0 and U[j, k] < deny:                                # asked, refused in the review, account closed
                            dead = True; ev = 8; ended += 1; unpaid += c == 0; lf += b
                        elif w > 0:
                            b -= w; wd += w; cash += split * rel * w; paid += 1; c += 1; wins = 0; cyc = 0.0; best = 0.0; nd = 0; ev = 3
                            if kind == 0: lock = True
                            if first == 0: first = k + 1.0
                            else: gap += k + 1 - last; gaps += 1
                            last = k + 1.0
                            if c >= 5: dead = True; ev = 5; ended += 1; lf += b                      # five payouts: live or review, counted as finished
            if trace.shape[0] and j == 0: trace[k, 0] = x; trace[k, 1] = funded; trace[k, 2] = b; trace[k, 3] = paid; trace[k, 4] = dead; trace[k, 5] = ev; trace[k, 6] = cash
            if dead: need = True
            if k == min(62, H - 1): out[j, 0] = cash; out[j, 3] = paid
            if k == min(125, H - 1): out[j, 1] = cash; out[j, 4] = paid
        v = (cash, paid, first, acc, passes, worst, fees, wd, trading, le, lf, absorbed, unpaid, ended, idle_n, broke, gap, gaps, 0.0 if need else b)
        out[j, 2] = v[0]
        for q_ in range(1, len(v)): out[j, 4 + q_] = v[q_]


def books(o):
    """Every journey's books: what trading made = withdrawn + profit left behind - losses the firm absorbed + what is still in the account. Returns the largest gap in dollars."""
    c = {k: o[:, i] for i, k in enumerate(COLS)}; return float(np.abs(c["trading"] - (c["withdrawn"] + c["left_eval"] + c["left_funded"] - c["firm_absorbed"] + c["end_balance"])).max())


def stack(legs):
    if isinstance(legs, np.ndarray) and legs.ndim == 3: return np.ascontiguousarray(legs)
    a = [np.asarray(x, float) for x in (legs if isinstance(legs, (list, tuple)) else [legs])]; return np.ascontiguousarray(np.stack(a))


def play(plan, eval_legs, eval_risk, fund_legs, fund_risk, idx, news=None, reliability=RELIABILITY, trace=False, budget=1e9, per_year=1e9, deny=0.0, seed=0):
    """Run account lives over the day numbers in idx [journeys, days]. Risks in dollars per day, one per leg (contracts x (stop + cost)).
    budget = cash at the start for fees (payouts are reused for fees), per_year = most evaluations bought in 252 sessions,
    deny = chance that a payout request is refused and the account closed. Returns [journeys, COLS]."""
    P = plans()[plan] if isinstance(plan, str) else plan; E, F = stack(eval_legs), stack(fund_legs); idx = np.atleast_2d(np.asarray(idx, np.int64))
    news = np.zeros(E.shape[1], bool) if news is None else np.asarray(news, bool); out = np.zeros((len(idx), len(COLS))); tr = np.zeros((idx.shape[1] if trace else 0, 7)); U = np.random.default_rng(seed).random(idx.shape) if deny > 0 else np.zeros((0, 0))
    _run(E, np.atleast_1d(np.asarray(eval_risk, float)), F, np.atleast_1d(np.asarray(fund_risk, float)), idx, pack(P), news, float(reliability), out, tr, float(budget), float(per_year), float(deny), U)
    return (out, tr) if trace else out


def keep_edge(S, days, share):
    """The same days with only `share` of the average net result left (1 = as measured, 0.5 = planning, 0 = no edge at all).
    The average is taken over `days` only, per dollar at risk."""
    S = np.array(S, float); t = S[:, 0] < 1e8; u = S[:, 0] + S[:, 5]; pool = np.zeros(len(S), bool); pool[days] = True; g = t & pool
    if g.any(): S[t, 1] -= (1 - share) * np.mean((S[g, 1] - S[g, 5]) / u[g]) * u[t]; S[t, 2] = np.minimum(S[t, 2], S[t, 1])
    return S


def journeys(pool, n=2000, seed=0, horizon=YEAR, block=20):
    """Possible years: 20-day blocks of real days. Each journey first draws its own version of history and then a year from it,
    so not knowing the true edge is part of the result, not only good and bad luck."""
    g = np.random.default_rng(seed); pool = np.asarray(pool); N = len(pool); b = np.arange(block)
    w = (g.integers(0, N, (n, N // block + 1))[:, :, None] + b).reshape(n, -1)[:, :N] % N
    q = (g.integers(0, N, (n, horizon // block + 1))[:, :, None] + b).reshape(n, -1)[:, :horizon] % N
    return pool[np.take_along_axis(w, q, 1)]


def report(o, budget=None):
    """All numbers a decision needs, never the average alone. Dollars after fees; days are trading sessions."""
    c = {k: o[:, i] for i, k in enumerate(COLS)}; y, f = c["cash_12m"], c["first_payout_day"]; r = lambda x: int(round(float(x))); q = lambda x, p: r(np.quantile(x, p)); s = lambda x: round(float(np.mean(x)), 2)
    out = {"net_3m": r(c["cash_3m"].mean()), "net_6m": r(c["cash_6m"].mean()), "net_12m": r(y.mean()), "middle_3m": q(c["cash_3m"], .5), "middle_6m": q(c["cash_6m"], .5), "year_bad10": q(y, .1), "year_bad25": q(y, .25), "year_middle": q(y, .5), "year_good25": q(y, .75), "year_good10": q(y, .9),
           "p_profit_year": s(y > 0), "p_paid_3m": s(c["payouts_3m"] > 0), "p_paid_6m": s(c["payouts_6m"] > 0), "p_paid_12m": s(c["payouts_12m"] > 0), "p_no_payout": s(c["payouts_12m"] == 0), "p_two_plus": s(c["payouts_12m"] > 1),
           "first_payout_day": r(np.median(f[f > 0])) if (f > 0).any() else None, "days_between_payouts": r(c["gap_days"].sum() / c["gaps"].sum()) if c["gaps"].sum() else None,
           "payouts_year": round(float(c["payouts_12m"].mean()), 1), "accounts_year": round(float(c["accounts"].mean()), 1), "accounts_bad10": q(c["accounts"], .9), "passes_year": round(float(c["passes"].mean()), 1),
           "pass_rate": round(float(c["passes"].sum() / c["accounts"].sum()), 2), "funded_paid_rate": round(1 - float(c["funded_dead_unpaid"].sum() / max(c["funded_ended"].sum(), 1)), 2), "closed_idle_year": round(float(c["idle_closed"].mean()), 2),
           "fees_year": r(c["fees"].mean()), "cushion_needed": r(-np.quantile(c["lowest_cash"], .1)), "cushion_1_in_20": r(-np.quantile(c["lowest_cash"], .05)), "worst_seen": r(c["lowest_cash"].min())}
    if budget is not None: out["budget"] = budget; out["p_budget_gone"] = s(c["broke_day"] > 0)
    return out
