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
