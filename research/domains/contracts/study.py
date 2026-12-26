"""study.py - the contract study exactly as written in DESIGN.md.   python -m research.domains.contracts.study register | check | run
Prices stay in memory. Never write, print or upload them."""
import json, os, sys, time, urllib.error, urllib.request
import numpy as np, pandas as pd
from research.core import stats as S
from research.core.ledger import Ledger

HERE = os.path.dirname(os.path.abspath(__file__)); START, CUT = "2013-01-02", "2021-12-31"; ALPHA = 0.01 / 3; HEDGE = 0.0001; MIN_EVENTS = 300
TESTS = {"L1": ("reaction", 1, False), "K1": ("day 1, open to close", 1, True), "K2": ("5 days from the open", 5, True), "K3": ("20 days from the open", 20, True)}
HYP = "Stocks of listed suppliers keep rising after the Pentagon announces a contract that is big for them"


def name(k): return f"{k}: {TESTS[k][0]}, big awards 2014-2021, {'after' if TESTS[k][2] else 'before'} costs"


def events(): return pd.read_csv(os.path.join(HERE, "events.csv"), parse_dates=["date"])


def get(t, key):
    u = f"https://api.tiingo.com/tiingo/daily/{t}/prices?startDate={START}&endDate={CUT}&format=json"
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Token " + key}), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            if e.code in (401, 403): raise SystemExit(f"price source refused the key (HTTP {e.code})") from None
            if e.code != 429 and i == 2: raise SystemExit(f"{t}: HTTP {e.code}") from None
            time.sleep(3660 if e.code == 429 else 20)
        except OSError: time.sleep(20)
    raise SystemExit(f"{t}: no answer")


def download():
    """The free plan allows 50 requests an hour: pause after 45."""
    key = os.environ.get("TIINGO_KEY", "").strip()
    if not key: raise SystemExit("secret TIINGO_KEY is missing")
    out = {}
    for i, t in enumerate(["SPY"] + sorted(events().ticker.unique())):
        if i and i % 45 == 0: print("pause for the hourly limit", flush=True); time.sleep(3660)
        r = get(t, key)
        if r: d = pd.DataFrame(r); d.index = pd.to_datetime(d.date.str[:10]); out[t] = d
    return out


def panel(raw):
    f = {c: pd.DataFrame({t: d[k] for t, d in raw.items()}).astype(float) for c, k in (("o", "adjOpen"), ("c", "adjClose"), ("pc", "close"), ("v", "volume"))}
    days = raw["SPY"].index.sort_values(); f = {k: x.reindex(days) for k, x in f.items()}
    if days.max() > pd.Timestamp(CUT): raise SystemExit("reserved years found: stop")
    c, o = f["c"], f["o"]; cc = c / c.shift(1) - 1; oc = c / o - 1; m = cc["SPY"]
    beta = (cc.rolling(250, min_periods=120).cov(m)).div(m.rolling(250, min_periods=120).var(), axis=0).shift(1)
    adv = (f["pc"] * f["v"]).rolling(60, min_periods=30).mean()
    return {"days": days, "cc": cc - beta.mul(m, axis=0), "oc": oc - beta.mul(oc["SPY"], axis=0), "adv": adv, "raw": cc, "c": c, "o": o}


def size(P, e):
    """Award / average traded dollars, known at the close of the release day. pos = row of the first trading day AFTER the release."""
    e = e.copy(); e["pos"] = P["days"].searchsorted(e.date, side="right"); e["col"] = [P["adv"].columns.get_indexer([t])[0] for t in e.ticker]
    A = P["adv"].to_numpy(); X = P["cc"].to_numpy(); e = e[e.pos < len(P["days"])]
    ok = (e.col >= 0) & (e.pos > 0); e["adv"] = np.where(ok, A[e.pos - 1, e.col], np.nan); e["ratio"] = e.usd / e.adv
    e["priced"] = ok & np.isfinite(X[e.pos, e.col]) & np.isfinite(e.adv); return e


def big(e):
    line = 1.0; g = e[e.priced]
    while (g.ratio >= line).sum() < MIN_EVENTS and line > 0.01: line /= 2
    return line, g[g.ratio >= line]


def cost(adv): return np.where(adv >= 1e8, 5e-4, np.where(adv >= 2e7, 1e-3, 2.5e-3)) + HEDGE


def series(P, pos, col, hold, net, overnight=False, add=0.0):
    """Daily average of all open positions, in percent, on days with a position."""
    cc, oc = P["cc"].to_numpy(), P["oc"].to_numpy(); n, k = cc.shape; H = np.zeros((n + 1, k), bool)
    for h in range(hold): r = pos + h; q = r < n; H[r[q], col[q]] = True
    H[:n] &= np.isfinite(cc); first = H[:n] & ~np.vstack([np.zeros((1, k), bool), H[:n - 1]]); last = H[:n] & ~H[1:]
    if hold == 1: first = last = H[:n]                       # never held overnight, also not between two awards in a row
    x = np.where(first & (not overnight), oc, cc)
    if add: x = x + add * first
    if net: x = x - np.nan_to_num(cost(P["adv"].shift(1).to_numpy()), nan=0.0026) * (first.astype(int) + last)
    H = H[:n] & np.isfinite(x); d = H.any(1); return np.where(H, x, 0)[d].sum(1) / H[d].sum(1) * 100


def suspicious(P):
    """Price errors, judged without any look at events: a move above 40% that is mostly undone the next day, or one that looks like a split that was not adjusted."""
    r, bad = P["raw"], []
    for i, k in np.argwhere((r.abs() > .4).to_numpy()):
        d, t = r.index[i], r.columns[k]; a = r[t].iloc[i]; two = (1 + a) * (1 + (r[t].iloc[i + 1] if i + 1 < len(r) and np.isfinite(r[t].iloc[i + 1]) else 0)) - 1
        if abs(two) < abs(a) / 4 or min(abs(1 + a - f) / f for f in (1 / 4, 1 / 3, 1 / 2, 2, 3, 4)) < .02: bad.append(f"{t} {d:%Y-%m-%d}")
    return bad


def check(raw=None):
    P = panel(raw or download()); e = size(P, events()); line, b = big(e); miss = e[~e.priced]
    known = e[e.priced]; print("tickers without any price:", sorted(set(events().ticker) - set(P["c"].columns)))
    print("events", len(e), "priced", len(known), "| line", line, "| big events", len(b), "on", b.pos.nunique(), "days,", b.ticker.nunique(), "tickers")
    print("big events by year", b.groupby(b.date.dt.year).size().to_dict()); print("big events by ticker", b.ticker.value_counts().to_dict())
    print("not priced, by ticker", miss.ticker.value_counts().to_dict(), f"= {len(miss) / len(e):.1%} of all events")
    c, o = P["c"], P["o"]
    print("zero or negative prices", int((c <= 0).sum().sum() + (o <= 0).sum().sum()), "| days that move more than 40%", int((P["raw"].abs() > .4).sum().sum()), "| duplicate days", int(P["days"].duplicated().sum()),
          "| gaps inside a listing", {t: int(c[t].loc[c[t].first_valid_index():c[t].last_valid_index()].isna().sum()) for t in c if c[t].loc[c[t].first_valid_index():c[t].last_valid_index()].isna().any()})
    print("first and last day", {t: f"{c[t].first_valid_index():%Y-%m-%d}..{c[t].last_valid_index():%Y-%m-%d}" for t in c if c[t].first_valid_index() > pd.Timestamp("2013-02-01") or c[t].last_valid_index() < pd.Timestamp("2021-12-30")})


def run(raw=None, ledger=None, out_dir=HERE, worlds=1000):
    L = ledger or Ledger(); T = L.trials().set_index("variant")
    if any(name(k) not in T.index for k in TESTS): raise SystemExit("register first")
    if T.loc[[name(k) for k in TESTS]].p.notna().any(): raise SystemExit("already run once")
    P = panel(raw or download()); e = size(P, events()); line, b = big(e)
    if (~e.priced).mean() > 0.05: raise SystemExit("more than 5% of the events have no price: fix the data first")
    print("days that move more than 40%:", int((P["raw"].abs() > .4).sum().sum()), "| look like price errors:", suspicious(P), flush=True)
    if suspicious(P): raise SystemExit("possible price errors: check them first, no result was calculated")
    pos, col = b.pos.to_numpy(), b.col.to_numpy(); out = {}
    for k, (_, hold, net) in TESTS.items():
        x = series(P, pos, col, hold, net, overnight=k == "L1"); g = series(P, pos, col, hold, False, overnight=k == "L1")
        h = S.hac_mean(x, alternative="greater"); p = max(h["p"], S.boot_mean(x, alternative="greater")["p"]); a = ALPHA if net else 0.05
        out[k] = {"test": name(k), "events": len(b), "days": len(x), "mean_pct_per_day": round(h["effect"], 4), "gross_pct_per_day": round(float(g.mean()), 4), "t": round(h["t"], 2), "p": p,
                  "smallest_detectable_pct": round(S.mde(h["se"], alpha=a, two_sided=False), 4), "strict_p": min(1.0, h["p"] * L.count()["total"]), "passes": bool(p < a and h["t"] >= 3) if net else bool(p < a)}
        L.record(T.loc[name(k)].id, n=len(x), effect=h["effect"], se=h["se"], t=h["t"], p=p)
    Q = dict(P); lo = int(P["days"].searchsorted(pd.Timestamp("2014-07-01"))); Q["cc"] = P["cc"] - P["cc"].iloc[lo:].mean(); span = len(P["days"]) - lo; u, inv = np.unique(col, return_inverse=True)
    def draw(rng, add=0.0): return series(Q, lo + (pos - lo + rng.integers(20, span - 20, len(u))[inv]) % span, col, 1, False, overnight=True, add=add)
    f = lambda v: S.hac_mean(v, alternative="greater")["p"]
    cal = {"false_alarms_at_5%": S.calibrate(f, draw, worlds=worlds)["rate"], "planted_pct_per_event": 0.3, "planted_found_at_5%": S.calibrate(f, lambda r: draw(r, .003), worlds=worlds, seed=1)["rate"],
           "planted_found_at_our_limit": S.calibrate(f, lambda r: draw(r, .003), worlds=worlds, alpha=ALPHA, seed=1)["rate"]}
    lab = out["L1"]["passes"] and 0.03 <= cal["false_alarms_at_5%"] <= 0.08
    json.dump({"lab_validated": bool(lab), "big_line": line, "tests": out, "calibration": cal, "ledger": L.count()}, open(os.path.join(out_dir, "results.json"), "w"), indent=1)
    pd.set_option("display.width", 300); print(pd.DataFrame(out).drop("test").to_string()); print(cal); print("lab validated:", lab, L.count()); return out, cal


def register(ledger=None):
    L = ledger or Ledger(); L.register_many([dict(domain="contracts", hypothesis=HYP, variant=name(k), alternative="greater",
                                                  plan={"design": "research/domains/contracts/DESIGN.md", "alpha": round(ALPHA, 5) if TESTS[k][2] else "lab check"}) for k in TESTS]); print(L.count(), L.head())


if __name__ == "__main__": {"register": register, "check": check, "run": run}[sys.argv[1]]()
