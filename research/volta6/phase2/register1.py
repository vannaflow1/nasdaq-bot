"""Line 1, written BEFORE any run (31 Dec 2026, approved in chat): stop width of the original entries as development version viewer-dev-01. One-time script."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from volta6 import registry as G
G.register("m_phase2", "P2-L1", mechanism="The entry rides split-up large orders for hours. A stop inside normal noise throws out trades that were right; a wider one costs size. Nobody pays for the stop itself: this is about the shape of results, not a new edge. Should FAIL if the edge comes from quick moves with rare big winners, because then a wide stop only shrinks them",
 hypothesis="A stop wider than 2 x ATR14 gives calmer results per unit of risk", instrument="NQ", dataset="volta6.data", sample_period="2017-2019, already used: exploratory only",
 entry="entries of the frozen viewer-notrail v1, one full minute late; a trade held longer or shorter can shift later re-entries", exit="first stop at 1.5, 2.5 or 3 x ATR14 instead of 2, out 15:55, no trailing",
 known_at_decision="completed 5-minute bars", baseline="frozen original, same money at risk per trade", costs="0.71 bp per round trip, double shown", variants=["stop15", "stop25", "stop30"], sample_unit="day",
 test="everything compared after scaling each version to the original's daily standard deviation; paired difference per day, 20-day block bootstrap", multiple_testing="3 variants here, 27 earlier ones on these years",
 validation="none on these years, only new days", rejection="INTERESTING only if ALL hold: total R / deepest fall higher; t by day higher; scaled total higher in at least 2 of 3 years; the same direction (scaled total) one minute later and at double cost; and the share of the bootstrap above 0 is at least 90%. Otherwise REJECTED. PROMISING would need the bootstrap's 95% range above 0. The account simulation (frozen account settings of 30 Dec) is shown for all versions but can't make one pass",
 forward_plan="next to the unchanged original on new days, only if the owner says yes")
print("registered")
