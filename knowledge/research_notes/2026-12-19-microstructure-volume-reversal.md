# Deep research 2026-12-19 - Area 4: microstructure from bars (liquidity price pressure vs information)

Session: Claude deep-research session. Rotation: earlier notes are 2026-12-10 (area 1, option-hedging flows) and
2026-12-12 (area 2, volatility as an asset), so area 4 is allowed. Area 3 (mechanical flows) was skipped on purpose:
its leveraged-ETF close channel was already part of the 2026-12-10 test.
Status of this file: PART A (mechanism, derivation, pre-registered tests) was written and committed BEFORE any outcome
relation was computed. Before Part A only PREDICTOR-side numbers were looked at (30-minute move sizes in points,
volume by time of day, the distribution of relative volume, and its contemporaneous rank correlation with |move|).
PART B (results) is appended afterwards. Discovery data only: NQ RTH sessions 2014-01-03 .. 2021-12-31.

## PART A - pre-registration

### Why this question
For a week Volta's daily self-check has asked the same thing in different words: "do spikes (vanna_5min, the first
15 minutes, low-gamma moves) reverse?" (diary 2026-12-14..19; ideas.csv 2026-12-18/19: DOESN'T FIT / TRANSLATION FAILED).
That is a microstructure question with a textbook mechanism that nobody in the repo has tested on the 1-minute bars:
a price move is part INFORMATION (permanent) and part LIQUIDITY PRESSURE (temporary). Which moves revert is predicted
by WHO was trading and how much, and volume is the bar-level footprint of that.

Papers:
- Choi, Larsen & Seppi (2020), "Equilibrium effects of intraday order-splitting benchmarks"
  (knowledge/papers/openalex_W3083609828.txt). Institutions work large latent parent orders through TWAP/VWAP child
  orders; market makers with a zero inventory target absorb the imbalance at a price concession. Their equilibrium
  price is S_t = D_t + g(t)*a + zeta(t)*eps*B_t: a martingale (information) plus price pressure from the aggregate
  latent imbalance a. "Aggregate latent buy (sell) imbalances lead to positive (negative) price pressure at the market
  open that then decays, i.e. trends down (up) on average, over the trading day" (their section 3, eq. 3.13).
- Cited by name only (no text in the repo, so no numbers quoted): Grossman & Miller (1988, liquidity and market
  structure), Campbell, Grossman & Wang (1993, trading volume and serial correlation), Llorente, Michaely, Saar &
  Wang (2002), Hasbrouck (1991). The CGW prediction: returns that come with HIGH volume are more likely liquidity
  pressure and revert; returns on LOW volume are more likely public information (quotes reprice without trade) and do not.

### 1. Mechanism (who trades, why, when, how much)
- Non-informational liquidity demanders in NQ: asset managers and overlays rebalancing equity beta, vol-targeting and
  CTA funds resizing, index-arb desks laying off basket risk, option dealers re-hedging, all executing large parent
  orders over minutes to hours. They are price-insensitive over the short horizon because a tracking target forces them.
- Intraday market makers / HFT liquidity providers absorb the imbalance but want to end flat; they lend their balance
  sheet only at a price concession, which is repaid (reverts) as slower liquidity providers arrive and the parent
  order finishes. Volume is high when this happens, because the parent order itself prints AND the market makers turn
  their inventory over.
- Information moves (macro data, a headline, a re-rating of rates) reprice quotes; volume rises too, but the move is
  permanent. Nothing in the bars separates the two perfectly - volume RELATIVE to the normal volume for that time of
  day is the best footprint we have. We have no order book, no trade-by-trade aggressor side and no parent-order data;
  a signed-volume proxy from 1-minute bars (tick rule / bulk volume classification) is a deterministic function of the
  bar's own return times its volume, so it adds nothing beyond "return x relative volume", which is what is tested.

### 2. Derivation and size
Let bucket k be a 30-minute RTH window (13 buckets, 08:30-15:00 CT). Its log return r_k = i_k + p_k: information i_k
(martingale) plus pressure p_k. Pressure p_k = lambda * Q_k where Q_k is net liquidity demand; a fraction rho of it
decays in the next 30 minutes. Excess volume X_k grows with |Q_k|. Then
  E[r_{k+1} | r_k, X_k] = -rho * E[p_k | r_k, X_k] = -rho * phi(X_k) * r_k,
with phi(X) = Var(p)/(Var(p)+Var(i)) given X, increasing in X. Linearised in u_k = log(relative volume):
  z_{k+1} = a + b*z_k + c*(z_k*u_k) + d*u_k + e,   predicted b <= 0, c < 0 (more volume -> bigger share of pressure
  -> stronger reversal). Dose-response: the slope of z_{k+1} on z_k falls monotonically across terciles of u_k.
  z_k = r_k / sigma_k with sigma_k = sqrt(mean of r_k^2 for the same bucket over the previous 60 sessions) (causal);
  u_k = log(V_k / median V_k over the previous 20 sessions, same bucket) (causal; known at the END of bucket k).
For the open (Choi-Larsen-Seppi): the first 30 minutes reveal the day's latent imbalance a; pressure g(t)*a decays
over the session. z_ROD (09:00-15:00 return, scaled by its own causal 60-session sigma) = a + b*z_open + c*z_open*u_open
+ d*u_open: predicted b < 0 and c < 0.

Size BEFORE looking at outcomes (predictor side, 2014-21): the SD of a 30-minute NQ move is 5-17 points (2014-17),
10-30 (2018-19) and 27-58 (2020-21) depending on the bucket; the first bucket is ~1.5-2x a midday one. Volume is
U-shaped (share of RTH volume: 08:30 bucket 16.8%, midday buckets ~5%, 14:30 bucket 9.7%). u_k has SD 0.45
(5%/95%: -0.65/+0.81), and corr_spearman(|r_k|, u_k) = 0.35 (volume and moves go together, as both channels say).
Trade economics: fade bucket k over bucket k+1, stop = 1 causal bucket-sigma. Costs (strategy_lab: 0.25 pt commission,
1-tick stop slippage, plus 1 tick entry at market) ~0.5-0.75 pt per round trip = 0.08 sigma in 2014 and ~0.02 sigma in
2021. With E|z_k| ~ 1-1.3 on the trades taken, a slope of -0.05 in the top volume tercile is only ~0.05-0.065 sigma
gross: it clears costs + 0.05R only in 2018-21. Pre-declared tradeable threshold: top-tercile slope <= -0.10 (then
~0.10-0.13R gross). Smaller but significant effects are SUPPORTED-as-mechanism, NOT tradeable.
power.py context: at F10-like trade counts a +0.05R edge is found ~5% of the time, +0.10R ~41%, +0.20R ~100%,
so anything below ~+0.10R/trade net would not survive Volta's family test even if real.
Statistical power of the measurement itself: ~1,950 sessions x 12 bucket pairs ~ 23k pairs; with session clustering
the SE of the pooled slope is ~0.007-0.01, so |c| >= ~0.03 is detectable; the open test (one pair per session,
~1,950) can only detect |b| or |c| >~ 0.06.

### 3. Pre-registered tests (sessions 2014..2021 only; nothing from 2022 on)
Sample rules: drop sessions within 2 sessions of a contract change (sym column in strat_sessions.csv) because the
volume of the tracked contract steps at a roll; drop bucket pairs with a NaN causal sigma/median (first 60 sessions).
Inference: OLS with standard errors clustered by session (primary), Newey-West by session sequence as a check;
moving-block bootstrap by blocks of 5 sessions (2000 reps) for CIs; independent observations = sessions.
Multiple testing: Benjamini-Hochberg at q = 0.10 over the FAMILY below (one-sided p in the predicted direction):

H1 (all 30-minute buckets, next-bucket reversal):
  H1.1 primary: c in z_{k+1} ~ z_k + z_k*u_k + u_k (pooled, all 12 pairs).        predicted c < 0
  H1.2 b in the same model (reversal at normal volume).                            predicted b <= 0 (tested b < 0)
  H1.3 dose-response: slope(top u tercile) - slope(bottom u tercile).              predicted < 0
  H1.4 robustness: H1.1 without bucket pairs that contain a red-folder release (bucket k or k+1, CT) or any FOMC day.
  H1.5 robustness: H1.1 excluding the open pair (08:30->09:00) and the close pair (14:00->14:30 -> 14:30->15:00).
  H1.6 horizon: c with target = the log return from the end of bucket k to 15:00, scaled by its own causal
       60-session sigma (same k), pairs k = 1..11.
H2 (open, Choi-Larsen-Seppi):
  H2.1 c in z_ROD ~ z_open + z_open*u_open + u_open.                               predicted c < 0
  H2.2 b in the same model.                                                        predicted b < 0
  H2.3 H2.1 without sessions that have a red-folder release 07:30-09:00 CT.
Placebos (must be null; not in the BH family): P1 u_k taken from a random other session (same bucket), 200 shuffles,
c distribution centred at 0; P2 target z_{k+1} from a random other session (same bucket).
Per-year stability: H1.1 c and top-tercile slope by calendar year (count of years with the predicted sign).
Trade translation (only reported, only meaningful if H1.1/H1.3 hold): fade bucket k when u_k is in its top tercile
(cut from the previous 250 sessions' u, causal) and |z_k| > 1: enter at the open of bucket k+1 against r_k, stop
1 sigma_{k+1} (causal), exit at the end of bucket k+1; R net of 0.25 pt commission, 1 tick entry, 1 tick stop slip.
Verdict rule: SUPPORTED if H1.1 passes BH and its placebo is null and >= 6 of 8 years have c < 0; TRADEABLE only if
the top-tercile slope <= -0.10 AND the translated trade is >= +0.05R net with a session-bootstrap CI above 0.

## PART B - results (appended after running tools/volume_reversal_study.py; raw output research_out/volume_reversal_2014_21.json)

Sample: 1983 sessions 2014-01-03 .. 2021-12-31; 32 contract changes -> 160 sessions in the +-2 roll window dropped;
the first 60 sessions are causal-sigma warm-up. Regressions use 1768 sessions, 21,216 bucket pairs (H1) and 1768
sessions (H2; 1127 without a 07:30-09:00 CT release). Tercile cuts of u: -0.164 / +0.178. Bootstrap 2000, placebo 200.

### Deviations from Part A (logged, not hidden)
1. Placebo P2 (target taken from another session, same bucket) is NOT a fair null for the clustered estimate: shuffling
   the target breaks the same-day volatility pairing (a wild bucket k is usually followed by a wild bucket k+1 even
   after the 60-session scaling), so its spread (sd 0.0135) is half the clustered SE (0.026). P1 (volume shuffled
   across sessions, target and z_k kept) keeps that pairing and has sd 0.030 = the clustered SE; P1 is the one read.
2. H1.2 / H2.2 were pre-registered as one-sided "b < 0"; both came out positive, so their one-sided p is ~0.96.
   Their two-sided reading (continuation, not reversal) is reported below but was not a pre-registered test.

### Results (BH family of 9, q = 0.10, one-sided clustered p in the predicted direction)
| test | estimate | clustered t | NW t | 95% block-bootstrap CI | one-sided p | BH q |
|---|---|---|---|---|---|---|
| H1.1 c: z_{k+1} on z_k x u_k (primary) | -0.031 | -1.21 | -1.29 | [-0.075, +0.015] | 0.114 | 0.58 |
| H1.2 b: slope at normal volume | +0.023 | +1.87 | +1.95 | - | 0.969 | 0.97 |
| H1.3 slope top tercile - bottom tercile | -0.012 | -0.46 | -0.42 | [-0.063, +0.044] | 0.322 | 0.58 |
| H1.4 H1.1 without release buckets / FOMC days | -0.018 | -0.66 | -0.66 | [-0.073, +0.034] | 0.256 | 0.58 |
| H1.5 H1.1 without the open and close pairs | -0.030 | -1.11 | -1.21 | [-0.079, +0.016] | 0.134 | 0.58 |
| H1.6 c, target = rest of session | +0.015 | +0.46 | +0.44 | [-0.042, +0.084] | 0.676 | 0.87 |
| H2.1 c: open 30 min x u_open -> 09:00-15:00 | -0.058 | -0.50 | -0.52 | [-0.316, +0.128] | 0.307 | 0.58 |
| H2.2 b: open 30 min -> 09:00-15:00 | +0.056 | +1.71 | +1.83 | - | 0.956 | 0.97 |
| H2.3 H2.1 without 07:30-09:00 releases | -0.027 | -0.20 | -0.21 | [-0.324, +0.214] | 0.421 | 0.63 |
Nothing passes BH (smallest q 0.58).

Dose-response (H1, slope of z_{k+1} on z_k by relative-volume tercile, clustered SE): low +0.013 (0.020),
mid +0.025 (0.015), high +0.002 (0.015). No monotone fall; the high-volume tercile does not revert at all.
Placebo P1 (shuffled volume): mean -0.004, sd 0.030; 19.5% of shuffles are <= the observed c = -0.031 (null-like).
Per year (H1.1 c): 2014 -0.009, 2015 +0.066, 2016 -0.070, 2017 +0.061, 2018 -0.171 (t -2.4), 2019 +0.075,
2020 -0.117 (t -2.9), 2021 -0.148 (t -2.0): 5 of 8 negative (rule needed >= 6). Top-tercile slope by year:
+0.052, +0.088, -0.079, +0.045, -0.026, +0.087, -0.037, -0.070 - never near the -0.10 tradeable threshold.
Per bucket pair (c, clustered t): 08:30->09:00 -0.25 (t -1.9), 10:00->10:30 -0.17 (t -2.0), 13:30->14:00 -0.14
(t -1.7); the other 9 pairs t between -1.3 and +1.2 - scattered, the kind of pattern 12 draws of noise produce.

Trade translation (pre-declared; fade a top-tercile-volume 30-min move with |z| > 1 over the next 30 minutes, stop
1 sigma): 3198 trades (~400/yr), gross -0.042R, net -0.101R, session-bootstrap CI [-0.146, -0.059]R, stop rate 47%;
net negative in every year 2014-2020 (2021: +0.002R). It loses before costs.

### Exploratory (post-hoc, after seeing the family; NOT evidence; 6 more tests for the multiple-testing count)
- E1 slope in the top decile of u: -0.010 (t -0.45); top 5%: +0.015 (t +0.50). Extreme-volume moves do not revert.
- E2 split: 2014-17 c +0.018 (t +0.59); 2018-21 c -0.086 (t -2.16), top-decile slope 2018-21 -0.045 (t -1.58).
  A sub-period chosen after looking; with 15 tests in total it does not survive any correction, and even taken at
  face value -0.045 is below the -0.10 needed to pay costs + 0.05R.
- E3 among |z_k| > 1 moves: slope +0.059 (t 1.76) in the low-volume tercile, +0.001 (t 0.05) in the high tercile.
  Large moves on THIN volume, if anything, continue a little; the CGW sign, but in the wrong place to trade a fade.

### Verdicts
- H1 (abnormal-volume 30-minute moves revert over the next 30 minutes / rest of day): NOT SUPPORTED. Primary c =
  -0.031 (CI [-0.075, +0.015]), no dose-response, placebo-like, 5/8 years. The fade translation is -0.10R net.
- H2 (Choi-Larsen-Seppi opening price pressure decays over the day): NOT SUPPORTED. The opening half hour, if
  anything, CONTINUES (b = +0.056, t 1.7, not pre-registered in that direction), and its volume adds nothing.
- Answer to Volta's recurring diary question ("do spikes reverse?"): at 30-minute resolution on 2014-21 NQ, no - not
  on heavy volume, not after big moves, not at the open. A strategy that fades spikes has to find a different
  mechanism (or a finer, order-book-level signal Volta does not have historically).

### What this means for Volta (no trading change made here)
- Stop generating "fade the spike / first-15-minute reversal" ideas without a new mechanism; this test is their
  well-powered general case (21k pairs; |c| >= ~0.05 would have been seen) and it is flat.
- The bar data cannot separate liquidity pressure from information beyond "return x relative volume". The signed-flow
  version needs aggressor-side volume (bid/ask volume per bar), which Volta has only live, not historically.

### Reusable output
- tools/volume_features.py -> session_table.csv columns y_open30_relvol, y_open30_z, y_rth_relvol, k_relvol5,
  k_amihud20 (p_ copies automatic); lookahead test tests/test_volume_features.py; described in idea_lab.COLUMNS_HELP
  and introspect.py's column list.
- tools/volume_reversal_study.py reproduces every number above except the exploratory block (END hard-coded to 2021-12-31).
