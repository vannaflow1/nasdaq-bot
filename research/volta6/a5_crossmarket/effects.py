"""All registered effect studies. Outcome = later return over its own prior-60-day spread; 'bp' = coefficient times the average spread."""
from feats import *
from volta6 import registry as G
D = dates(); P = pd.DatetimeIndex(np.r_[[pd.NaT], D[:-1]])
def T(h): return at(D, h)
def scaled(f): s = np.sqrt((pd.Series(f) ** 2).rolling(60, min_periods=30).mean().shift(1)).to_numpy(); return f / s, s
def look(hid, name, sig, ctrl, f, day, signed=None, show=True):
    """Regress scaled later return on the signal (in units of its spread) and the control; plus raw bp of the top and bottom third of the signal net of the control."""
    y, s = f; day = np.asarray(day); sg = 1.0 if signed is None else signed; Y = y * sg; ok = np.isfinite(Y) & np.isfinite(sig) & np.isfinite(ctrl); Y, x, c, S, dd = Y[ok], sig[ok], ctrl[ok], s[ok], day[ok]
    A = np.column_stack([np.ones(len(x)), c]); e = x - A @ np.linalg.lstsq(A, x, rcond=None)[0]; e /= e.std(); b, t, n = ols(Y, [e, c], dd); raw = Y * S; lo, hi = np.quantile(e, [1 / 3, 2 / 3]); a, z1 = raw[e <= lo], raw[e >= hi]
    yr = pd.DatetimeIndex(dd).year; by = {int(k): round(float(np.polyfit(e[yr == k], raw[yr == k], 1)[0]), 1) for k in np.unique(yr)}; k = S.mean()
    r = dict(n=n, days=len(np.unique(dd)), t=round(t[1], 2), bp_per_sd=round(b[1] * k, 2), top_third_bp=round(z1.mean(), 1), bottom_third_bp=round(a.mean(), 1), diff_bp=round(z1.mean() - a.mean(), 1), t_control=round(t[2], 2), mean_all_bp=round(raw.mean(), 1), slope_by_year=by, seen_80pct_bp=round(2.8 * b[1] * k / t[1], 1))
    G.result(ME, hid, name, r); print(hid, name, r)
def stack(L): return [np.concatenate(x) for x in zip(*L)]
BL = (("09:30", "11:00", "12:30"), ("11:00", "12:30", "14:00"), ("12:30", "14:00", "15:30"))

if __name__ == "__main__":
    # H1
    def conf(t, mk, assets):
        m = z(chg(mk, T("09:30"), T(t))); v = {"VX5": -z(chg("VX5", T("09:30"), T(t))), "GC": -z(chg("GC", T("09:30"), T(t))), "TICK5": z(tick(T("09:30"), T(t)))}
        if "ZN" in assets: v["ZN"] = -z(chg("ZN", T("09:30"), T(t)))
        return np.sign(m) * np.mean([v[a] for a in assets], axis=0), np.abs(m), np.sign(m)
    A3, A4 = ("VX5", "GC", "TICK5"), ("VX5", "GC", "TICK5", "ZN")
    for name, t, mk, a in (("eff_1030_4a_NQ", "10:30", "NQ", A4), ("eff_1030_3a_NQ", "10:30", "NQ", A3), ("eff_1200_4a_NQ", "12:00", "NQ", A4), ("eff_1200_3a_NQ", "12:00", "NQ", A3), ("eff_1030_3a_RTY", "10:30", "RTY", A3)):
        c, size, sg = conf(t, mk, a); look("A5-H1", name, c, size, scaled(fwd(mk, T(t), T("15:59"))), D, sg)
    # H2
    def blocks(mk, other):
        L = []
        for a, b, e in BL:
            m = chg(mk, T(a), T(b)); q = chg("VX5", T(a), T(b)) if other == "VX5" else tick(T(a), T(b)); u, _ = resid(q, m); f, s = scaled(fwd(mk, T(b), T(e))); L.append((u, z(m), f, s, D.to_numpy()))
        return stack(L)
    for mk in ("NQ", "ES", "RTY"): u, m, f, s, dd = blocks(mk, "VX5"); look("A5-H2", f"eff_blocks90_{mk}", u, m, (f, s), dd)
    m = chg("NQ", T("09:30"), T("10:30")); u, _ = resid(chg("VX5", T("09:30"), T("10:30")), m); look("A5-H2", "eff_1030_close_NQ", u, z(m), scaled(fwd("NQ", T("10:30"), T("15:59"))), D)
    p = at(P, "16:00"); m = chg("NQ", p, T("09:30")); u, _ = resid(chg("VX5", p, T("09:30")), m); look("A5-H2", "eff_overnight_NQ", u, z(m), scaled(fwd("NQ", T("09:30"), T("15:59"))), D)
    # H3
    for mk in ("NQ", "RTY"): u, m, f, s, dd = blocks(mk, "TICK5"); look("A5-H3", f"eff_lag_blocks90_{mk}", u, m, (f, s), dd)
    m = chg("NQ", T("09:30"), T("12:00")); u, _ = resid(tick(T("09:30"), T("12:00")), m); F = scaled(fwd("NQ", T("12:00"), T("15:59"))); look("A5-H3", "eff_lag_1200_close_NQ", u, z(m), F, D)
    g = data.days("NQ", "09:30", "12:00", b=bars("NQ")); i = g["dates"].get_indexer(D); hi, lo, c = g["h"].max(1)[i], g["l"].min(1)[i], g["c"][:, -1][i]; pos = (c - lo) / (hi - lo); ext = np.where(i < 0, 0, np.where(pos >= 0.8, 1, np.where(pos <= 0.2, -1, 0))).astype(float); ext[ext == 0] = np.nan
    br = z(tick(T("11:00"), T("12:00")) - tick(T("09:30"), T("11:00"))); look("A5-H3", "eff_extreme_1200_NQ", ext * br, np.abs(z(m)), F, D, ext)
    # H4
    for name, t, ms in (("eff_1030_2i", "10:30", ("NQ", "RTY")), ("eff_1200_2i", "12:00", ("NQ", "RTY")), ("eff_1030_4i", "10:30", ("NQ", "RTY", "ES", "YM")), ("eff_1200_4i", "12:00", ("NQ", "RTY", "ES", "YM"))):
        Z = np.array([z(chg(k, T("09:30"), T(t))) for k in ms]); mm = Z.mean(0); look("A5-H4", name, np.abs(mm) / np.sqrt((Z ** 2).mean(0)), np.abs(mm), scaled(fwd("NQ", T(t), T("15:59"))), D, np.sign(mm))
