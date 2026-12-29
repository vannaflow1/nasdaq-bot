from feats import *
from volta6 import registry as G
if not G._read(ME, "verdicts"):
    G.verdict(ME, "A5-H1", "FAILED", "Coefficient on confirmation negative in all 5 versions (3-year NQ: -2.8 bp, t -0.78 at 10:30; -4.4 bp, t -1.59 at noon). Strategy net +0.026R, t 0.50, no better than coin (p 0.65).", "Only with an outside label for news, not with prices of the same window.")
    G.verdict(ME, "A5-H2", "FAILED", "Registered sign was negative; NQ, ES, RTY blocks +1.4, +1.7, +0.2 bp per spread, all |t| < 1.4. The 95% range in NQ rules out anything more negative than about -1.1 bp. Reversed reading, found in the same data, also failed: t 1.02, and RTY overnight -0.4 bp.", "VX term structure or volume-based VX flow would be new information; the residual alone is not.")
    G.verdict(ME, "A5-H3", "FAILED", "Lagging price does not catch up: NQ blocks -0.8 bp (t -0.61), noon -4.5 bp (t -1.65), RTY +0.8 bp (t 0.87). Part (ii), extremes with failing breadth, has the right sign in NQ (+2.4 bp, t 1.16, visible 5.8) but not in RTY (-0.4); strategy net +0.023R, t 0.38, coin p 0.68.", "Part (ii) alone, with more years of TICK, for effects under 6 bp.")
    G.verdict(ME, "A5-H4", "FAILED", "Agreement does not help momentum: -2.3 bp (t -0.60) at 10:30, -0.1 bp (t -0.03) at noon, 4 indices -5.2 and -4.1 bp. Strategy 283 trades, net -0.033R, t -0.39. The test could see only 7 to 11 bp per spread with 2 indices, so small effects stay open.", "Not before more years of RTY.")
r = G._read(ME, "results")
for x in r:
    if "bp_per_sd" in x: print(f"| {x['id'][3:]} {x['variant']} | {x['n']} / {x['days']} | {x['bp_per_sd']:+.1f} | {x['t']:+.2f} | {x['seen_80pct_bp']:.1f} | {x['top_third_bp']:+.1f} / {x['bottom_third_bp']:+.1f} | {' / '.join(f'{v:+.1f}' for v in x['slope_by_year'].values())} |")
for x in r:
    if "net_R" in x: print({k: x[k] for k in ("id", "n", "gross_R", "flip_gross_R", "net_R", "hard_R", "t_net", "coin_p", "gross_bp", "maxdd_R", "long_R", "short_R")})
print(len(r), G.tried(ME))
