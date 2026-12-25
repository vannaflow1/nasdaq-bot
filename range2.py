"""range2.py - "second opinion" on tomorrow's NQ high-low range (RV1, approved 14 Dec 2026, live since v4.4).

The brain uses option prices and past daily ranges. This one also uses how the last 1, 5 and 22 sessions moved minute by minute (realized
variance, jumps split off). On 2022-25, years it had not seen, it missed by 4.5% less (squared log error) than the same model without that block
(p 0.001, better in 4 of 4 years; rule frozen first: knowledge/frozen/RV1_range_design.json).
Separate forecast on purpose: the brain, and the stop input of F10/F12/F13 that comes from it, stay exactly as they are.
Size of the day only, never direction.

  python range2.py --fit     once: fit on 2014 - Jan 2026 and store models/range2.json
  python range2.py           nightly after the bar archive: forecast the next session, grade old ones, write status["range2"]"""
import json, os, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, "knowledge"); sys.path.insert(0, os.path.join(HERE, "tools")); sys.path.insert(0, HERE)
MODEL, LOG = os.path.join(HERE, "models", "range2.json"), os.path.join(K, "range2.csv")
OPT, REAL = ["l_impl", "l_rng", "l_rng5", "l_rng20"], ["lc1", "lc5", "lc22", "lj"]
COLS = ["date", "next_date", "made_at", "live", "pred", "lo", "hi", "brain"]


def fit():
    import vol_jump_vrp_study as S
    S.END = "2099-12-31"; D = S.build()[0]; y = D.y_lrng.to_numpy(); X = D[OPT + REAL].to_numpy(float); ok = np.isfinite(y) & np.isfinite(X).all(1)
    b = np.linalg.lstsq(np.c_[np.ones(ok.sum()), X[ok]], y[ok], rcond=None)[0]
    f = S.walk_forward(y, X, (D.session >= "2016-01-04").to_numpy())[0]; e = (y - f)[np.isfinite(y - f)]          # band from forecasts made without knowing the day
    json.dump({"name": "range2 (RV1)", "trained": f"{D.session[ok].iloc[0]} .. {D.session[ok].iloc[-1]}", "n": int(ok.sum()), "features": OPT + REAL, "intercept": float(b[0]),
               "coef": [float(c) for c in b[1:]], "band80": [float(q) for q in np.quantile(e, [.1, .9])], "band_days": len(e)}, open(MODEL, "w"), indent=1)


def realized(folder=None):
    """Realized-variance block per archived session (known at its close). Days with wrong prices and half days are left out."""
    import realized_vol_table as R
    from tools import bad_days as BD
    b = BD.bars("NQ", folder or BD.DIR); bad = BD.excluded("NQ", folder or BD.DIR); O, C, S = [], [], []
    for d, g in b.groupby(b.index.strftime("%Y-%m-%d")):
        if d in bad or len(g) < 300: continue
        m = (g.index.hour * 60 + g.index.minute).to_numpy(); c = pd.Series(g.close.to_numpy()).groupby(m).last().reindex(range(510, 900)).ffill().bfill()   # some bars carry seconds
        if m.max() < 890: continue                                                 # session not finished (or a half day)
        C.append(c.to_numpy()); O.append(np.r_[g.open.iloc[0], c.to_numpy()[1:]]); S.append(d)
    if not S: return pd.DataFrame(columns=REAL)
    M = R.measures(np.array(O), np.array(C)); H = R.har_design(M.c, M.j, M.rv); H.index = S; return H[REAL]


def forecast(feat, real, m):
    x = np.array([feat.get(k, np.nan) for k in OPT] + [real[k] for k in REAL], float)
    if not np.isfinite(x).all(): return None
    l = m["intercept"] + float(np.dot(m["coef"], x)); return [float(np.exp(l + e)) for e in (0, *m["band80"])]


def update(now=None, folder=None, preds=None, log=LOG):
    """One row per brain forecast day. live = written before the session opened; later rows are only for comparison."""
    now = now or datetime.now(timezone.utc); m = json.load(open(MODEL)); H = realized(folder); P = pd.read_csv(preds or os.path.join(HERE, "brain_preds.csv"))
    old = pd.read_csv(log) if os.path.exists(log) else pd.DataFrame(columns=COLS); have = set(old.next_date); new = []
    for r in P.drop_duplicates("next_date", keep="last").itertuples():
        if r.next_date in have or r.date not in H.index: continue
        f = forecast(json.loads(r.feat), H.loc[r.date], m)
        if f is None: continue
        opens = datetime.fromisoformat(f"{r.next_date}T08:30:00").replace(tzinfo=ZoneInfo("America/Chicago"))
        new.append([r.date, r.next_date, now.isoformat(timespec="seconds"), now < opens, *[round(v, 6) for v in f], round(float(r.pred), 6)])
    out = pd.concat([old, pd.DataFrame(new, columns=COLS)], ignore_index=True) if new else old
    out = out.sort_values("next_date").astype({c: float for c in ("pred", "lo", "hi", "brain")}); out.to_csv(log, index=False); return out, P


def score(L, P):
    """Both forecasts on the same graded days. -> dict or None"""
    a = pd.to_numeric(P.drop_duplicates("next_date", keep="last").set_index("next_date").actual, errors="coerce"); D = L.assign(act=L.next_date.map(a)).dropna(subset=["act"])
    if not len(D): return None
    e2, e1 = np.log(D.act / D.pred), np.log(D.act / D.brain)
    return {"n": len(D), "live": int(D.live.astype(bool).sum()), "miss2": float(np.sqrt((e2 ** 2).mean())), "miss1": float(np.sqrt((e1 ** 2).mean())), "closer": int((e2.abs() < e1.abs()).sum()),
            "inside": float(((D.act >= D.lo) & (D.act <= D.hi)).mean())}


def lines(L, P, today=None):
    if not len(L): return ["Second opinion: not enough archived sessions yet."]
    r = L.iloc[-1]; g = score(L, P); today = today or str(datetime.now(ZoneInfo("America/New_York")).date())
    out = ["Second opinion on day size: none for the next session (the last one was a half day or had wrong prices)."] if r.next_date < today else [f"Second opinion on day size for {r.next_date}: high-low range ~{r.pred:.2%} (80% band {r.lo:.2%} to {r.hi:.2%}); the brain says ~{r.brain:.2%}."]
    if g: out.append(f"Compared on {g['n']} days: closer than the brain on {g['closer']}; {g['inside']:.0%} inside its band." + (" Too few days to judge." if g["n"] < 60 else ""))
    return out + ["Size of the day only, not direction."]


def main():
    if "--fit" in sys.argv: fit(); print(open(MODEL).read()); return
    L, P = update(); t = lines(L, P); print("\n".join(t)); print(score(L, P)); f = os.path.join(HERE, "status.json"); s = json.load(open(f))
    s["range2"] = t; s["range2_pred"] = {"date": str(L.next_date.iloc[-1]), "pred": float(L.pred.iloc[-1])} if len(L) else None; json.dump(s, open(f, "w"), indent=1)


if __name__ == "__main__": main()
