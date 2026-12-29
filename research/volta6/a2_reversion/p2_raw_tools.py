from lib import *
def yrs(d, v): return {int(k): round(float(x), 1) for k, x in pd.Series(np.asarray(v)).groupby(pd.DatetimeIndex(d).year).mean().items()}
def rec(h, v, r): G.allowed(ME, h, v); r = {k: (round(float(x), 3) if isinstance(x, (float, np.floating)) else x) for k, x in r.items()}; G.result(ME, h, v, r); print(h, v, r, flush=True)
