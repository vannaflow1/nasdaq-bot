"""tools/paper_replication.py - the intraday papers the owner asked for (24 Dec 2026), replicated on NQ 1-minute bars.

Rules exactly as published, one version each, nothing tuned:
  band     Zarattini, Aziz & Barbon 2024: every 30 min from 10:00 to 15:30 ET, long above max(open, prev close)*(1+sigma), short below
           min(open, prev close)*(1-sigma), sigma = 14-session mean |move from the open| at that minute; stop checked every
           30 min at the band or the session VWAP, whichever is tighter; flat at the close.  (F2/F10 use this band but neither
           the VWAP stop nor the previous-close anchor, so the published exit had never been tested here.)
  last30   Baltussen, Da, Lammers & Martens 2021: last 30 minutes in the direction of prev close -> 15:30 ET.
  last30_1 Gao, Han, Li & Zhou 2018: last 30 minutes in the direction of prev close -> 10:00 ET.
  samehalf Heston, Korajczyk & Sadka 2010 / Murphy & Thirumalai 2017: each half hour in the direction of the same half hour
           yesterday. The papers find it ACROSS stocks (stock minus market); on one index this is a transfer test.
Results in basis points of price per trade, before and after COST_BP. A study, not a family: no alpha slot, no exam, no change
to F10/F12/F13. `band` shares its entries with F10, so it is NOT independent evidence. The years from 2022 have been looked at
by earlier families, so they are a consistency check, not a clean holdout.
Run: python tools/paper_replication.py   -> knowledge/research_out/paper_replication.json"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "knowledge", "research_out", "paper_replication.json")
COST_BP = 0.8                                                    # ~2 NQ points per round trip at 25,000
PERIODS = {"2014-2021": ("2014", "2021"), "2022-2026": ("2022", "2026")}


def sessions():
    import strategy_lab as S
    D = S.data("NQ"); M = D["M"]; sym = M.sym.to_numpy(str); pc = M.yday_close.to_numpy(float).copy()
    pc[1:][sym[1:] != sym[:-1]] = np.nan                         # contract roll: yesterday's close is another contract
    return D["O"], D["H"], D["L"], D["C"], D["V"], pc, M.session.to_numpy(str)


def band(O, H, L, C, V, pc, look=14, mult=1.0):
    """[(session index, side, entry minute, exit minute, return)] - decisions on the last closed bar, fills at the next open."""
    tp = (H + L + C) / 3; vw = np.cumsum(tp * V, 1) / np.maximum(np.cumsum(V, 1), 1); mv = np.abs(C / O[:, :1] - 1); out = []
    for i in range(look, len(O)):
        if not np.isfinite(pc[i]): continue
        sig = mult * mv[i - look:i].mean(0); hi, lo = max(O[i, 0], pc[i]), min(O[i, 0], pc[i]); pos = 0; ep = k0 = None
        for t in list(range(30, 390, 30)) + [389]:
            c = C[i, t - 1]; ub, lb = hi * (1 + sig[t - 1]), lo * (1 - sig[t - 1]); v = vw[i, t - 1]; last = t == 389
            if pos and (last or (pos > 0 and c < max(ub, v)) or (pos < 0 and c > min(lb, v))):
                out.append((i, pos, k0, t, pos * (O[i, t] / ep - 1))); pos = 0
            if not pos and not last:
                pos = 1 if c > max(ub, v) else -1 if c < min(lb, v) else 0
                if pos: ep, k0 = O[i, t], t
    return out


def simple(O, C, pc, kind):
    out = []
    for i in range(1, len(O)):
        if kind == "samehalf":
            for t in range(0, 390, 30):
                s = np.sign(C[i - 1, t + 29] / O[i - 1, t] - 1)
                if s: out.append((i, s, t, t + 29, s * (C[i, t + 29] / O[i, t] - 1)))
        elif np.isfinite(pc[i]):
            s = np.sign(C[i, 359 if kind == "last30" else 29] / pc[i] - 1)
            if s: out.append((i, s, 360, 389, s * (C[i, 389] / O[i, 360] - 1)))
    return out


def stats(rows, ses, lo, hi, n_days):
    R = [(ses[r[0]], r[4] * 1e4) for r in rows if lo <= ses[r[0]][:4] <= hi]
    if not R: return None
    x = np.array([r[1] for r in R]); day = {}
    for d, v in R: day[d] = day.get(d, 0.0) + v - COST_BP
    d = np.concatenate([list(day.values()), np.zeros(max(n_days - len(day), 0))]); yr = {}
    for k, v in day.items(): yr.setdefault(k[:4], []).append(v)
    return {"trades": len(x), "gross_bp": round(float(x.mean()), 2), "net_bp": round(float(x.mean() - COST_BP), 2), "win": round(float((x > COST_BP).mean()), 3),
            "t_net_daily": round(float(d.mean() / d.std() * np.sqrt(len(d))), 2), "sharpe_net": round(float(d.mean() / d.std() * np.sqrt(252)), 2),
            "years_pos": f"{sum(sum(v) > 0 for v in yr.values())}/{len(yr)}"}


def main():
    O, H, L, C, V, pc, ses = sessions(); res = {"cost_bp": COST_BP, "results": {}}
    for name in ("band", "last30", "last30_1", "samehalf"):
        rows = band(O, H, L, C, V, pc) if name == "band" else simple(O, C, pc, name)
        res["results"][name] = {p: stats(rows, ses, *y, sum(y[0] <= s[:4] <= y[1] for s in ses)) for p, y in PERIODS.items()}
    json.dump(res, open(OUT, "w"), indent=1); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
