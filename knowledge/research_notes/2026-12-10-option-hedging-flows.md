# Deep research 2026-12-10 - Area 1: option-hedging flows into the cash close

Session: Claude deep-research session (first entry in research_notes/, so no rotation constraint).
Status of this file: PART A (mechanism, derivation, pre-registered tests) was written and committed BEFORE any
outcome was computed. PART B (results) was appended afterwards. Discovery data only: NQ sessions 2014-01-03 .. 2021-12-31.

## PART A - pre-registration (written before looking at any outcome)

### Why this question
Volta's own library flagged the two core papers as untestable with daily data:
- Baltussen, Da, Lammers, Martens (2021, JFE), "Hedging demand and market intraday momentum" (library.jsonl
  openalex:W3106590193): "CAN'T TEST PROPERLY with my data - the effect is within the day (rest-of-day return
  predicting the last 30 minutes)".
- Gao, Han, Li, Zhou (2018), "Market intraday momentum" (openalex:W3123013550): "TRANSLATION FAILED ... peek".
- Cheng & Madhavan (2009), "The dynamics of leveraged and inverse ETFs" (openalex:W1866618883): "not testable yet".
Volta has 1-minute NQ bars 08:30-15:00 CT, so the within-day test is possible. No full text of these papers is in
knowledge/papers/ (library abstracts only), so no numbers are quoted from them; the derivation below is our own.

### 1. Mechanism (who is forced to trade, when, why, how much)
- Option dealers (market makers) delta-hedge. With net dealer gamma G$ (dollars of delta change per 1% index move),
  a move of r% over the day changes the dealers' delta by G$ * r. Dealers who are SHORT gamma (G$ < 0) are under-hedged
  in the direction of the move and must trade WITH it (buy after up, sell after down). Many hedgers re-hedge late in the
  day, before the close (end-of-day risk limits, closing-price benchmarks), so this flow concentrates in the last
  30 minutes. Long-gamma dealers (G$ > 0) trade AGAINST the move, so the effect should shrink or reverse.
- Leveraged/inverse ETFs (TQQQ/SQQQ, QLD/QID, PSQ) must rebalance at the close by L(L-1) * r * AUM in the direction of
  the day's return for both bull and bear funds (L(L-1) > 0 for L = 3, 2, -1, -3). This flow is always same-sign as r
  and does not depend on dealer gamma. Volta has no AUM history, so this channel cannot be sized; it predicts a
  same-sign effect on ALL days and (descriptively) one that grows over 2014-21 as these funds grew.
- Combined prediction: r_last30 = a + b * r_rest_of_day, b > 0, and b larger when dealers are short gamma.

### 2. Derivation and size from data
- Flow in the last 30 minutes F = (G$_short + L(L-1)*AUM) * r_ROD. Impact Delta p = lambda * F. Hence
  E[r_L30 | r_ROD] = lambda * (G$ + LETF) * r_ROD: linear in r_ROD, sign +, slope proportional to |short gamma|.
- Scale-free form used for testing: z_L30 = r_L30 / s, z_ROD = r_ROD / s with s = causal daily EWMA sigma
  (strategy_lab ewma_sd, known before the session). The slope b is the same object as above, but this weighting stops
  2020 from dominating.
- Size from 2014-21 data (computed before any outcome; volume and dispersion only):

  | year | NQ px | sd of r_L30 | sd in pts | NQ ctrs 14:30-15:00 | $ volume |
  |---|---|---|---|---|---|
  | 2014 | 3816 | 0.187% | 7.1 | 20.7k | $1.6bn |
  | 2015 | 4437 | 0.268% | 11.9 | 19.4k | $1.7bn |
  | 2016 | 4538 | 0.202% | 9.1 | 17.7k | $1.6bn |
  | 2017 | 5798 | 0.126% | 7.3 | 19.5k | $2.3bn |
  | 2018 | 6966 | 0.364% | 25.3 | 28.8k | $4.0bn |
  | 2019 | 7685 | 0.200% | 15.4 | 27.9k | $4.3bn |
  | 2020 | 10376 | 0.669% | 69.4 | 35.9k | $7.5bn |
  | 2021 | 14554 | 0.251% | 36.5 | 37.1k | $10.8bn |

  The last 30 minutes carry ~10% of RTH NQ volume. Volta has no dollar gamma for 2014-21 (gex_history/options_pack are
  scale-free per unit of open interest; total OI is not in the repo). The only dollar gamma in the repo is
  ndx_history.csv (QQQ+NDX, Oct-Dec 2026, median combined -$7.3bn per 1%): positioning, not prices, used here only for
  ORDER OF MAGNITUDE. A 1% rest-of-day move with -$5bn/1% short gamma implies ~$5bn of hedge flow, i.e. of the same
  order as the entire last-30-minute NQ dollar volume of 2020-21 (QQQ and the cash stocks absorb part of it, so the NQ
  share is smaller). The mechanism is therefore large enough in principle to move prices.
- Costs (market in at 14:30, market out at the 15:00 close): 0.25 pt commission + 1 tick in + 1 tick out = 0.75 pt
  per round trip. Against sd_L30 of 7-70 pts. A plausible predictive correlation of ~0.05-0.10 gives a sign-strategy
  gross edge of about rho*sd*sqrt(2/pi) = 0.04-0.08 sd per trade: ~0.3-0.6 pt in 2014-17 (BELOW the 0.75 pt cost) and
  ~1.5-5 pts in 2020-21. Prediction before testing: even if the effect is real, a tradeable edge exists only in the
  high-price/high-vol years, and the per-trade edge in R (1R = causal sd of the last 30 minutes in points) will be near
  the ~0.05R threshold. If it is below, that is the result.

### 3. Pre-registered tests (all on sessions 2014-01-03 .. 2021-12-31)
Definitions (bars are 1-minute, index 0 = 08:30 CT; C[359] = close of 14:29 bar = price at 14:30; C[389] = 15:00 close):
- prev_close = C[389] of the previous session if it is the same contract (sym), else the session is dropped (rolls).
- Target r_L30 = ln(C[389] / C[359]).
- Predictors: ROD = ln(C[359]/prev_close) [PRIMARY]; FH = ln(C[29]/prev_close) (Gao: first half hour incl. overnight);
  OD = ln(C[359]/O[0]) (open to 14:30); ON = ln(O[0]/prev_close) (overnight only).
- Early-close sessions: dropped if 14:30-15:00 volume < 10% of the median of the previous 20 sessions.
- Gamma, known at the previous close (row of the latest date < session date): gexn (gex_history.csv, QQQ, sign < 0 =
  dealers short gamma), gex_rank (brain_memory.csv, 0-1 vs past year), gex_near7 (options_pack.csv).
- Vol scale s = strategy_lab ewma_sd (known before the session).

H1 (intraday momentum exists): OLS z_L30 on z_pred. Statistic: slope b. Inference: Newey-West (5 lags) t, stationary
block bootstrap over sessions (mean block 5, 2000 reps) 95% CI, permutation p (pair predictors with shuffled targets,
2000 reps), slope per year. Variants (FDR family): ROD, FH, OD, ON on z-scale + ROD on raw returns = 5 tests.
SUPPORTED if ROD slope > 0, bootstrap CI excludes 0, BH q < 0.05 within the 9-test family, > 0 in >= 6 of 8 years,
AND it beats the time-shift placebos.
Placebos (not in the family): same regression at a pseudo-close: prev_close -> 12:00 predicting 12:00-12:30, and
prev_close -> 13:30 predicting 13:30-14:00. Mechanism says the close is special: the 14:30 slope should exceed both.

H2 (hedging dose-response): z_L30 = a + b*z_ROD + c*z_ROD*S + d*S, S = short-gamma indicator / dose.
Variants (FDR family): (a) S = 1[gexn < 0]; (b) S = 1 - gex_rank (continuous dose); (c) S = 1[gex_near7 < 0];
(d) = (a) with a vol control z_ROD*1[atm30 above its 2014-21 median of the previous day] added (low gamma is also high
vol). 4 tests. Permutation p shuffles S across sessions (2000 reps). Dose-response: slope per gex_rank quintile,
Spearman(quintile, slope) should be negative. SUPPORTED if c > 0 with bootstrap CI excluding 0, BH q < 0.05, and
quintile Spearman <= -0.7.

H3 (cost realism, only if H1 holds): at 14:30 go sign(ROD) (and the short-gamma subset if H2 holds), out at 15:00.
Net points = side*(C[389] - O[360]) - 0.75. 1R := causal sd of the last 30 minutes in points (sqrt of mean r_L30^2 over
the previous 60 sessions, times C[359]). Report gross/net points and net R per trade with block-bootstrap CI, per year,
a random-side placebo (same days, random side, 2000 reps) and power to see +0.05R at this N.
Kill rule: net edge < +0.05R per trade, or CI includes 0 -> no family proposal (a valid negative result).

Total FDR family: 9 tests (5 H1 + 4 H2), Benjamini-Hochberg at q = 0.05. Every variant run is listed in Part B.

## PART B - results (appended after running tools/eod_hedging_study.py; raw output in research_out/eod_hedging_2014_21.json)

Sample: 1950 sessions 2014-01-03 .. 2021-12-31 (33 roll days dropped; early-close days are already absent from
strat_bars, so the volume filter dropped 0). Gamma readings available on 1931 of them. Bootstrap/permutation: 2000 reps.

### Deviations from Part A (logged, not hidden)
1. First run's H2 permutation shuffled the product column z_ROD*S instead of the label S (wrong null, p = 0.0005);
   fixed to shuffle S and rebuild the product. Both runs are reported; only the fixed one is used.
2. The y-shuffle permutation for H1 ignores volatility clustering (pairs calm targets with wild predictors), so on raw
   returns it is far too narrow (H1_ROD_raw: perm p 0.0005 vs NW t 1.71 and a bootstrap CI that includes 0).
   Part A did not say which p feeds BH; the HAC (Newey-West) one-sided p is used, and BH on the permutation p is also
   reported. Neither changes a verdict.

### H1 - intraday momentum into the close: NOT SUPPORTED
| variant (z-scale unless noted) | slope | NW t | 95% bootstrap CI | perm p | years > 0 of 8 | BH q (NW) |
|---|---|---|---|---|---|---|
| ROD -> L30 (primary) | +0.0019 | 0.19 | [-0.017, +0.021] | 0.36 | 4 | 0.55 |
| FH (first half hour) -> L30 | -0.0136 | -1.13 | [-0.038, +0.011] | 0.96 | 2 | 0.87 |
| OD (open -> 14:30) -> L30 | +0.0075 | 0.68 | [-0.013, +0.030] | 0.12 | 4 | 0.37 |
| ON (overnight) -> L30 | -0.0073 | -0.53 | [-0.033, +0.020] | 0.80 | 3 | 0.79 |
| ROD -> L30, raw returns | +0.0247 | 1.71 | [-0.003, +0.055] | 0.0005* | 4 | 0.26 |
(*invalid null, see deviation 2.) Primary per-year slopes 2014-21: -0.002, +0.006, -0.011, +0.002, +0.070, -0.023,
+0.024, -0.051. No upward trend over years (Spearman -0.19), so no sign of a growing leveraged-ETF footprint either.
Placebos: prev close -> 13:30 predicting 13:30-14:00: +0.0040 (CI [-0.007, +0.014]); prev close -> 12:00 predicting
12:00-12:30: -0.0135 (NW t -2.29, CI [-0.026, -0.002]) - midday mean reversion, a side observation, not a finding.
Reading: on a volatility-normalised basis NQ shows no end-of-day continuation in 2014-21. The raw-return slope is
positive only because 2018 and 2020 (the biggest moves) carry it.

### H2 - stronger when dealers are short gamma: NOT SUPPORTED (direction consistent, not significant)
| variant | extra slope when short gamma (c) | NW t | 95% bootstrap CI | perm p (fixed) | BH q (NW) |
|---|---|---|---|---|---|
| (a) S = 1[gexn < 0] (54% of days) | +0.026 | 1.38 | [-0.011, +0.064] | 0.070 | 0.26 |
| (b) S = 1 - gex_rank (dose) | +0.051 | 1.35 | [-0.020, +0.127] | 0.061 | 0.26 |
| (c) S = 1[gex_near7 < 0] | +0.018 | 0.97 | [-0.017, +0.057] | 0.155 | 0.30 |
| (d) = (a) + high-vol control | +0.020 | 1.04 | [-0.017, +0.057] | 0.157 | 0.30 |
Slope by gex_rank quintile, lowest to highest gamma: +0.019, +0.011, -0.003, -0.008, -0.035 (Spearman -1.0; ~387
sessions each). Split: gexn < 0 slope +0.012 (1034 sessions), gexn >= 0 slope -0.014 (897).
Reading: every estimate has the sign the mechanism predicts and the quintile ordering is perfectly monotone, but no
interval excludes zero and nothing survives FDR. The SE of the interaction is ~0.019 z-units: 2014-21 cannot resolve
an effect of this size.

### Exploratory (post-hoc, after seeing H2; NOT evidence, logged for the multiple-testing count)
- X1: H2(a) on raw returns: c = +0.051, NW t 2.32, CI [+0.009, +0.093], perm p 0.025.
- X2: X1 without 2020: c = +0.022, NW t 1.41, CI [-0.007, +0.053].
BH over all 11 tests: smallest q = 0.11 (X1). The only "significant" version leans on 2020 and was chosen after
looking. It is a lead for a better-powered sample, not a result.

### H3 - cost realism (run for information although H1 failed): below the 0.05R bar
Trade: sign(ROD) at the 14:30 bar open, out at the 15:00 close, 0.75 pt round-trip cost; 1R = causal sd of the last 30
minutes (median 14.1 pts).
| | trades | gross pts | net pts | gross R | net R (95% CI) | random-side p | power for +0.05R |
|---|---|---|---|---|---|---|---|
| every session | 1909 | +1.17 | +0.42 | +0.036 | -0.028 [-0.090, +0.032] | 0.10 | 49% |
| only gexn < 0 | 1029 | +2.01 | +1.26 | +0.076 | +0.017 [-0.076, +0.120] | 0.052 | 25% |
Per-year net R (every session): -0.05, -0.12, -0.11, -0.16, +0.18, -0.05, +0.11, -0.03 (2014..2021). Costs are
~0.05R per trade at the median 1R, so even the short-gamma subset's gross +0.076R leaves ~+0.02R net - the same
friction story as F10's 2014-21 years (Expert review 4). Net points are positive (+0.42 / +1.26) only because 2020's
large points dominate the average; per unit of risk the edge is not there.

### Conclusion
- H1 NOT SUPPORTED: no vol-normalised end-of-day continuation in NQ 2014-21 (slope +0.002, CI [-0.017, +0.021]).
- H2 NOT SUPPORTED: the short-gamma interaction has the predicted sign in all 4 variants and a monotone quintile
  dose-response, but CI includes 0 everywhere (best BH q 0.26; post-hoc raw version q 0.11, driven by 2020).
- H3: below the kill rule (net -0.028R, short-gamma +0.017R, both CIs include 0). No family proposal.
- What would settle it: dollar gamma per day (to test flow / volume instead of a sign) and more sessions with large
  short-gamma exposure. Volta has neither for 2014-21: gexn is per unit of open interest and total OI is not in the
  repo (options_daily build log ends in a 404). Filed as a data wish. 2022+ (0DTE era) is reserved for validation.

### Reusable output
- tools/eod_flow_table.py -> session_table.csv columns y_rod_return, y_last30_return, y_eod_cont, y_last30_vol_share,
  k_eod_beta120, k_last30_vol_share20 (p_ copies automatic); lookahead test tests/test_eod_flow_table.py.
- tools/eod_hedging_study.py reproduces every number above (discovery window hard-coded to 2021-12-31).
