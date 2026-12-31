"""Month by month: description only, nothing chosen. Strategy months 2014 - 11 Dec 2026; accounts as in run.py, purse $600, Builder 25K."""
import sys, pathlib; H_ = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H_), str(H_.parent / "signs")]
import importlib.util, numpy as np, pandas as pd
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
SG = load("signs_run", H_.parent / "signs/run.py"); keep = SG.data.bars; x = SG.build()[1]; m = x.net.groupby(x.day.dt.to_period("M")).agg(["sum", "size"]).reindex(pd.period_range("2014-02", "2026-11", freq="M"), fill_value=0); s = m["sum"]
print("MONTHS", len(s), "up", f"{(s > 0).mean():.0%}", "average", round(s.mean(), 2), "middle", round(s.median(), 2), "R | trades a month", round(m["size"].mean(), 1), "| worst", round(s.min(), 1), s.idxmin(), "best", round(s.max(), 1), s.idxmax(), "| 1 in 10 below", round(s.quantile(.1), 1), "above", round(s.quantile(.9), 1))
run = (s <= 0).astype(int); print("longest row of losing months", int(run.groupby((run == 0).cumsum()).sum().max()), "| 3-month windows up", f"{(s.rolling(3).sum().dropna() > 0).mean():.0%}", "6-month", f"{(s.rolling(6).sum().dropna() > 0).mean():.0%}", "12-month", f"{(s.rolling(12).sum().dropna() > 0).mean():.0%}"); print("2026", s["2026-01":].round(1).to_dict()); print("share of all profit from the best 10% of months", round(s.nlargest(int(len(s) * .1)).sum() / s.sum(), 2))
R = load("combo_run", H_ / "run.py"); d = R.d; T = R.tab(R.VX); T = np.concatenate([T, np.zeros((2, R.ND, 1, 4))], 2)
for per, pool in (("2017-2019", np.flatnonzero((d >= "2017-01-01") & (d < "2020-01-01"))), ("2020-Jan 2026", np.flatnonzero(d >= "2020-01-01"))):
    for bet in (350, 500):
        for sh in (1., .3):
            y0 = R.PE.journeys(pool, 40000, 91)[:, :252]; U0 = np.random.default_rng(92).random(y0.shape + (1,)); Q = np.array([[R.mix(T, 5, sh, pool), R.mix(T, 1.5, sh, pool)]]); out = []
            for hz in (21, 42, 63, 126):
                z = R.play(T[None], y0[:, :hz], U0[:, :hz], np.array([R.pack(R.B25, bet)]), Q, 600.); c = z[:, 1]; out.append(f"{hz // 21} mo: paid {(z[:, 2] > 0).mean():.0%} ahead of fees {(c > 0).mean():.0%} middle {np.median(c):+.0f} good {np.quantile(c, .9):+.0f} bad {np.quantile(c, .1):+.0f} avg {c.mean():+.0f} broke {(c < -537).mean():.0%}")
            print(per, f"${bet} x{sh}", " | ".join(out))
