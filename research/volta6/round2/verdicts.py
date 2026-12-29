import sys; sys.path.insert(0, "/home/claude/nasdaq-bot")
from volta6 import registry as G
V = [("R2-H1", "FAILED", "By the limit written beforehand: mean of ES, YM, RTY t 1.35, needed 1.5. Net positive in all three (+2.8, +1.8, +2.3 bp), but only through 2018 and not without the best ten days", "new days; or the volatility reason if it holds on unseen years"),
 ("R2-H2", "FAILED", "YM at 11:30 +0.031R, needed above 0.05; ES falls from +0.126R at 11:30 to about +0.04R at the times next to it. The 11:30 result was a lucky minute", "no"),
 ("R2-H3", "FAILED", "Mean of four pairs -1.0 bp, t -0.55; NQ-YM clearly the wrong way", "no"),
 ("R2-H4", "INCONCLUSIVE", "Right sign in ES, YM, NQ (+1.0, +3.7, +4.6 bp net) and not in gold, but t about 1 on 53-64 days, nearly all in 2018", "years with more days of VIX above 20")]
if not G._read("m_round2", "verdicts"): [G.verdict("m_round2", *v) for v in V]
