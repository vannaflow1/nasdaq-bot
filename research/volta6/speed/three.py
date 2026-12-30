"""Three accounts at once with the video strategy: copied, at three firms, started a month apart, or trades dealt out in turn. 2017-2019, frozen settings of firms.py, judged on the other half."""
from firms import *
TT = tables(); D0 = pd.read_pickle("/tmp/firms.pkl"); D0 = D0[D0.goal == "speed"].set_index("plan"); B, L, R_ = "MFFU Builder 50K", "Lucid Pro 50K", "MFFU Rapid 50K"
Tv = np.concatenate([TT["viewer"], np.zeros((2, 1, K, 4))], 1); Tc = np.concatenate([TT["candle"], np.zeros((2, 1, K, 4))], 1); NO = Tv.shape[1] - 1
CS = ((1000., 1000., 5, 2, 1000., True),) * 2
def run(L_, sh, n=4000, HZ=(21, 42, 63, 84, 105, 126, 147, 168, 189, 210, 231, 252)):
    """L_ = list of (plan, strategy, start day, turn or None)."""
    F_, C = [], []
    for h in (0, 1):
        pool = HALF[1 - h]; y0 = E.journeys(pool, n, 31); res = []
        for nm, st, start, turn in L_:
            T = Tv if st == "v" else Tc; s = D0.loc[nm, "chosen" if h == 0 else "chosen2"] if st == "v" else CS[h]; y = y0.copy(); y[:, :start] = NO; U = np.random.default_rng(31 + (st == "c")).random(y.shape)
            if turn is not None: on = Tv[0, y0, 0, 0] > 0; k = np.cumsum(on, 1) - 1; y[on & (k % 3 != turn)] = NO
            price, _, kw = FIRMS[nm]; p = plan(fee=price, **kw); q = (mix(TT["viewer"] if st == "v" else TT["candle"], s[2], sh, pool), mix(TT["viewer"] if st == "v" else TT["candle"], s[3], sh, pool)); res.append([sim2(T, y[:, :z], U[:, :z], p, *s, *q) for z in HZ])
        F_.append(np.min([r[-1][:, 1] for r in res], 0)); C.append(np.stack([sum(r[i][:, 2] for r in res) for i in range(len(HZ))], 1)); 
        X = [sum(r[-1][:, 3] for r in res), sum(r[-1][:, 5] for r in res)]; F_[-1] = np.c_[F_[-1], X[0], X[1]]
    f, c = np.concatenate(F_), np.concatenate(C); return f, c
def show(name, L_):
    f, c = run(L_, .5); g, d_ = run(L_, 1.); z, e = run(L_, 0.); low = np.minimum(c.min(1), 0); print(f"{name:44s} paid 1/2/3m {(f[:,0]<=21).mean():.0%} {(f[:,0]<=42).mean():.0%} {(f[:,0]<=63).mean():.0%} | 3m avg {c[:,2].mean():+.0f} mid {np.median(c[:,2]):+.0f} bad {np.quantile(c[:,2],.1):+.0f} | year avg {c[:,-1].mean():+.0f} mid {np.median(c[:,-1]):+.0f} bad {np.quantile(c[:,-1],.1):+.0f} in profit {(c[:,-1]>0).mean():.0%} | deepest hole 1 in 2/10/20 {-np.quantile(low,.5):.0f} {-np.quantile(low,.1):.0f} {-np.quantile(low,.05):.0f} | evals {f[:,1].mean():.0f} payouts {f[:,2].mean():.1f} | year full {d_[:,-1].mean():+.0f} none {e[:,-1].mean():+.0f}", flush=True)
V_ = lambda nm, s=0, t=None: (nm, "v", s, t)
show("1 Builder", [V_(B)]); show("1 Rapid", [V_(R_)])
show("3 Lucid Pro, same trades", [V_(L)] * 3); show("3 Rapid, same trades", [V_(R_)] * 3); show("Builder + Lucid Pro + Rapid, same trades", [V_(B), V_(L), V_(R_)]); show("the same, started a month apart", [V_(B), V_(L, 21), V_(R_, 42)])
show("the same, trades dealt out in turn", [V_(B, 0, 0), V_(L, 0, 1), V_(R_, 0, 2)]); show("video Builder + video Rapid + candle Lucid", [V_(B), V_(R_), (L, "c", 0, None)])
