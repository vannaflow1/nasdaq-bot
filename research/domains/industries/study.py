"""study.py - the industry study exactly as written in DESIGN.md.   python -m research.domains.industries.study register | check | run
Downloads into memory only. Never write the raw returns to a file: the library forbids passing them on."""
import io, json, os, re, sys, urllib.request, zipfile
import numpy as np, pandas as pd
from research.core import stats as S
from research.core.ledger import Ledger

HERE = os.path.dirname(os.path.abspath(__file__)); CUT = "2021-12-31"; COST = 0.0005; Q = 6; ALPHA = 0.01 / 3
URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/30_Industry_Portfolios{}_CSV.zip"
OLD, NEW = ("1963-07-01", "1995-07-31"), ("1999-09-01", CUT)
TESTS = {"L1": ("momentum", OLD, False), "I1": ("momentum", NEW, True), "I2": ("neighbours", NEW, True), "I3": ("laggards", NEW, True)}
HYP = "Some industries react later than others, so past industry returns predict which industries do better next"


def name(k):
    s, w, net = TESTS[k]; return f"{k}: {s}, {w[0]} to {w[1]}, {'after' if net else 'before'} costs"


def parse(text, daily):
    """First table of the file = value-weighted returns in percent."""
    lines = text.splitlines(); n = 8 if daily else 6
    i = next(j for j, l in enumerate(lines) if re.match(rf"^\s*\d{{{n}}}\s*,", l)); head = [c.strip() for c in lines[i - 1].split(",")][1:]; rows = []
    while i < len(lines) and re.match(rf"^\s*\d{{{n}}}\s*,", lines[i]): rows.append([c.strip() for c in lines[i].split(",")]); i += 1
    d = pd.DataFrame([r[1:] for r in rows], columns=head, dtype=float); t = pd.to_datetime([r[0] for r in rows], format="%Y%m%d" if daily else "%Y%m")
    d.index = t if daily else t + pd.offsets.MonthEnd(0)
    return d.where(d > -99).loc["1950-01-01":CUT] / 100


def download(daily):
    r = urllib.request.Request(URL.format("_daily" if daily else ""), headers={"User-Agent": "research-script"})
    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(r, timeout=180).read())); return parse(z.read(z.namelist()[0]).decode("latin-1"), daily)


def weekly(D):
    return ((1 + D).resample("W-FRI").prod(min_count=1) - 1).loc[:CUT].dropna(how="all")


def signals(kind, R):
    """Signal known at the END of each row; it is traded in the next row."""
    if kind == "momentum": return R
    if kind == "laggards":
        m = R.mean(axis=1); beta = R.rolling(52).cov(m).div(m.rolling(52).var(), axis=0).shift(1); return -(R - beta.mul(m, axis=0))
    X = R.loc["1960-01-01":].to_numpy(); out = np.full(X.shape, np.nan)             # neighbours
    for t in range(120, len(X)):
        past = X[:t + 1]; mu, sd = past.mean(0), past.std(0); Z = (past - mu) / sd; A = Z[:-1]; Y = past[1:] - past[1:].mean(0); G = A.T @ A; H = A.T @ Y
        for i in range(X.shape[1]):
            o = np.arange(X.shape[1]) != i; b = np.linalg.solve(G[np.ix_(o, o)] + len(A) * np.eye(o.sum()), H[o, i]); out[t, i] = Z[-1][o] @ b
    return pd.DataFrame(out, index=R.loc["1960-01-01":].index, columns=R.columns)


def weights(sig):
    s = sig.to_numpy(); r = np.argsort(np.argsort(s, axis=1, kind="stable"), axis=1); n = s.shape[1]
    w = (r >= n - Q) / Q - (r < Q) / Q; w = w.astype(float); w[~np.isfinite(s).all(1)] = 0; return w


def trade(sig, R, net=True):
    """Return of the next row, minus costs on what has to be traded after last row's price moves. -> DataFrame gross, net, turnover"""
    x = R.loc[sig.index].to_numpy(); w = weights(sig); hold = w[:-1]; ret = x[1:]; gross = (hold * ret).sum(1)
    before = np.vstack([np.zeros(x.shape[1]), hold[:-1] * (1 + ret[:-1])]); turn = np.abs(hold - before).sum(1)
    return pd.DataFrame({"gross": gross, "net": gross - COST * turn, "turnover": turn}, index=sig.index[1:])


def data():
    M, D = download(False), download(True)
    if max(M.index.max(), D.index.max()) > pd.Timestamp(CUT): raise SystemExit("reserved years found: stop")
    return {"momentum": M, "neighbours": M, "laggards": weekly(D)}


def check():
    for k, R in data().items():
        N = R.loc[OLD[0]:]; print(k, R.shape, R.index[0].date(), R.index[-1].date(), "missing since 1963:", int(N.isna().sum().sum()), "largest move", round(float(N.abs().max().max()), 2),
                                  "duplicates", int(R.index.duplicated().sum()), "columns", len(set(R.columns)))


def run(R=None):
    R = R or data(); L = Ledger(); T = L.trials().set_index("variant"); out, cal = {}, {}
    P = {k: trade(signals(k, R[k]), R[k]) for k in R}
    for k, (s, w, net) in TESTS.items():
        q = P[s].loc[w[0]:w[1]]; per = 52 if s == "laggards" else 12; x = q["net" if net else "gross"].to_numpy() * 100
        h = S.hac_mean(x, alternative="greater"); p = max(h["p"], S.boot_mean(x, alternative="greater")["p"]); a = ALPHA if net else 0.05
        out[k] = {"test": name(k), "periods": len(x), "mean_pct": round(h["effect"], 3), "per_year_pct": round(h["effect"] * per, 1), "gross_per_year_pct": round(float(q.gross.mean()) * per * 100, 1),
                  "cost_per_year_pct": round(float((q.gross - q.net).mean()) * per * 100, 1), "sharpe": round(float(x.mean() / x.std() * per ** .5), 2), "t": round(h["t"], 2), "p": p,
                  "smallest_detectable_per_year_pct": round(S.mde(h["se"], alpha=a, two_sided=False) * per, 1), "strict_p": min(1.0, h["p"] * L.count()["total"]),
                  "passes": bool(p < a and h["t"] >= 3) if net else bool(p < a and h["effect"] >= 0.36)}
        if pd.isna(T.loc[name(k)].p): L.record(T.loc[name(k)].id, n=len(x), effect=h["effect"], se=h["se"], t=h["t"], p=p)
        N = (R[s].loc[w[0]:w[1]] * 100).dropna().to_numpy(); plant = 0.36 * 12 / per
        def draw(rng, add=0.0):
            o = np.argsort(rng.random(N.shape), axis=1); return np.take_along_axis(N, o[:, :Q], 1).mean(1) - np.take_along_axis(N, o[:, Q:2 * Q], 1).mean(1) + add
        f = lambda v: S.hac_mean(v, alternative="greater")["p"]
        cal[k] = {"false_alarms_at_5%": S.calibrate(f, draw, worlds=2000)["rate"], "planted_per_year_pct": round(plant * per, 1), "planted_found": S.calibrate(f, lambda r: draw(r, plant), worlds=2000, alpha=a, seed=1)["rate"]}
    lab = out["L1"]["passes"] and 0.03 <= cal["L1"]["false_alarms_at_5%"] <= 0.08
    json.dump({"lab_validated": bool(lab), "tests": out, "calibration": cal, "ledger": L.count()}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    pd.set_option("display.width", 300); print(pd.DataFrame(out).drop("test").to_string()); print(pd.DataFrame(cal).to_string()); print("lab validated:", lab, L.count())


def register():
    L = Ledger(); L.register_many([dict(domain="industries", hypothesis=HYP, variant=name(k), alternative="greater",
                                        plan={"design": "research/domains/industries/DESIGN.md", "alpha": round(ALPHA, 5) if TESTS[k][2] else "lab check"}) for k in TESTS]); print(L.count(), L.head())


if __name__ == "__main__": {"register": register, "check": check, "run": run}[sys.argv[1]]()
