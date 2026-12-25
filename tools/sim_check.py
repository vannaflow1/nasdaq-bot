"""sim_check.py - grades NinjaTrader's simulated trades against Volta's own simulation (frozen rule: 20 sessions, within 0.05R per trade).

  python tools/sim_check.py volta_sim_trades.csv                       compare on Volta's archive bars
  python tools/sim_check.py volta_sim_trades.csv --bars "MNQ 03-27.Last.txt"   fairer: rerun Volta on the bars NinjaTrader itself saw
  A volta_sim_log_F10.txt / _F13.txt in the same folder is read too: days on which the script ran but nothing was traded then count.
  ... --off 2026-12-30,2027-01-04                                      days the PC was off (not counted, not blamed)

Two columns, both always shown:
  rule      Volta exactly as in the forward test, including its extra slippage on wild and news days. THIS decides.
  1 tick    the same trades with 1 tick of slippage on stops, as a SIM account usually fills. Explains gaps that are only the cost model.
Reads only; changes nothing in knowledge/."""
import contextlib, io, json, os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); K = os.path.join(ROOT, "knowledge")
LIMIT, NEED = 0.05, 20


def archive(mk="NQ"):
    import glob
    b = pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in sorted(glob.glob(os.path.join(K, "data", "archive", f"{mk}_*.csv.gz")))])
    return b.assign(ts=b.ts.dt.floor("min")).drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def read_export(path, ref):
    """NinjaTrader export (yyyyMMdd HHmmss;open;high;low;close;volume) -> bars stamped with their START in Chicago time.
    The file does not say its time zone, so the shift is found by comparing 1-minute moves with Volta's archive, day by day (clock changes)."""
    d = pd.read_csv(path, sep=";", header=None, names=["t", "open", "high", "low", "close", "volume"]); d["t"] = pd.to_datetime(d.t.astype(str).str.strip(), format="%Y%m%d %H%M%S")
    r = np.log(ref.set_index("ts").close).diff().dropna(); out = []
    for _, g in d.groupby(d.t.dt.date):
        m = np.log(g.set_index("t").close).diff().dropna(); best = (0, None)
        for s in [60 * h - 1 for h in range(-14, 15)]:
            j = pd.concat([m.set_axis(m.index + pd.Timedelta(minutes=s)), r], axis=1, join="inner").dropna()
            c = j.corr().iloc[0, 1] if len(j) > 60 and (j.std() > 0).all() else 0
            if c > best[0]: best = (c, s)
        if best[0] > 0.8: out.append(g.assign(ts=g.t + pd.Timedelta(minutes=best[1])))
    if not out: raise SystemExit("The exported bars do not fit Volta's archive on any day (wrong instrument, or days Volta has no data for).")
    return pd.concat(out).drop(columns="t").drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def volta(fid, bars, harsh=True):
    """Volta's trades of the frozen variant on these bars. R and entry minute (Chicago) per trade."""
    import families as F, sealed as SE, strategy_lab as S
    from tools import dukascopy as DK
    fam = next(f for f in json.load(open(os.path.join(K, "families.json"))) if f["id"] == fid); sp = F.variants(fam)[int(fam["forward_variant"])]["sleeve"][0]
    a = bars.rename(columns={"open": "o", "high": "h", "low": "l", "close": "c", "volume": "v"}).assign(sym="NQ"); was = S.HARSH
    try:
        S.HARSH = harsh
        with contextlib.redirect_stdout(io.StringIO()):
            A, M = DK.sessions(a[["ts", "o", "h", "l", "c", "v", "sym"]]); M = SE.match_futures_inputs(M, "NQ", None)
            S.install_market("NQ_SIMCHECK", A, M, like="NQ"); T = S.backtest(dict(sp, market="NQ_SIMCHECK"), None, np.arange(14, len(M)))
    finally: S.HARSH = was
    ready = list(M.session.iloc[14:][np.isfinite(M.fc_frac.iloc[14:].astype(float))])
    if not len(T): T = pd.DataFrame(columns=["session", "k", "side", "R"])
    return T.assign(minute=510 + T.k.astype(int))[["session", "minute", "side", "R"]], ready


def compare(sim, V, V1, days):
    """One row per trade of either side. status: match | missing in NinjaTrader | extra in NinjaTrader"""
    rows = []
    for d in days:
        n = sim[sim.session == d].to_dict("records"); one = {(r.minute, r.side): r.R for r in V1[V1.session == d].itertuples()}
        for v in V[V.session == d].itertuples():
            hit = next((x for x in n if x["side"] == v.side and abs(x["minute"] - v.minute) <= 1), None)
            if hit: n.remove(hit)
            rows.append([d, v.minute, v.side, "match" if hit else "missing in NinjaTrader", hit["R"] if hit else np.nan, v.R, one.get((v.minute, v.side), np.nan)])
        rows += [[d, x["minute"], x["side"], "extra in NinjaTrader", x["R"], np.nan, np.nan] for x in n]
    T = pd.DataFrame(rows, columns=["session", "minute", "side", "status", "sim_R", "volta_R", "volta_R_1tick"])
    T["gap"] = (T.sim_R - T.volta_R).abs(); T["gap_1tick"] = (T.sim_R - T.volta_R_1tick).abs(); return T


def read_log(path, fid):
    d = pd.read_csv(path); d = d[(d.variant == fid) & d.account.str.fullmatch(r"Sim\d{3}")]                  # only real SIM days, no history tests
    t = pd.to_datetime(d.entry_time_ct, format="%H:%M:%S"); return pd.DataFrame({"session": d.session, "minute": t.dt.hour * 60 + t.dt.minute, "side": np.where(d.side == "LONG", 1, -1), "R": d.R_after_costs})


def running_days(path):
    """Days on which the script made at least one check on a SIM account (from volta_sim_log_F10.txt / _F13.txt)."""
    import re
    with open(path, encoding="utf-8", errors="replace") as f:
        return {m.group(1) for m in (re.search(r"  Sim\d{3}  Volta (\d{4}-\d{2}-\d{2}) \d{2}:\d{2} CT check: close", l) for l in f) if m}


def report(fid, sim, V, V1, ready, off=(), ran=None):
    ran = {d for d in (ran or ()) if d not in off}; seen = sorted(set(sim.session) | ran)
    if not seen: return [f"{fid}: no SIM trades in the file."], None
    days = [d for d in ready if (d in seen if ran else seen[0] <= d <= seen[-1]) and d not in off]; T = compare(sim, V, V1, sorted(set(days) | set(sim.session)))
    ok = T.assign(good=(T.status == "match") & (T.gap <= LIMIT)).groupby("session").good.all()
    if ran: ok = pd.concat([ok, pd.Series(True, index=[d for d in days if d not in ok.index], dtype=bool)]).astype(bool)      # ran, and neither side traded: agrees
    unknown = sorted(set(sim.session) - set(ready)); clean = int(ok.sum()); m = T[T.status == "match"]
    out = [f"{fid}: {clean} clean sessions of {NEED} needed ({len(ok)} checked, {seen[0]} to {seen[-1]})",
           f"  trades: {len(m)} match, {(T.status == 'missing in NinjaTrader').sum()} missing, {(T.status == 'extra in NinjaTrader').sum()} extra"]
    if len(m): out.append(f"  gap per matching trade: mean {m.gap.mean():.3f}R, largest {m.gap.max():.3f}R (limit {LIMIT}); with 1 tick of slippage: largest {m.gap_1tick.max():.3f}R")
    for r in T[(T.status != "match") | (T.gap > LIMIT)].itertuples():
        why = "" if r.status != "match" else f" sim {r.sim_R:+.2f}R, Volta {r.volta_R:+.2f}R" + (" - only Volta's extra slippage" if r.gap_1tick <= LIMIT else "")
        out.append(f"  {r.session} {r.minute // 60:02d}:{r.minute % 60:02d} CT {'LONG' if r.side == 1 else 'SHORT'}: {r.status}{why}")
    if unknown: out.append(f"  not comparable (Volta has no data or no forecast): {', '.join(unknown)}")
    quiet = [d for d in days if d not in set(T.session)]
    if quiet and not ran: out.append(f"  {len(quiet)} days without a trade on either side are not counted: the log cannot show whether the script was running.")
    return out, {"clean": clean, "passed": clean >= NEED and bool(ok.all())}


def main(a):
    if not a: raise SystemExit(__doc__)
    off = a[a.index("--off") + 1].split(",") if "--off" in a else []; ref = archive(); bars = read_export(a[a.index("--bars") + 1], ref) if "--bars" in a else ref
    print("Bars: " + ("NinjaTrader's own" if "--bars" in a else "Volta's archive (Yahoo). A close right at the band can differ from NinjaTrader's feed."))
    for fid in ("F10", "F13"):
        sim = read_log(a[0], fid); log = os.path.join(os.path.dirname(os.path.abspath(a[0])), f"volta_sim_log_{fid}.txt"); ran = running_days(log) if os.path.exists(log) else None
        if len(sim) or ran: print("\n".join(report(fid, sim, *(lambda x, y: (x[0], y[0], x[1]))(volta(fid, bars), volta(fid, bars, harsh=False)), off, ran)[0]))
        else: print(f"{fid}: no SIM trades in the file.")


if __name__ == "__main__": main(sys.argv[1:])
