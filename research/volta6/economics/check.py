"""Second version of the account simulator in plain Python, written from the rules in PLAN.md, against run.py on 200 years in true order for four policies."""
import importlib.util, pathlib, math, numpy as np
s_ = importlib.util.spec_from_file_location("eco", pathlib.Path(__file__).with_name("run.py")); R = importlib.util.module_from_spec(s_); s_.loader.exec_module(R)
class Acc:
    def __init__(a): a.stage = "eval"; a.new()
    def new(a): a.bal = a.peak = 0.; a.days = []; a.paid = 0; a.idle = 0
def session(a, trades, be, bf, token):
    """returns 'dead', 'idle', 'passed', ('paid', dollars), 'live' or None"""
    funded = a.stage == "funded"; floor = min(a.peak - 1000, 100)
    goal = (min(650, max(1350 - a.bal, 25)) if a.paid == 0 else 650) if funded else max(1500 - a.bal, 25)
    risk = bf if funded else be; day = 0.; any_ = False
    for dist, res, low, peak in trades:
        if dist <= 0 or day >= goal - 1e-9: continue
        size = min(20, math.floor(risk / (2 * (dist + 2))), math.floor(max(600 + min(day, 0), 0) / (2 * (dist + 2))))
        if size < 1: continue
        any_ = True; exit_at = min((1.5 if funded else 5) * dist, (goal - day) / (2 * size) + 2)
        if peak >= exit_at + .25: res = exit_at
        if a.bal + day + 2 * size * (min(low, res) - 2) <= floor: return "dead"
        day += 2 * size * (res - 2)
    a.idle = 0 if any_ else a.idle + 1
    if funded and a.idle >= 5:
        if not token: return "idle"
        day -= token; a.idle = 0
    a.bal += day; a.peak = max(a.peak, a.bal); a.days.append((day, any_))
    if not funded: return "passed" if a.bal >= 1500 - 1e-6 else None
    prof = sum(d for d, _ in a.days)
    if a.bal >= 1350 - 1e-6 and prof >= 250 and max(max(d for d, _ in a.days), 0) <= prof / 2 + 1e-6 and sum(t for _, t in a.days) >= 2:
        w = min(1000, a.bal - 1100); a.bal -= w; a.paid += 1; a.days = []; return ("paid", .8 * w)
def year(start, pol, token=0.):
    kind, limit, be, bf, rein = pol; slots, emax = R.ACC[kind]; A = [None] * slots; fees = inc = 0.; n = passed = pays = 0; first = 999
    for k in range(252):
        if k % 21 == 0: month = 0
        for i in range(slots):
            fee = 63. if n < 2 else 73.5
            if A[i] is None and month < limit and sum(x is not None and x.stage == "eval" for x in A) < emax and fees + fee <= 600 + (inc if rein else 0): A[i] = Acc(); fees += fee; n += 1; month += 1
        for i in range(slots):
            if A[i] is None: continue
            e = session(A[i], R.T[0, start + k], be, bf, token)
            if e in ("dead", "idle"): A[i] = None
            elif e == "passed": A[i].stage = "funded"; A[i].new(); passed += 1
            elif e: inc += e[1]; pays += 1; first = min(first, k + 1); A[i] = None if A[i].paid >= 5 else A[i]
    return first, inc - fees, n, passed, pays
for pol, tok in ((("one", 99, 500., 500., 1), 0.), (("one", 2, 500., 350., 1), 4.), (("two together", 3, 600., 500., 1), 0.), (("two staggered", 2, 350., 350., 0), 0.)):
    o = R.replay(pol, token=tok); st = np.linspace(0, len(o) - 1, 200).astype(int); mine = np.array([year(i, pol, tok) for i in st]); d = np.abs(mine - o[st][:, :5]); print(pol, "token", tok, "years identical", int((d.max(1) < 1e-6).sum()), "of 200, largest difference", round(float(d.max()), 6))
