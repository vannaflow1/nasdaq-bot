"""payout/audit.py - is the money in the payout engine real? Run: python -m payout.audit   (about 3 minutes, writes knowledge/payout/audit.json)

1. books      every dollar: what trading made, what was paid out, what was left behind, what the firm lost
2. ladder     the same policy with full, half, no and negative edge, on the same journeys
3. coins      the real trade days and stops, but the direction is thrown (many times)
4. costs      2, 3, 4, 6 points more per trade
5. trust      fewer requested payouts arrive
6. money      a fixed purse and at most N evaluations a year; 3, 6 and 12 months
Only days up to 30 Jan 2026 are used. All of them have been seen before."""
import json, os
import numpy as np
from . import engine as E, score as C, strategies as S

OUT = os.path.join(E.HERE, "knowledge", "payout", "audit.json"); POLICIES = json.load(open(os.path.join(E.HERE, "knowledge", "payout", "forward_rules.json")))["policies"]


def coin(T, name, target, bars, seed):
    """Same days, same stop distance, same target multiple, real price paths - the direction is a coin."""
    O, H, L, Cl = bars[:4]; t = np.array(T[name]); g = np.random.default_rng(seed)
    for i in np.where(t[:, 0] < 1e8)[0]: p = O[i, 5]; d = t[i, 0] * p / S.LEVEL; t[i, :5] = S.bracket(O[i, 5:], H[i, 5:], L[i, 5:], Cl[i, -1], p, 1 if g.random() < .5 else -1, d, target * d) * S.LEVEL / p
    return t


def purse(o):
    """Where the money of an average journey year goes, in dollars."""
    c = {k: float(o[:, i].mean()) for i, k in enumerate(E.COLS)}
    return {"trading_result": round(c["trading"]), "withdrawn_before_split": round(c["withdrawn"]), "profit_left_in_passed_evaluations": round(c["left_eval"]), "profit_left_in_funded_accounts": round(c["left_funded"]), "losses_the_firm_absorbed": round(c["firm_absorbed"]),
            "still_open": round(c["end_balance"]), "fees": round(c["fees"]), "kept_by_firm_split_and_unpaid": round(c["withdrawn"] - c["cash_12m"] - c["fees"]), "cash_to_you": round(c["cash_12m"]), "largest_gap_in_the_books": round(E.books(o), 6)}


def audit(n=6000, coins=40):
    bars = S.since(S.load(), "2017-01-01"); ses = np.asarray(bars[6]); T = S.table(["orb_100_5g", "orb_100_3g", "orb_50_15g"], bars); news = S.news_days(ses); R = {"orb_100_5g": 5, "orb_100_3g": 3, "orb_50_15g": 15}; res = {}
    for name, p in POLICIES.items():
        res[name] = {"policy": p}
        for span, (a, b) in {"2017-2021": C.DESIGN, "2022-2026": C.CHECK}.items():
            pool = C.days(ses, (a, b)); idx = E.journeys(pool, n, 11); play = lambda e, f, **k: E.play(p["plan"], e, p["eval_risk"], f, p["funded_risk"], idx, news, **k); leg = lambda m, s=.5, x=0.0: C.legs(T, [m], pool, s, x)[0]
            go = lambda s=.5, x=0.0, **k: play(leg(p["eval"][0], s, x), leg(p["funded"][0], s, x), **k); r = res[name][span] = {}
            avg = lambda m, s: (lambda t: float(np.mean(((t[:, 1] - t[:, 5]) / (t[:, 0] + t[:, 5]))[t[:, 0] < 1e8])))(leg(m, s)[pool])
            r["edge_R"] = {str(s): [round(avg(p["eval"][0], s), 3), round(avg(p["funded"][0], s), 3)] for s in (1, .5, 0, -.5, -1)}
            r["books"] = {str(s): purse(go(s)) for s in (1, .5, 0, -.5, -1)}; r["report"] = {str(s): E.report(go(s)) for s in (1, .5, 0, -.5, -1)}
            z = [play(coin(T, p["eval"][0], R[p["eval"][0]], bars, 2 * q), coin(T, p["funded"][0], R[p["funded"][0]], bars, 2 * q + 1))[:, 2].mean() for q in range(coins)]
            z = np.array(z); r["coin_direction"] = {"mean": round(z.mean()), "lowest": round(z.min()), "highest": round(z.max()), "measured_policy": r["books"]["1"]["cash_to_you"], "coins_as_good": int((z >= r["books"]["1"]["cash_to_you"]).sum()), "of": coins}
            r["points_worse"] = {str(x): round(go(.5, x)[:, 2].mean()) for x in (0, 2, 3, 4, 6)}; r["payouts_that_arrive"] = {str(q): round(go(reliability=q)[:, 2].mean()) for q in (1.0, .95, .75, .5, .25)}; r["requests_refused_and_account_closed"] = {str(q): round(go(deny=q)[:, 2].mean()) for q in (0.0, .1, .25, .5)}
            r["limits"] = {f"${b}, {y} evaluations": {"half": E.report(go(budget=b, per_year=y), b), "none": E.report(go(0, budget=b, per_year=y), b)} for b, y in ((500, 6), (1000, 12), (2000, 12), (3000, 24))}
    return res


def main():
    r = audit(); json.dump(r, open(OUT, "w"), indent=1)
    for k, v in r.items():
        for s in ("2017-2021", "2022-2026"):
            d = v[s]; print(f"\n{k} {s}  edge R per trade {d['edge_R']}"); [print("  books", e, b) for e, b in d["books"].items()]
            print("  coin", d["coin_direction"], "\n  worse", d["points_worse"], "\n  arrive", d["payouts_that_arrive"], "\n  refused", d["requests_refused_and_account_closed"])
            for q, l in d["limits"].items(): print("  ", q, {e: {z: l[e][z] for z in ("net_3m", "net_6m", "net_12m", "year_bad10", "year_middle", "p_paid_12m", "p_budget_gone", "accounts_year", "passes_year")} for e in l})


if __name__ == "__main__": main()
