import sys, pathlib; ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT), str(ROOT / "research/volta6/viewer_trend")]; sys.dont_write_bytecode = True
import numpy as np, pandas as pd; from numba import njit, prange
from volta6 import data, harness as H, registry as G; from payout import strategies as S, engine as PE; import engine as V
q = pd.concat([pd.read_parquet(f"{data.KD}/nq_full/NQ_1m_{y}.parquet") for y in range(2016, 2027)]); q["ny"] = pd.to_datetime(q.ts).astype("datetime64[us]") + pd.Timedelta(hours=1); q = q.rename(columns={"sym": "contract"}).drop(columns="ts"); b0 = q[(q.ny >= "2016-01-01") & (q.ny < "2026-02-01") & (q.ny.dt.dayofweek < 5)].drop_duplicates("ny").sort_values("ny").reset_index(drop=True); b0 = b0[["ny"] + [c for c in b0 if c != "ny"]]
data.bars = lambda m: b0; b, f = V.features("NQ"); g = data.days("NQ", b=b); d = pd.DatetimeIndex(g["dates"]); ND = len(d); LEVEL = 28128.
def tab(X, K=4):
    """Table [real/flipped, day, leg, (distance, result, low, peak)] in points at today's level."""
    out = np.zeros((2, ND, K, 4))
    for s in (0, 1):
        x = X[s]; i = d.get_indexer(x.day); k = x.groupby("day").cumcount().to_numpy(); ok = (i >= 0) & (k < K); z = LEVEL / x.price; out[s, i[ok], k[ok]] = np.c_[x.stop * z, x.points * z, x.mae * x.stop * z, (x.mfe * x.stop * z).clip(lower=0)][ok]
    return out
v = V.run("NQ", b, f, V.signals(f), trail=0, delay=1); VT = pd.DataFrame({"signal": v.signal, "side": v.side, "stop": v.stop, "exit": v.day + pd.Timedelta(minutes=955)}); VX = [H.simulate(b, VT.assign(side=VT.side * k), 1, .25) for k in (1, -1)]
o, h, l, c = (g[k] for k in "ohlc"); sd = np.sign(c[:, 4] - o[:, 0]); p = o[:, 5]; far = np.where(sd > 0, p - l[:, :5].min(1), h[:, :5].max(1) - p); gr = S.gap_rank((o, h, l, c, g["v"], g["prev_close"], np.array([str(x.date()) for x in d]))); keep = ~(gr <= 1 / 3) & (far > 0) & (sd != 0)
CT = pd.DataFrame({"signal": d + pd.Timedelta(minutes=575), "side": sd, "stop": far, "exit": d + pd.Timedelta(minutes=955)})[keep]
def candle(delay): return [H.simulate(b, CT.assign(side=CT.side * k), delay, .25) for k in (1, -1)]
def both(CX):
    """Candle first, then the day's video trades; a video trade against a candle that has reached neither its stop nor 2R is skipped."""
    out = np.zeros((2, ND, 5, 4)); skipped = 0; A = tab(CX); W = tab(VX)
    ex = H.simulate(b, CT.assign(target=2 * CT.stop), 0, .25); end = pd.Series(ex.entry + pd.to_timedelta(ex.held, unit="min")).set_axis(pd.DatetimeIndex(ex.day)); side = pd.Series(ex.side.to_numpy(), index=pd.DatetimeIndex(ex.day))
    out[:, :, 0] = A[:, :, 0]; out[:, :, 1:] = W; k = VX[0].groupby("day").cumcount().to_numpy()
    for t, j in zip(VX[0].itertuples(), k):
        if j < 4 and t.day in end.index and t.side != side[t.day] and t.entry < end[t.day]: i = d.get_loc(t.day); out[:, i, 1 + j] = 0; skipped += 1
    return out, skipped
N = ("fee", "tgt", "ec", "dll", "mmax", "buf", "minp", "cap1", "cap2", "split", "goal", "fc", "nd", "bet", "te", "tf", "cap")
B25 = dict(fee=63, tgt=1500, ec=99, dll=600, mmax=20, buf=1100, minp=250, cap1=1000, cap2=1000, split=.8, goal=250, fc=.5, nd=2, te=5, tf=1.5, cap=650); L25 = dict(fee=82, tgt=1250, ec=99, dll=0, mmax=20, buf=1100, minp=500, cap1=1000, cap2=1500, split=.9, goal=250, fc=.4, nd=2, te=5, tf=2, cap=500)
def pack(k, bet): return np.array([float(dict(k, bet=bet)[n]) for n in N])
@njit(parallel=True, cache=False)
def play(TT, idx, U, PL, Q, purse):
    J, HZ = idx.shape; n = len(PL); out = np.zeros((J, 5))
    for j in prange(J):
        cash = low = 0.; fw = 999; paid = acc = 0; st = np.zeros((n, 6)); has = np.zeros(n); fu = np.zeros(n)          # bal peak best cycle payouts days
        for k in range(HZ):
            for i in range(n):
                fee, tgt, ec, dll, mmax, buf, minp, cap1, cap2, split, goal, fc, nd, bet, te, tf, cap = PL[i]; s = st[i]
                if has[i] == 0:
                    if cash + purse < fee: continue
                    cash -= fee; acc += 1; has[i] = 1; fu[i] = 0; s[:] = 0.; low = min(low, cash)
                fund = fu[i] > 0; tr = TT[i, 0 if U[j, k, i] < Q[i, int(fund)] else 1, idx[j, k]]; bal = s[0]; fl = min(s[1] - 1000., 100.); x = 0.; dead = traded = False; tg = tf if fund else te; want = cap if fund else min(max(tgt - bal, 25.), ec * tgt)
                if fund and s[4] == 0: want = min(want, max(buf + minp - bal, 25.))
                for a in range(tr.shape[0]):
                    D, r, lo, pe = tr[a]
                    if D <= 0 or x >= want - 1e-9: continue
                    m = np.floor(min(mmax, bet / (2 * (D + 2.))))
                    if dll > 0: m = min(m, np.floor(max(dll + min(x, 0.), 0.) / (2 * (D + 2.))))
                    if m <= 0: continue
                    traded = True; lim = min(tg * D, (want - x) / (2 * m) + 2.)
                    if pe >= lim + .25: r = lim
                    if bal + x + 2 * m * (min(lo, r) - 2.) <= fl: dead = True; break
                    x += 2 * m * (r - 2.)
                if dead: has[i] = 0; continue
                s[0] += x; s[3] += x; s[2] = max(s[2], x); s[1] = max(s[1], s[0]); s[5] += traded
                if not fund:
                    if s[0] >= tgt - 1e-6: fu[i] = 1; s[:] = 0.
                elif s[0] - buf >= minp - 1e-6 and s[3] >= goal and s[2] <= fc * s[3] + 1e-6 and s[5] >= nd:
                    w = min(cap1 if s[4] == 0 else cap2, s[0] - buf); s[0] -= w; cash += split * .95 * w; paid += 1; s[4] += 1; s[2] = s[3] = s[5] = 0.
                    if fw == 999: fw = k + 1
                    if s[4] >= 5: has[i] = 0
        out[j, 0] = fw; out[j, 1] = cash; out[j, 2] = paid; out[j, 3] = acc; out[j, 4] = low
    return out
def meanR(T, side, pool, tg): t = T[side][pool].reshape(-1, 4); t = t[t[:, 0] > 0]; return ((np.where(t[:, 3] >= tg * t[:, 0] + .25, tg * t[:, 0], t[:, 1]) - 2.) / t[:, 0]).mean()
def mix(T, tg, sh, pool): a, z = meanR(T, 0, pool, tg), meanR(T, 1, pool, tg); return float(np.clip((sh * a - z) / (a - z), 0, 1)) if a > z else 1.
if __name__ == "__main__":
    PER = {"2017-2019": np.flatnonzero((d >= "2017-01-01") & (d < "2020-01-01")), "2020-Jan 2026": np.flatnonzero(d >= "2020-01-01")}; C0, C1 = candle(0), candle(1); VT_, (B0, sk) = tab(VX), both(C0); B1 = both(C1)[0]; pad = lambda T: np.concatenate([T, np.zeros((2, ND, 1, 4))], 2); VT5, CT5, CL5 = pad(VT_), pad(tab(C0)), pad(tab(C1)); print("video trades skipped in one account", sk, "of", len(v))
    print("\n1. PLAIN SUM (net R, 2 points of cost at today's level, held to stop or 15:55; candle also with 5R target)")
    for per, pool in PER.items():
        def R(T, tg=1e6): t = T[0][pool]; k = t[..., 0] > 0; r = np.where(k, (np.where(t[..., 3] >= tg * t[..., 0] + .25, tg * t[..., 0], t[..., 1]) - 2.) / np.where(k, t[..., 0], 1), 0.); return r.sum(1), int(k.sum())
        S_ = {"video": R(VT5), "candle 5R": R(CT5, 5.), "candle 5R, 1 min late": R(CL5, 5.)}; S_["both"] = (S_["video"][0] + S_["candle 5R"][0], S_["video"][1] + S_["candle 5R"][1]); S_["both, candle late"] = (S_["video"][0] + S_["candle 5R, 1 min late"][0], S_["video"][1] + S_["candle 5R, 1 min late"][1]); print(per, "sessions", len(pool), "daily correlation video/candle", round(float(np.corrcoef(S_["video"][0], S_["candle 5R"][0])[0, 1]), 2))
        for n_, (r, m) in S_.items(): e = r.cumsum(); print(f"   {n_:24s} trades {m:4d} per trade {r.sum() / m:+.3f}R total {r.sum():+6.0f}R fall {(np.maximum(np.maximum.accumulate(e), 0) - e).max():3.0f}R t {r.mean() / r.std(ddof=1) * len(r) ** .5:+.2f}")
    print("\n2. ACCOUNTS, purse $600, one year"); R_ = {}
    for late in (False, True):
        cT, bT = (CL5, B1) if late else (CT5, B0); PLN = {"video": [(VT5, B25)], "candle": [(cT, dict(B25, tf=2))], "both in one": [(bT, B25)], "two accounts": [(VT5, B25), (cT, L25)]}
        for per, pool in PER.items():
            for bet in (350, 500):
                for sh in (1., .3):
                    for n_, L in PLN.items():
                        if late and (n_ == "video"): continue
                        TT = np.stack([t for t, _ in L]); y = PE.journeys(pool, 20000, 91)[:, :252]; U = np.random.default_rng(92).random(y.shape + (len(L),)); Q = np.array([[mix(t, k["te"], sh, pool), mix(t, k["tf"], sh, pool)] for t, k in L]); z = play(TT, y, U, np.array([pack(k, bet) for _, k in L]), Q, 600.); R_[n_, late, per, bet, sh] = ((z[:, 1] < 0).mean(), (z[:, 0] <= 42).mean(), np.median(z[:, 1]), z[:, 3].mean())
    for (n_, late, per, bet, sh), r in R_.items(): print(f"   {per:13s} ${bet} edge x{sh} {n_ + (' (candle late)' if late else ''):28s} loss year {r[0]:.0%} paid in 42 {r[1]:.0%} middle {r[2]:+.0f} accounts {r[3]:.0f}")
    for n_ in ("both in one", "two accounts"):
        ok = [R_[n_, lt, per, bet, 1.][0] < R_["video", False, per, bet, 1.][0] and R_[n_, lt, per, bet, 1.][1] > R_["video", False, per, bet, 1.][1] for lt in (False, True) for per in PER for bet in (350, 500)]; good = [bet for bet in (350, 500) if all(R_[n_, lt, per, bet, 1.][0] <= .10 and R_[n_, lt, per, bet, 1.][1] >= .60 for lt in (False, True) for per in PER)]; print(n_, "better than video alone in", sum(ok), "of 8 cases ->", "HELPS" if all(ok) else "does not help reliably", "| good enough for $600 at bet", good or "none"); k = "one_account" if n_ == "both in one" else "two_accounts"; G.allowed("m_combo", "CB-1", k); G.result("m_combo", "CB-1", k, {"better_cases": int(sum(ok)), "good_bets": good})
    x = VX[0]; x = x[(x.day >= "2017-01-01") & (x.day < "2020-01-01")]; net = (x.R - .71 / x.stop_bp).to_numpy(); cs = pd.Series(sd, index=d).reindex(x.day).to_numpy(); a, z = net[cs == x.side], net[cs == -x.side]; se = np.sqrt(a.var(ddof=1) / len(a) + z.var(ddof=1) / len(z)); t = (a.mean() - z.mean()) / se; print(f"\n3. FILTER 2017-2019: with the candle {a.mean():+.3f}R ({len(a)}), against it {z.mean():+.3f}R ({len(z)}), t {t:+.2f}", "PASS" if t >= 2.6 else "FAIL"); G.allowed("m_combo", "CB-1", "filter"); G.result("m_combo", "CB-1", "filter", {"with": round(float(a.mean()), 3), "against": round(float(z.mean()), 3), "t": round(float(t), 2)})
