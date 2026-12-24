"""tools/day_size_study.py - how many points should the morning outlook quote? (24 Dec 2026)

Plain words: the outlook turned its size class (QUIET .. WIDE) into points with fixed percentages from calmer years. This
compares that with "today's normal x a multiple per class", where today's normal is the average/median regular-session range
of the last 5, 10 or 20 sessions. The variant with the smallest typical miss in the DESIGN years 2014-21 is taken, and its
multiples come from those years only; 2022-Jan 2026 and the live days (knowledge/outlook_log.csv) are checks.
Everything used is known before the 08:30 CT open. Run: python tools/day_size_study.py -> knowledge/research_out/day_size.json"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import om, outlook, scoreboard as SB
K = os.path.join(HERE, "knowledge")
VARIANTS = [(n, how) for n in (5, 10, 20) for how in ("mean", "median")]


def history():
    D = om.days(); M = om.m_of; a, b = M(8, 30), M(14, 59); ok = D["have"] > 900; O, H, L, C = (D[k] for k in "ohlc")
    pre = C[:, a - 1]
    T = pd.DataFrame({"date": D["dates"], "rng": (H[:, a:b + 1].max(1) - L[:, a:b + 1].min(1)) / pre, "move": abs(C[:, b] / O[:, a] - 1),
                      "on": (H[:, :a].max(1) - L[:, :a].min(1)) / pre})[ok]
    T = T[T.rng > 0].reset_index(drop=True)
    T["k"] = np.digitize(T.on / T.on.shift(1).rolling(20, min_periods=8).median(), outlook.CUTS)
    for n, how in VARIANTS: T[f"{how}{n}"] = getattr(T.rng.shift(1).rolling(n, min_periods=n), how)()
    return T.dropna()


def grade(act, exp):
    r = np.asarray(act, float) / np.asarray(exp, float)
    return {"days": int(len(r)), "median_real_vs_quoted": round(float(np.median(r)), 2), "typical_miss": round(float(np.median(abs(r - 1))), 3),
            "share_larger": round(float((r > 1).mean()), 2)}


def live():
    S = SB.rth_stats(SB.load_bars()); O = pd.read_csv(os.path.join(K, "outlook_log.csv")).drop_duplicates("date", keep="last"); names = [s[0] for s in outlook.SIZE]
    days = sorted(S); rng = {d: (S[d][1] - S[d][2]) / S[d][3] for d in days}; rows = []
    for r in O.itertuples():
        past = [rng[d] for d in days if d < r.date]
        if r.date not in S: continue
        k = names.index(r.size); mv, pts, basis = outlook.expected_size(k, r.price, past)
        if basis != "avg20": continue
        rows.append((S[r.date][1] - S[r.date][2], r.price * outlook.SIZE[k][2] / 100, pts))
    a, old, new = map(list, zip(*rows)); return {"old": grade(a, old), "new": grade(a, new)}


if __name__ == "__main__":
    T = history(); A, B = T[T.date < "2022"], T[T.date >= "2022"]; fixed = lambda X: X.k.map(lambda k: outlook.SIZE[k][2] / 100)
    out = {"fixed_percentages": {"design_2014_21": grade(A.rng, fixed(A)), "check_2022_26": grade(B.rng, fixed(B))}, "variants": {}}
    for n, how in VARIANTS:
        c = f"{how}{n}"; f = (A.rng / A[c]).groupby(A.k).median()
        out["variants"][c] = {"range_multiples": f.round(3).tolist(), "move_multiples": (A.move / A[c]).groupby(A.k).median().round(3).tolist(),
                              "design_2014_21": grade(A.rng, A[c] * A.k.map(f)), "check_2022_26": grade(B.rng, B[c] * B.k.map(f))}
    out["chosen"] = min(out["variants"], key=lambda c: out["variants"][c]["design_2014_21"]["typical_miss"]); out["live"] = live()
    json.dump(out, open(os.path.join(K, "research_out", "day_size.json"), "w"), indent=1); print(json.dumps(out, indent=1))
