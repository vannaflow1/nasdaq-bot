from base2 import *; import run as R2
x = R2.band(data.days("ES")); print("loader check, known result ES noise band 397 trades +2.844 net:", len(x), round(x.bp.mean() - 1.0, 3))
g0 = np.random.default_rng(0); D = {}
for m, (cost, tick) in IDX.items():
    b, d, T = candle(m); a = H.simulate(b, T, 1, tick); z = H.simulate(b, T.assign(side=-T.side), 1, tick); n = min(len(a), len(z)); coin = np.where(g0.random(len(a)) < .5, a.R, z.R.reindex(a.index)) - cost / a.stop_bp
    D[m] = pd.Series(np.asarray(coin), index=a.day.to_numpy()); print(m, "sessions", len(d), "trades", len(a), "median stop bp", round(a.stop_bp.median(), 1), "= x cost", round(a.stop_bp.median() / cost, 1), "| share of stops under 20x cost", f"{(a.stop_bp < 20 * cost).mean():.0%}", "| cost in R, mean", round((cost / a.stop_bp).mean(), 3), "| coin spread", round(coin.std(), 2))
P = pd.concat(D, axis=1); q = P.mean(1).dropna(); print("pooled days", len(q), "coin spread of the daily average", round(q.std(), 2), "smallest edge at t 2.5:", round(3.34 * q.std() / len(q) ** .5, 3), "R")
print("\nCURRENCIES"); import datetime
for m, (cost, tick) in FX.items():
    b = bars(m); mod = b.ny.dt.hour * 60 + b.ny.dt.minute; w = b[(mod >= 570) & (mod < 960)]; gd = w.groupby(w.ny.dt.normalize()); rng = ((gd.high.max() / gd.low.min() - 1) * 1e4)
    dt = b.ny.diff(); jump = (np.log(b.open / b.close.shift()) * 1e4).abs(); k = (dt >= pd.Timedelta(minutes=45)) & (dt < pd.Timedelta(hours=3)); big = jump[k].nlargest(12); print(m, "median day range bp", round(rng.median(), 1), "= x cost", round(rng.median() / cost, 1), "| biggest jumps over the daily pause:", [(str(b.ny[i].date()), round(big[i])) for i in big.index])
