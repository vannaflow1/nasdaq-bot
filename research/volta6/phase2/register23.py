"""Lines 2 and 3, written BEFORE any result (31 Dec 2026). Gate-0 numbers (counts, stops, coin spreads) were seen, no directional result."""
from base2 import *
C = dict(validation="nothing here is proof; confirmation on 2019-2021 only with the owner's yes", forward_plan="none yet", sample_unit="day, markets averaged per day", known_at_decision="completed bars up to the signal")
G.register("m_phase2", "P2-L2", mechanism="News that arrived overnight is worked off by large orders over hours; the first five minutes show the side. Should fail on quiet days and where the move is over at once",
 hypothesis="Opening candle direction earns at least +0.05R net in ES, YM and RTY together", instrument="ES YM RTY", dataset="owner's 1-minute files, cut", sample_period="ES YM 2017-2018, RTY 10 Jul 2017 - 2019. ES and YM 2006-2018 were ALREADY SEEN for this idea on 29 Dec (t 1.1 and 2.1), only RTY is fresh",
 entry="side of the 09:30-09:34 candle, in at the open of 09:36", exit="stop at the candle's far end but AT LEAST 20 x cost (adaptation: the plain version failed gate 0 with stops of 9 to 10 x cost and was closed untested), target 10R, out 15:55",
 baseline="direction by coin per day, same stops", costs="1.2 / 1.2 / 2.2 bp, double shown, harsh fills shown", variants=["main", "no_small_gaps"],
 test="t over days of the average net R", multiple_testing="variants 4 and 5 of 11 in phase 2, about 2,900 earlier in Volta",
 rejection="Power is weak (smallest visible edge +0.14R, limit was 0.12), so at most INTERESTING. INTERESTING: net at least +0.05R, all three markets above 0, 2 of 3 years above 0, one minute later, double cost and harsh fills above 0, coin p at most 0.05. REJECTED: net at or below 0, or upper end of the 90% range below +0.05R. Else INCONCLUSIVE", **C)
G.register("m_phase2", "P2-L3", mechanism="Large currency orders are split over the day like stock orders. Should fail if currency dealers net the flow within minutes, or if the day range is too small for the cost",
 hypothesis="The published noise band, unchanged, earns more than its cost in four currencies together", instrument="6E 6B 6J 6A", dataset="owner's 1-minute files, cut", sample_period="2017-2018, fresh for this rule",
 entry="published noise band: 14 days, band x1, looks every 30 minutes 10:00-15:30, filled one full minute later", exit="back inside the band or through VWAP at a look, out at the end of the window", baseline="direction by coin per day",
 costs="1.5 / 1.5 / 1.5 / 1.7 bp, double shown", variants=["main", "window_0820_1450", "look20"], test="t over days of the summed net bp, four markets averaged, days without a trade count 0",
 multiple_testing="variants 6 to 8 of 11 in phase 2; close to earlier failures in gold and oil, owner's exception of 31 Dec 2026",
 rejection="PROMISING: t at least 2.5, both years above 0, at least 3 of 4 markets above 0, both neighbours above 0, double cost and one minute later above 0. REJECTED: net at or below 0, or upper end of the 90% range below 0.35 bp a day (half of what one trade costs a day). Else INCONCLUSIVE", **C)
print("registered")
