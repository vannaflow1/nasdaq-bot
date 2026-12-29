"""payout/score.py - which account, strategy mix and risk brings the most cash? Volta 5's judge.

  python -m payout.score                                   the full search, writes knowledge/payout/leaderboard.json
  python -m payout.score --trades my_idea.csv --name x     judge a new idea alone and next to the best policy (see README for the file)
Choice on DESIGN days only, at half of the measured edge; the CHECK days are looked at once per search, for the chosen policies.
The no-edge control is always shown: money that is left without any edge comes from the account's rules, not from the strategy."""
import argparse, itertools, json, os
import numpy as np, pandas as pd
from . import data, engine as E, strategies as S

OUT = os.path.join(E.HERE, "knowledge", "payout", "leaderboard.json"); DESIGN, CHECK = ("2017-01-01", "2021-12-31"), ("2022-01-01", "2026-01-31")
RISK = {50: ((200, 300, 400, 500, 750), (150, 200, 300, 400, 500, 750)), 25: ((100, 150, 200, 250, 400), (75, 100, 150, 200, 250, 400))}      # evaluation, funded ($ a day)
MIXES = [("orb_paper",), ("orb_50_15",), ("orb_50_15g",), ("orb_100_5g",), ("orb_100_3g",), ("noise_band",), ("orb_100_5g", "noise_band"), ("orb_100_3g", "noise_band"), ("orb_50_15g", "noise_band")]
GATE = {"edge_money": 500, "gain_over_best": 250}                 # fixed 29 Dec 2026, dollars a year


def days(ses, span): s = np.asarray(ses); return np.where((s >= span[0]) & (s <= span[1]))[0]


def legs(T, mix, pool, share, extra=0.0):
    out = []
    for m in mix:
        t = E.keep_edge(T[m], pool, share)
        if extra: g = t[:, 0] < 1e8; t[g, 1] -= extra; t[g, 2] = np.minimum(t[g, 2], t[g, 1])
        out.append(t)
    return out


def split(mix, risk): return [risk / len(mix)] * len(mix)


def evaluate(plan, em, er, fm, fr, T, pool, idx, news, share=0.5, extra=0.0):
    return E.play(plan, legs(T, em, pool, share, extra), split(em, er), legs(T, fm, pool, share, extra), split(fm, fr), idx, news)


def smooth(M):
    """Average with the neighbouring risk sizes, so that a single lucky setting is not chosen."""
    a, b = M.shape; return np.array([[M[max(0, i - 1):i + 2, max(0, j - 1):j + 2].mean() for j in range(b)] for i in range(a)])


def search(T, pool, idx, news, mixes=MIXES, plan_ids=None):
    best = []; half = {m: E.stack(legs(T, m, pool, 0.5)) for m in mixes}; tried = 0
    for pid, P in E.plans().items():
        if plan_ids and pid not in plan_ids: continue
        RE, RF = RISK[25 if "25k" in pid else 50]; top = None
        for em, fm in itertools.product(mixes, mixes):
            M = smooth(np.array([[E.play(P, half[em], split(em, a), half[fm], split(fm, b), idx, news)[:, 2].mean() for b in RF] for a in RE])); tried += M.size
            i, j = np.unravel_index(M.argmax(), M.shape)
            if top is None or M[i, j] > top[0]: top = (float(M[i, j]), em, RE[i], fm, RF[j])
        best.append({"plan": pid, "eval": list(top[1]), "eval_risk": top[2], "funded": list(top[3]), "funded_risk": top[4], "design_net_12m": round(top[0])})
    return best, tried


def judge(p, T, pool, news, n=6000, seed=11):
    idx = E.journeys(pool, n, seed); f = lambda **k: evaluate(p["plan"], p["eval"], p["eval_risk"], p["funded"], p["funded_risk"], T, pool, idx, news, **k); base = E.report(f())
    base["net_12m_full_edge"] = E.report(f(share=1.0))["net_12m"]; base["net_12m_no_edge"] = E.report(f(share=0.0))["net_12m"]; base["net_12m_two_points_worse"] = E.report(f(extra=2.0))["net_12m"]
    base["edge_money"] = base["net_12m"] - base["net_12m_no_edge"]; return base


def full():
    bars = S.since(S.load(), DESIGN[0]); ses = bars[6]; T = S.table(S.REGISTRY, bars); news = S.news_days(ses); d, c = days(ses, DESIGN), days(ses, CHECK)
    best, tried = search(T, d, E.journeys(d, 1000, 1), news)
    for p in best: p["check"] = judge(p, T, c, news)
    best.sort(key=lambda p: -p["check"]["net_12m"])
    out = {"made": str(pd.Timestamp.now(tz="UTC").date()), "design": DESIGN, "check": CHECK, "policies_tried": tried, "note": "dollars after all fees; planning case = half of the measured edge; every day up to Jan 2026 has been seen before", "policies": best}
    json.dump(out, open(OUT, "w"), indent=1); return out


def idea(path, name, stage="EXPLORATION"):
    """A new idea on its own days only: alone and next to the best policy so far, against the gate. Refuses trades from years this stage may not see."""
    d = pd.read_csv(path, dtype={"date": str}); a, b = data.allowed(stage, name)
    if d.date.min() < a or d.date.max() >= b: raise data.Sealed(f"trades from {d.date.min()} to {d.date.max()}, but {stage} may only see {a} to {b}")
    bars = S.since(S.load(), DESIGN[0]); ses = bars[6]; pool = days(ses, (d.date.min(), d.date.max())); new = S.from_csv(path, ses)
    best = json.load(open(OUT))["policies"][0]; T = S.table(set(best["eval"] + best["funded"]), bars); mix = tuple(f"{name}_{i}" for i in range(len(new))); T.update(zip(mix, new)); news = S.news_days(ses)
    x = E.journeys(pool, 1000, 21); near = [m for m in (mix, tuple(best["eval"]), tuple(best["funded"]), mix + tuple(best["eval"]), mix + tuple(best["funded"]))]
    now = judge(best, T, pool, news); alone = search(T, pool, x, news, [mix], [best["plan"]])[0][0]; both = search(T, pool, x, news, list(dict.fromkeys(near)), [best["plan"]])[0][0]
    a, b = judge(alone, T, pool, news), judge(both, T, pool, news); gain = b["net_12m"] - now["net_12m"]
    ok = gain >= GATE["gain_over_best"] and a["edge_money"] >= GATE["edge_money"] and b["net_12m_two_points_worse"] > 0
    return {"idea": name, "days": [ses[pool[0]], ses[pool[-1]]], "alone": {**alone, **a}, "best_so_far_same_days": now, "with_best": {**both, **b}, "gain_per_year": gain, "gate": GATE, "passes_gate": bool(ok)}


def main():
    p = argparse.ArgumentParser(); p.add_argument("--trades"); p.add_argument("--name", default="idea"); p.add_argument("--stage", default="EXPLORATION", choices=list(data.SPAN)); a = p.parse_args()
    if a.trades: print(json.dumps(idea(a.trades, a.name, a.stage), indent=1)); return
    o = full(); print(o["policies_tried"], "policies")
    for q in o["policies"]:
        c = q["check"]; print(f"{q['plan']:17s} eval {'+'.join(q['eval'])} ${q['eval_risk']} | funded {'+'.join(q['funded'])} ${q['funded_risk']}\n   3/6/12m {c['net_3m']:+}/{c['net_6m']:+}/{c['net_12m']:+}  bad/middle/good {c['year_bad10']:+}/{c['year_middle']:+}/{c['year_good10']:+}  paid 3/6/12m {c['p_paid_3m']}/{c['p_paid_6m']}/{c['p_paid_12m']} two+ {c['p_two_plus']} first {c['first_payout_day']} payouts {c['payouts_year']} accts {c['accounts_year']} cushion {c['cushion_needed']}\n   full {c['net_12m_full_edge']:+} none {c['net_12m_no_edge']:+} +2pt {c['net_12m_two_points_worse']:+} edge money {c['edge_money']:+}")


if __name__ == "__main__": main()
