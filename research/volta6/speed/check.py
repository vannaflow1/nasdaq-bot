"""Hand-calculated accounts for the goal and day-cap logic. One trade a day, distance 8 points + 2 cost = $20 a micro, so $1,000 = 50 micros, capped at 40 = $800 at risk."""
from fast import *
def T(days): t = np.zeros((2, len(days), K, 4)); t[:, :, 0] = np.array(days, float); return t
def one(days, goal, cap, plan="builder_active"): n = len(days); return sim(T(days), np.arange(n)[None], np.zeros((1, n)), E.pack(P[plan]), 1000., 1000., INF, INF, cap, goal, 1., 1., 0)[0]
# best point 50 points, falls back to -8 (stop). 40 micros x $2 x (50 - 2) = $3,840 at best. Goal $3,000 needs 39.5 points: passed on day 1. Without the goal rule the trade is a loss of 40 x 2 x 10 = $800.
a = one([(8, -8, -8, 50)], True, INF); assert a[0] == 1 and a[4] == 1; a = one([(8, -8, -8, 50)], False, INF); assert a[0] == 999
# best point 39.6: 39.5 + 0.25 not reached -> no pass
assert one([(8, -8, -8, 39.6)], True, INF)[0] == 999
# two stopped trades of $800, then a third: 1,600 + 800 > 2,000 limit -> second account
assert one([(8, -8, -8, 0)] * 4, True, INF)[3] == 2
# funded, day cap 1,300: pass on day 1, then +1,300 and +1,300 = 2,600 = buffer 2,100 + 500, best day exactly 50% -> payout of 500 on day 3, 80% x 95% = 380, minus one fee of 107
a = one([(8, 60, -1, 60)] * 3, True, 1300.); assert a[1] == 3 and abs(a[2] - (380 - 107)) < 1e-6, a
# without the cap the first funded day makes 4,640, the second again: best day 50% -> payout on day 3 too, but of the maximum 2,000
a = one([(8, 60, -1, 60)] * 3, True, INF); print("without cap", a)
print("all hand cases right")
