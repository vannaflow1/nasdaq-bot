"""study.py - the auction study exactly as written in DESIGN.md.   python -m research.domains.auctions.study register | run"""
import json, os, sys
import numpy as np, pandas as pd
from research.core import stats as S
from research.core.ledger import Ledger

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "data"); COST = 0.3
OLD, NEW = ("1980-01-01", "2008-06-30"), ("2008-07-01", "2021-12-31")
TESTS = {"R1": (2, "V", OLD, "greater"), "R2": (10, "V", OLD, "greater"),
         "H1": (10, "before", NEW, "greater"), "H2": (10, "after", NEW, "less"),
         "H3": (30, "before", NEW, "greater"), "H4": (30, "after", NEW, "less")}
HYP = "Treasury yields rise into an auction and fall after it"
NEED = {"R1": 2.4, "R2": 1.8}; ALPHA = 0.0025
LEGACY = [("nq-prices", 755617, "prop_search classic grid"), ("nq-prices", 42837, "prop_search recent track"),
          ("nq-prices", 612, "ideas.csv paper and self-made ideas"), ("nq-prices", 15, "families F1-F15")]


def name(k):
    m, leg, w, _ = TESTS[k]; return f"{k}: {m}-year {leg} leg, {w[0]} to {w[1]}"


def load():
    A = pd.read_csv(os.path.join(DATA, "auctions.csv"), dtype=str); Y = pd.read_csv(os.path.join(DATA, "yields.csv"), parse_dates=["Date"]).set_index("Date").sort_index()
    if max(A.auction_date.max(), str(Y.index.max())[:10]) > "2021-12-31": raise SystemExit("reserved years found in the data: stop")
    for c in ("inflation_index_security", "floating_rate"):
        if c in A: A = A[A[c].fillna("No") != "Yes"]
    term = A.original_security_term.where(A.original_security_term.notna() & (A.original_security_term != "null"), A.security_term)
    A["years"] = pd.to_numeric(term.str.extract(r"^(\d+)-Year$")[0], errors="coerce")
    return A, Y


def legs(Y, m):
    """Every day's before / after leg in bp, minus the calendar-year average 5-day change of that maturity."""
    y = Y[f"SVENPY{m:02d}"].dropna() * 100; d5 = y.diff(5); base = d5.groupby(d5.index.year).transform("mean")
    b = d5 - base; a = d5.shift(-5) - base; return pd.DataFrame({"before": b, "after": a, "V": b - a}).dropna()


def events(A, Y, m, w):
    L = legs(Y, m); d = pd.to_datetime(sorted(set(A[A.years == m].auction_date))); d = d[(d >= w[0]) & (d <= w[1])]
    pos = [p for p in L.index.get_indexer(d) if p >= 0]; keep = []
    for p in pos:
        if not keep or p - keep[-1] > 5: keep.append(p)
    return L, np.array(keep, int)


def test(x, alt):
    h = S.hac_mean(x, alternative=alt); b = S.boot_mean(x, alternative=alt); return h, max(h["p"], b["p"])


def run():
    A, Y = load(); L = Ledger(); T = L.trials().set_index("variant"); out = {}
    for k, (m, leg, w, alt) in TESTS.items():
        G, i = events(A, Y, m, w); x = G[leg].to_numpy()[i]; h, p = test(x, alt)
        out[k] = {"test": name(k), "n": len(x), "effect_bp": round(h["effect"], 3), "se": round(h["se"], 3), "t": round(h["t"], 2), "p": p, "p_hac": h["p"],
                  "before": round(float(G.before.to_numpy()[i].mean()), 3), "after": round(float(G.after.to_numpy()[i].mean()), 3),
                  "smallest_detectable_bp": round(S.mde(h["se"], alpha=ALPHA if k[0] == "H" else 0.05, two_sided=False), 2)}
        if pd.isna(T.loc[name(k)].p): L.record(T.loc[name(k)].id, n=len(x), effect=h["effect"], se=h["se"], t=h["t"], p=p)
    cal = {}
    for k in ("R1", "R2", "H1", "H2", "H3", "H4"):                   # C1 shuffled dates, C2 planted effect (half the published size)
        m, leg, w, alt = TESTS[k]; G, i = events(A, Y, m, w); v = G[leg][(G.index >= w[0]) & (G.index <= w[1])].to_numpy(); n = len(i)
        plant = {"V": {2: 2.43, 10: 1.79}.get(m, 1.79), "before": 0.79, "after": -1.0}[leg]
        gap = len(v) / n
        def draw(rng, add=0.0):                                    # one random day per equally long stretch, any day equally likely
            j = np.minimum((np.arange(n) * gap + rng.random(n) * gap).astype(int), len(v) - 1); return v[j] + add
        f = lambda x: S.hac_mean(x, alternative=alt)["p"]
        cal[k] = {"false_alarms_at_5%": S.calibrate(f, draw, worlds=2000)["rate"], "planted_bp": plant,
                  "planted_found_at_5%": S.calibrate(f, lambda r: draw(r, plant), worlds=2000, seed=1)["rate"],
                  "planted_found_at_0.25%": S.calibrate(f, lambda r: draw(r, plant), worlds=2000, alpha=ALPHA, seed=1)["rate"]}
    m_all = L.count()["total"]                                       # strict: HAC p x every test ever run (the bootstrap p stops at 0.0005)
    for k in out:
        out[k]["strict_p"] = min(1.0, out[k].pop("p_hac") * m_all); s = 1 if TESTS[k][3] == "greater" else -1
        out[k]["passes"] = bool(out[k]["p"] < 0.05 and out[k]["effect_bp"] >= NEED[k]) if k in NEED else \
            bool(out[k]["p"] < ALPHA and abs(out[k]["t"]) >= 3 and s * out[k]["effect_bp"] > COST)
    lab = out["R1"]["passes"] and 0.03 <= cal["R1"]["false_alarms_at_5%"] <= 0.08
    json.dump({"lab_validated": bool(lab), "tests": out, "calibration": cal, "ledger": L.count()}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(pd.DataFrame(out).T.drop(columns="test").to_string()); print(pd.DataFrame(cal).T.to_string()); print("lab validated:", lab, L.count())


def register():
    L = Ledger()
    for d, n, s in LEGACY: L.add_legacy(d, n, s)
    L.register_many([dict(domain="treasury-auctions", hypothesis=HYP, variant=name(k), alternative=TESTS[k][3],
                          plan={"design": "research/domains/auctions/DESIGN.md", "alpha": ALPHA if k[0] == "H" else "lab check"}) for k in TESTS])
    print(L.count(), L.head())


if __name__ == "__main__": {"register": register, "run": run}[sys.argv[1]]()
