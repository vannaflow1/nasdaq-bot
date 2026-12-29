"""Hand checks of my own code."""
from lib import *
g, n = two_leg(100., 101., 200., 201., 1.2, 1, 1.6, 1.0)     # A +100 bp, B +50 bp: 100 - 60 = 40; costs 1.6 + 1.2 = 2.8
assert abs(g - 40) < 1e-9 and abs(n - 37.2) < 1e-9
g, n = two_leg(100., 101., 200., 201., 1.2, -1, 1.6, 1.0); assert abs(g + 40) < 1e-9 and abs(n + 42.8) < 1e-9
A, B = data.bars("RTY").set_index("ny"), data.bars("ES").set_index("ny"); x = pair("RTY", "ES", 60); s = x.iloc[100]; d = s.date; p = lambda b, h, m: b.open[d + pd.Timedelta(hours=h, minutes=m)]
assert s.entA == p(A, 10, 31) and s.exB == p(B, 15, 59); assert abs(s.fwd - ((p(A, 15, 59) / p(A, 10, 31) - 1) - s.beta * (p(B, 15, 59) / p(B, 10, 31) - 1)) * 1e4) < 1e-9
N = data.bars("NQ").set_index("ny"); f = fast("NQ", "day", 4); c = 0
for s in f.iloc[::200].itertuples():
    u = s.date + pd.Timedelta(minutes=s.q); mv = N.close[u] / N.close[u - pd.Timedelta(minutes=5)] - 1; e = u + pd.Timedelta(minutes=2)
    assert np.sign(mv) == s.dir and abs(abs(mv) * 1e4 - s.move_bp) < 1e-6; assert abs(-s.dir * (N.open[e + pd.Timedelta(minutes=30)] / N.open[e] - 1) * 1e4 - s.f30) < 1e-6; c += 1
r = np.random.default_rng(0); z = r.normal(size=5000); y = -3 * z + r.normal(size=5000) * 20; b, tt = slope(z, y); assert abs(b + 3) < 1 and -13 < tt < -8
print("all checks pass,", c, "events checked by hand")
from p3_idio import idio
x = idio(5, "day", 30); R = data.bars("RTY").set_index("ny")
for s in x.iloc[::150].itertuples():
    u = s.date + pd.Timedelta(minutes=s.q); f = pd.Timedelta(minutes=5); res = (R.close[u] / R.close[u - f] - 1) - s.beta * (N.close[u] / N.close[u - f] - 1); e = u + pd.Timedelta(minutes=2); z = e + pd.Timedelta(minutes=30)
    assert abs(abs(res) * 1e4 - s.move_bp) < 1e-6; assert abs(-np.sign(res) * ((R.open[z] / R.open[e] - 1) - s.beta * (N.open[z] / N.open[e] - 1)) * 1e4 - s.gross) < 1e-6
print("residual events checked by hand")
