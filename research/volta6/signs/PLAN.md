# Which trades of the video strategy are the good ones? (31 Dec 2026, written and committed before the run)
The owner's yes in chat, 31 Dec 2026, 15:26: the closed years 2014-2016 and 2020 - 11 Dec 2026 may be opened for THIS one test with these signs. After it, these years can't confirm anything built from it. Original strategy unchanged; anything found becomes a separate development version (viewer-dev-01) and needs new days as proof.

**Trades:** all of `viewer-notrail v1`, one minute late, cost 0.71 bp, NQ Jan 2014 - 11 Dec 2026 (repo to Jan 2026, then NinjaTrader files, as in the historical test).
**Aim:** the minimum found today for a $600 purse is about +0.50R in this shape; +0.40R is the least that is worth a new version.

| Sign | Known at the signal | Expected better | Why |
|---|---|---|---|
| S1 gamma | rank of QQQ dealer gamma of the evening before in the last 252 days | low | dealers with little gamma don't damp moves |
| S2 room | average day range of the last 14 full sessions / stop distance, both in bp | high | the same day offers more R when the stop is small against it |
| S3 distance | (close - band) / stop, in trade direction | high | a more abnormal move has bigger forced buyers behind it |
| S4 company | ES and YM move since 09:30 in trade direction, each divided by its own 14-day average absolute move at that minute, mean of both | high | a broad index move is flow, a lone Nasdaq move can be one stock |
| S5 flow | buying and selling at the breakout | needs the tick files of the other PC | not run now, its share of the error budget is kept |
| ALL | mean of the percentile ranks of S1-S4 (at least 3 available) | high | one combination, equal weights, no fitting |

**Split:** a trade is "good" if its sign beats the median of the up to 250 trades before it (at least 50). Usable live, no look ahead. First 50 trades and trades without the sign are left out.
**A sign passes only if all hold:** (1) good minus rest: t by day at least 2.6 (six tests, about 2.8% for the family), (2) good trades earn at least +0.40R, (3) good beats rest in at least 3 of the 4 periods 2014-16, 2017-19, 2020-Jan 2026, Feb-Dec 2026, (4) the gap is still above zero one minute later and without the 10 best days.
**Beside it:** a shuffle test (signs moved between trades of the same year, 2,000 times) gives the chance that the best of the five results is luck.
**Power:** with half of about 1,800 trades kept, a gap of about 0.29R (kept half +0.39R) is seen 8 times out of 10. Smaller improvements can be missed.
**Whatever comes out:** no other cut, no other version of a sign, no second try on these years. ES and YM 2019-2021, kept for the noise-band confirmation, are only read at the signal minutes of NQ trades; no noise band is computed on them.
