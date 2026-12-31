"""Written BEFORE any run of these variants (31 Dec 2026, the owner's approval of Phase 1 in chat). One-time script."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from volta6 import registry as G
ME = "m_freq"
BASE = "frozen viewer-notrail v1 (research/volta6/viewer_trend/engine.py, trail=0, one full minute late)"
C = dict(mechanism="Same as VT-H1: a clean, unusually large move for the time of day goes on; question is whether the frozen rule leaves usable entries of that kind untaken",
  instrument="NQ", dataset="volta6.data", sample_period="2017-2019, already used: exploratory only", known_at_decision="completed 5-minute bars, 14 earlier full sessions, last session's close",
  baseline=BASE, costs="0.71 bp per round trip, double cost shown", sample_unit="day (all trades of a day summed)",
  test="paired difference per day to the baseline, 20-day block bootstrap; t by day",
  multiple_testing="7 new variants here, 20 earlier in m_viewer on the same years; nothing can be better than INTERESTING",
  validation="none on these years; only new days",
  rejection="REJECTED unless: total R per month up, total R / max drawdown (by day) not worse, added trades alone positive net, better than baseline total in at least 2 of 3 years, still better one minute later and at double cost. Otherwise INTERESTING",
  forward_plan="only if INTERESTING and the owner says yes: recorded next to the unchanged baseline on new days")
def reg(hid, hyp, entry, variants, exit="stop 2 x ATR14, out 15:55"): G.register(ME, hid, hypothesis=hyp, entry=entry, exit=exit, variants=variants, **C)
reg("F-E1", "The 8-bar breakout condition only removes usable entries", "baseline without the 8-bar breakout", ["no_break"])
reg("F-E2", "Efficiency ratio 0.30 adds usable entries", "baseline with efficiency ratio > 0.30; 0.35 as neighbour, not a candidate", ["er30", "er35_neighbour"])
reg("F-E3", "Signals between 15:00 and 15:30 are usable", "baseline with signal bars ending before 15:30; 15:15 as neighbour, not a candidate", ["cut1530", "cut1515_neighbour"])
reg("F-E4", "A later same-side signal while a trade is open is worth a second position, more than sizing up the first", 
    "first trades identical to baseline; at most ONE add-on, same side only (no hedging). rearm = after a 5-minute close back inside the band, the next same-side signal. later30 = first same-side signal bar ending at least 30 minutes after the first signal. Add-on has its own 2 x ATR14 stop, out 15:55. Controls: add-on at a random minute while the first trade is open; baseline sized to the same total risk", ["add_rearm", "add_later30"])
print("registered")
