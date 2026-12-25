"""study.py - the news-day study exactly as written in DESIGN.md.   python -m research.domains.news_days.study register | run"""
import json, os, sys
import numpy as np, pandas as pd
from research.core import stats as S
from research.core.ledger import Ledger

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "data"); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
# id: (series, news days, first, last, direction, published size, smallest useful size, passes at)
TESTS = {"L1": ("stocks", ("fed",), "1994-09-01", "2011-03-31", "greater", 33.0, 16.5, 0.05),
         "L2": ("stocks", ("fed", "jobs"), "1994-01-01", "2009-12-31", "greater", 10.3, 5.2, 0.05),
         "N1": ("stocks", ("fed",), "2011-04-01", "2021-12-31", "greater", 33.0, 2.0, 0.01 / 3),
         "N2": ("stocks", ("jobs",), "2010-01-01", "2021-12-31", "greater", 10.3, 2.0, 0.01 / 3),
         "N3": ("yield10", ("fed", "jobs"), "2011-04-01", "2021-12-31", "less", -1.0, 0.3, 0.01 / 3)}
HYP = "Markets pay a premium on days with scheduled Fed decisions or jobs reports"


def name(k):
    s, d, a, b, *_ = TESTS[k]; return f"{k}: {s} on {'+'.join(d)} days, {a} to {b}"


def load():
    M = pd.read_csv(os.path.join(DATA, "market.csv"), index_col="date").mkt_rf * 100                      # percent -> bp
    Y = pd.read_csv(os.path.join(ROOT, "research/domains/auctions/data/yields.csv"), index_col="Date").SVENPY10.dropna().diff() * 100
    F = pd.read_csv(os.path.join(DATA, "fomc.csv")); E = pd.read_csv(os.path.join(ROOT, "knowledge/data/econ_events_red.csv"))
    E = E[(E.release_date <= "2021-12-31") & ~E.date_is_estimated.astype(bool)]
    fed = set(F[F.scheduled].date) | set(E[(E.event == "fomc") & (E.release_date >= "2021")].release_date)
    if max(M.index.max(), Y.index.max(), max(fed)) > "2021-12-31": raise SystemExit("reserved years found in the data: stop")
    return {"stocks": M, "yield10": Y}, {"fed": fed, "jobs": set(E[E.event == "nonfarm_payrolls"].release_date), "skip": set(F[~F.scheduled].date)}


def sample(X, D, k):
    s, days, a, b, *_ = TESTS[k]; y = X[s]; y = y[(y.index >= a) & (y.index <= b)].dropna(); on = set().union(*(D[d] for d in days))
    y = y[~y.index.isin(D["skip"] - on)]; return y.to_numpy(), y.index.isin(on).astype(float)


def run():
    X, D = load(); L = Ledger(); T = L.trials().set_index("variant"); out, cal = {}, {}
    for k, (s, days, a, b, alt, pub, need, alpha) in TESTS.items():
        y, f = sample(X, D, k); h = S.hac_regression(y, f, alternative=alt).iloc[1]; p = max(float(h.p), S.boot_regression(y, f, alternative=alt)["p"])
        sgn = 1 if alt == "greater" else -1
        out[k] = {"test": name(k), "news_days": int(f.sum()), "other_days": int((1 - f).sum()), "news_mean_bp": round(float(y[f == 1].mean()), 2),
                  "other_mean_bp": round(float(y[f == 0].mean()), 2), "effect_bp": round(float(h.effect), 2), "se": round(float(h.se), 2), "t": round(float(h.t), 2),
                  "p": p, "p_hac": float(h.p), "smallest_detectable_bp": round(S.mde(float(h.se), alpha=alpha, two_sided=False), 1),
                  "passes": bool(p < alpha and sgn * h.effect >= need and (k[0] == "L" or abs(h.t) >= 3))}
        if pd.isna(T.loc[name(k)].p): L.record(T.loc[name(k)].id, n=len(y), effect=float(h.effect), se=float(h.se), t=float(h.t), p=p)
        base, n = y[f == 0], int(f.sum())
        def draw(rng, add=0.0):
            g = np.zeros(len(base)); g[rng.choice(len(base), n, replace=False)] = 1; return base + add * g, g
        q = lambda d: S.hac_regression(d[0], d[1], alternative=alt).p.iloc[1]
        cal[k] = {"false_alarms_at_5%": S.calibrate(q, draw, worlds=2000)["rate"], "planted_bp": pub / 2,
                  "planted_found": S.calibrate(q, lambda r: draw(r, pub / 2), worlds=2000, alpha=alpha, seed=1)["rate"]}
    m = L.count()["total"]
    for k in out: out[k]["strict_p"] = min(1.0, out[k].pop("p_hac") * m)
    lab = out["L1"]["passes"] and 0.03 <= cal["L1"]["false_alarms_at_5%"] <= 0.08
    json.dump({"lab_validated": bool(lab), "tests": out, "calibration": cal, "ledger": L.count()}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    pd.set_option("display.width", 250); print(pd.DataFrame(out).T.drop(columns="test").to_string()); print(pd.DataFrame(cal).T.to_string()); print("lab validated:", lab, L.count())


def register():
    L = Ledger()
    L.register_many([dict(domain="news-days", hypothesis=HYP, variant=name(k), alternative=TESTS[k][4],
                          plan={"design": "research/domains/news_days/DESIGN.md", "alpha": "lab check" if k[0] == "L" else round(0.01 / 3, 5)}) for k in TESTS])
    print(L.count(), L.head())


if __name__ == "__main__": {"register": register, "run": run}[sys.argv[1]]()
