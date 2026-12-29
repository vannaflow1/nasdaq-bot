"""tools/orb_sim_check.py - grades the opening-candle simulation: what do real orders cost, and does the platform do what the model says?

  python tools/orb_sim_check.py ledger_Far5R.csv ledger_Far3R.csv ...      files from Documents\\NinjaTrader 8\\volta_orb
  ... --no-model                                                          costs only, without the comparison with Volta's own bars

ONE cost definition, everywhere: points lost against the prices of the model =
  entry slippage (fill against the first price after 09:35) + exit slippage (fill against stop, target or 16:00 price) + commission and fees.
Limits (fixed 29 Dec 2026, before the first trade, in 1/10,000 of the price): average up to 1.2 = ENCOURAGING, up to 2.0 = INCONCLUSIVE, above = STOP AND REWORK.
At NQ 28,000 that is 3.4 and 5.6 points. The verdict needs 40 trades. A simulation fills better than a market, so a good grade is necessary, not sufficient."""
import argparse, json, os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
GOOD, BAD, NEED, USD_POINT, FEE = 1.2, 2.0, 40, 2.0, 0.75              # FEE: points per round trip if the platform books none ($1.50, an assumption)
RULE = {"Half15R": (0.5, 15.0), "Far5R": (1.0, 5.0), "Far3R": (1.0, 3.0), "Half5R": (0.5, 5.0)}


def read(paths):
    d = pd.concat([pd.read_csv(p, dtype={"id": str, "session": str, "reason": str, "anomalies": str}) for p in paths], ignore_index=True)
    if d[d.status == "TRADE"].id.duplicated().any(): raise SystemExit("The same trade id appears twice. Check the files.")
    return d


def costs(d):
    t = d[d.status == "TRADE"].copy(); paid = (t.commission_usd.fillna(0) + t.fees_usd.fillna(0)) / (USD_POINT * t.contracts); t["fee_points"] = np.where(paid > 0, paid, FEE); t["fee_assumed"] = paid <= 0
    t["cost"] = t.entry_slippage + t.exit_slippage + t.fee_points; t["cost_bp"] = 1e4 * t.cost / t.entry; t["net_R"] = (t.gross_points - t.fee_points) / t.risk_points; return t


def grade(t):
    t = t[np.isfinite(t.cost)]; n = len(t)
    if not n: return {"trades": 0, "verdict": "NO TRADES YET"}
    q = lambda c, p: round(float(np.quantile(t[c], p)), 2); m = float(t.cost_bp.mean()); v = "ENCOURAGING" if m <= GOOD else "INCONCLUSIVE" if m <= BAD else "STOP AND REWORK"
    return {"trades": n, "verdict": v if n >= NEED else f"TOO EARLY ({n} of {NEED} trades; so far it would be {v})", "average_cost_points": round(float(t.cost.mean()), 2), "average_cost_bp": round(m, 2), "middle": q("cost", .5), "1_in_10_worse_than": q("cost", .9), "1_in_20_worse_than": q("cost", .95), "worst": round(float(t.cost.max()), 2),
            "entry": round(float(t.entry_slippage.mean()), 2), "stop_exits": round(float(t.exit_slippage[t.exit_reason == "stop"].mean()), 2) if (t.exit_reason == "stop").any() else None, "fees": round(float(t.fee_points.mean()), 2), "fees_assumed": bool(t.fee_assumed.any()), "net_R_total": round(float(t.net_R.sum()), 2)}


def compare(d, bars):
    """Every ledger day against the model on Volta's own bars, with one reason per difference."""
    from payout import strategies as S
    O, H, L, C, V, pc, ses = bars; pos = {str(s): i for i, s in enumerate(ses)}; T = {k: S.opening_candle(bars, *RULE[k]) for k in d.setting.unique()}; rows = []
    for r in d.itertuples():
        i = pos.get(r.session)
        if i is None: rows.append((r.id, "DATA", "Volta has no complete bars for this day")); continue
        m = T[r.setting][i]; model = m[0] < 1e8; f = O[i, 5] / S.LEVEL; traded = r.status == "TRADE"; off = max(abs(r.candle_high - r.candle_low - (H[i, :5].max() - L[i, :5].min())), abs((r.candle_close - r.candle_open) - (C[i, 4] - O[i, 0])))
        if model != traded:
            roll = not np.isfinite(pc[i]); why = "MODEL" if roll and "gap" in str(r.reason) else "DATA" if "gap" in str(r.reason) or off > 3 or traded else "PLATFORM"
            rows.append((r.id, why, ("only the model trades: " + str(r.reason)) if model else "only the script trades (gap limit or candle differs)")); continue
        if not traded: rows.append((r.id, "SAME", "no trade")); continue
        side = 1 if r.side == "LONG" else -1; ms = int(np.sign(C[i, 4] - O[i, 0])); g, k = m[1] * f, r.gross_points; stop, tgt = abs(m[1] + m[0]) < .02 * m[0] or m[1] < -m[0], abs(m[1] - RULE[r.setting][1] * m[0]) < .02 * m[0]; end = "stop" if stop else "target" if tgt else "time"
        if side != ms or off > 3: rows.append((r.id, "DATA", f"candles differ by {off:.2f} points"))
        elif r.exit_reason in ("emergency", "platform") or isinstance(r.anomalies, str) and r.anomalies: rows.append((r.id, "PLATFORM", f"{r.exit_reason}: {r.anomalies}"))
        elif r.exit_reason != end: rows.append((r.id, "FILL ORDER", f"model {end} {g:+.1f}, script {r.exit_reason} {k:+.1f} points"))
        elif abs(g - k) > max(2.0, .1 * m[0] * f): rows.append((r.id, "FRICTION", f"model {g:+.1f}, script {k:+.1f} points before fees"))
        else: rows.append((r.id, "SAME", f"{k:+.1f} points: win or loss belongs to the strategy"))
    return pd.DataFrame(rows, columns=["id", "class", "detail"])


def main():
    p = argparse.ArgumentParser(); p.add_argument("files", nargs="+"); p.add_argument("--no-model", action="store_true"); a = p.parse_args(); d = read(a.files); t = costs(d); out = {"all": grade(t), **{k: grade(g) for k, g in t.groupby("setting")}}
    print(json.dumps(out, indent=1)); idle = d[d.status != "TRADE"]; print("\nDays without a trade:", idle.reason.str.replace(r"\(.*", "", regex=True).str.strip().value_counts().to_dict())
    if not a.no_model:
        from payout import forward as F
        c = compare(d, F.bars()); print("\nAgainst the model:", c["class"].value_counts().to_dict()); print(c[c["class"] != "SAME"].to_string(index=False) if (c["class"] != "SAME").any() else "no differences")


if __name__ == "__main__": main()
