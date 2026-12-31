# Which trades of the video strategy are the good ones? Result: NO sign passes (31 Dec 2026)
Plan and code were committed before the run (3915772), run once. 1,869 trades, Jan 2014 - 11 Dec 2026, all together +0.237R net. Limits: t 2.6, good half at least +0.40R, better in 3 of 4 periods, robust. Original strategy unchanged.

| Sign | Good half | Rest | Gap, t | Highest the good half can plausibly be (95%) |
|---|---|---|---|---|
| S1 low option gamma | +0.223R | +0.232R | -0.01, -0.1 | +0.34R |
| **S2 room: usual day range against the stop** | **+0.325R** | +0.143R | +0.18, 2.1 | +0.46R |
| S3 distance beyond the normal range | +0.286R | +0.176R | +0.11, 1.3 | +0.41R |
| S4 S&P and Dow move along | +0.183R | +0.291R | -0.11, -1.2 | +0.30R |
| All four together | +0.298R | +0.163R | +0.14, 1.5 | +0.43R |

- Shuffle test: a best t of 2.07 or more comes up by luck in 10% of cases. 2017-2019 has S2 the wrong way round (+0.14R against +0.32R).
- **No sign gets near the +0.50R needed for a $600 purse:** even the upper ends stay below it.
- S5 (buying and selling at the breakout) not run: needs the tick files on the other PC. It keeps its limit of t 2.6 and counts as the sixth and last test.
- S2 may not be tuned or used. It may run beside the paper test as an observation on new days, unchanged.
- These years are now used for improving the strategy. Only new days can confirm any changed version.
- Second version by plain loops: S2 +0.323 / +0.144, S3 +0.279 / +0.183 (ties at the median handled differently).

Code: `run.py`, `check.py`, output `RESULT.txt`, plan `PLAN.md`, book m_signs.
