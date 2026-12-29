"""Bars, gap limits and trades of the past opening candle (Jul 2025 - Jan 2026, days that were seen long ago) for OpeningCandleHarness.cs."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from payout import forward as F, strategies as S

out = sys.argv[1]; b = S.since(S.load(), "2024-01-01"); O, H, L, C, V, pc, ses = b; ses = [str(x) for x in ses]; a = int(next(k for k, x in enumerate(ses) if x >= "2025-07-01")); live = [i for i in range(a + 16, len(ses)) if np.isfinite(pc[i])]      # contract-change days: the model has no gap and trades, the script knows the gap (4 days a year)
g = S.gap_size(b)
with open(os.path.join(out, "bars.csv"), "w") as f:
    f.write("t,o,h,l,c\n")
    for i in range(a, len(ses)):
        t0 = pd.Timestamp(ses[i]) + pd.Timedelta(minutes=570)
        for m in range(390): f.write(f"{(t0 + pd.Timedelta(minutes=m)):%Y-%m-%d %H:%M},{float(O[i, m])!r},{float(H[i, m])!r},{float(L[i, m])!r},{float(C[i, m])!r}\n")
pd.DataFrame([(ses[i], ses[i - 1], f"{F.gap_limit(g[:i]):.6f}") for i in live], columns=["day", "after", "limit"]).to_csv(os.path.join(out, "inputs.csv"), index=False)
for name, stop, tgt in (("Half15R", .5, 15.), ("Far5R", 1., 5.), ("Far3R", 1., 3.), ("Half5R", .5, 5.)):
    t = S.opening_candle(b, stop, tgt); rows = []
    for i in live:
        if t[i, 0] < 1e8: p = O[i, 5]; s = int(np.sign(C[i, 4] - O[i, 0])); d = t[i, 0] * p / S.LEVEL; rows.append((ses[i], s, p, p - s * d, d, t[i, 1] * p / S.LEVEL))
    pd.DataFrame(rows, columns=["day", "side", "entry", "stop", "dist", "gross"]).to_csv(os.path.join(out, f"trades_{name}.csv"), index=False)
