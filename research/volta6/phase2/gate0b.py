import warnings; warnings.filterwarnings("ignore"); from base2 import *; import run as R2
g0 = np.random.default_rng(0); D = {}
for m, (cost, tick) in IDX.items():
    b, d, T = candle(m); T["stop"] = np.maximum(T.stop, 20 * cost * 1e-4 * b.set_index("ny").open.reindex(T.signal + pd.Timedelta(minutes=1)).ffill().to_numpy()); T["target"] = 10 * T.stop
    a = H.simulate(b, T, 1, tick); z = H.simulate(b, T.assign(side=-T.side), 1, tick).set_index("signal").R.reindex(a.signal).to_numpy(); coin = np.where(g0.random(len(a)) < .5, a.R, z) - cost / a.stop_bp; D[m] = pd.Series(np.asarray(coin), index=pd.DatetimeIndex(a.day)); print(m, "trades", len(a), "median stop", round(a.stop_bp.median(), 1), "cost in R", round((cost / a.stop_bp).mean(), 3), "coin spread", round(np.nanstd(coin), 2))
def show(P, name, unit): q = P.mean(axis=1).dropna(); print(name, "days", len(q), "daily coin spread", round(q.std(), 2), "| smallest edge at t 2.5", round(3.34 * q.std() / len(q) ** .5, 3), unit, "| correlation of coin days not shown")
show(pd.DataFrame(D), "INDEX pooled, floor stop", "R")
F = {}
for m, (cost, tick) in FX.items():
    b = bars(m); mod = b.ny.dt.hour * 60 + b.ny.dt.minute; w = b[(mod >= 570) & (mod < 960)]; gd = w.groupby(w.ny.dt.normalize()); rng = (gd.high.max() / gd.low.min() - 1) * 1e4; dt = b.ny.diff(); j = np.log(b.open / b.close.shift()) * 1e4
    k = (dt >= pd.Timedelta(minutes=45)) & (dt < pd.Timedelta(hours=3)); big = j[k].abs().nlargest(9); g = data.days(m, b=b); x = R2.band(g); dr = pd.DatetimeIndex(g["dates"]); f = pd.Series(np.isfinite(g["prev_close"]), index=dr)
    F[m] = (x.bp * np.where(g0.random(len(x)) < .5, 1, -1) - cost).groupby(x.day).sum().reindex(dr[14:]).fillna(0)
    print(m, "sessions", len(dr), "band trades", len(x), "days", x.day.nunique(), "| median day range", round(rng.median(), 1), "bp =", round(rng.median() / cost, 1), "x cost | biggest pause jumps:", [(str(b.ny[i].date()), int(round(j[i]))) for i in big.index])
    q = [d_ for d_ in dr if str(d_.date()) in {str(b.ny[i].date()) for i in big.index} and f[d_]]; print("   of these still used with yesterday's close:", [str(z.date()) for z in q])
show(pd.DataFrame(F), "CURRENCIES pooled", "bp a day")
