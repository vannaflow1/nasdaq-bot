# Deep research 2026-12-12 - Area 2: volatility as an asset (jumps vs diffusion, implied vs realized, VRP)

Session: Claude deep-research session. Rotation: the only earlier note is 2026-12-10 (area 1, option-hedging flows),
so area 2 is allowed. Status of this file: PART A (mechanism, derivation, pre-registered tests) was written and committed
BEFORE any outcome relation was computed. Only predictor-side descriptive numbers (jump frequency, jump share) were
looked at before Part A. PART B (results) is appended afterwards. Discovery data only: NQ sessions 2014..2021-12-31.

## PART A - pre-registration

### Why this question
Volta's range forecast and every stop in strategy_lab are scaled by a volatility forecast built from DAILY inputs
(implied move l_impl, high-low ranges l_rng/l_rng5/l_rng20). Earlier library tests of jump flags and HARQ-style terms
(library: Andersen-Benzoni-Lund, Bollerslev-Hood-Huss-Pedersen) used the daily high-low range as the volatility measure
and found nothing. Nobody in this repo has yet used the 1-minute bars to build REALIZED measures (5-minute realized
variance, bipower variation, a formal jump test). Those are the measures the forecasting literature is built on.
Paper in the repo: Liu & Maheu (2008), "Forecasting Realized Volatility: A Bayesian Model Averaging Approach"
(knowledge/papers/openalex_W2088102267.txt): log-HAR models of realized volatility with bipower variation and a jump
term (QV = integrated variance + sum of squared jumps; jump part estimated by RV - BV). Other references are cited by
name only (no text in the repo, so no numbers are quoted from them): Barndorff-Nielsen & Shephard (2004, 2006),
Huang & Tauchen (2005), Corsi (2009, HAR), Andersen, Bollerslev & Diebold (2007, HAR-CJ), Bollerslev, Tauchen & Zhou
(2009, variance risk premium), Patton (2011, QLIKE).

### 1. Mechanisms
- M1 (jumps are not persistent; diffusive variance is). Diffusive (continuous) variance is produced by order flow from
  traders with different horizons (intraday market makers, daily CTAs/vol-targeters, weekly-monthly asset managers):
  each group's activity responds to the volatility it sees over its own horizon, which creates the long-memory HAR
  cascade. A JUMP is a discrete repricing to a discrete piece of information (a data release, a headline, the opening
  auction absorbing overnight news): once it is priced, it does not by itself generate more trading tomorrow.
  So, holding today's total realized variance fixed, the more of it that came from a jump, the LOWER tomorrow's variance.
  Dose element: scheduled-event jumps (red-folder releases, FOMC) resolve uncertainty and should be even less persistent.
- M2 (options know the calendar and price risk). Option prices are set by dealers who must be paid to warehouse
  variance risk (variance risk premium) and who know tomorrow's scheduled events. Implied variance = expected variance +
  premium. So implied vol should carry forward-looking information that backward-looking realized measures lack
  (especially before scheduled events), and realized measures should carry the recent-path information an implied
  quote only partly reflects. Each should add to the other in forecasting.
- M3 (VRP as a price of risk). When the implied-minus-expected variance gap is high, risk-bearing capacity of option
  sellers/intermediaries is scarce and required returns on the index are high (Bollerslev-Tauchen-Zhou mechanism):
  VRP_t should predict POSITIVE subsequent NQ returns. The literature finds it at monthly-quarterly horizons; at 1-5 days
  it is expected to be much weaker.

### 2. Derivation and size (predictor-side numbers only, computed before any outcome)
Measures per regular session (08:30-15:00 CT, tools/realized_vol_table.py): 5-minute returns averaged over the 5 grid
offsets (RV, BV, TQ); ratio jump statistic z = ((RV-BV)/RV) / sqrt(theta/78 * max(1, TQ/BV^2)), theta = (pi/2)^2+pi-5,
on the single 08:30-anchored grid (first version wrongly put the subsampled RV/BV into this statistic: its variance is
for one grid, so it found only 5 jump days in 8 years; fixed before any outcome was looked at). Jump J = (RV-BV)+ when
z > 3.09 (99.9%), C = RV - J.
2014-21 (1983 sessions): 75 jump days (3.8%; per year 1.6%-5.3%); jump share of RV on jump days averages 18%; jumps are
0.67% of total RTH realized variance. 24 of the 75 jump days have their largest 5-minute move in 08:30-08:35 (opening
auction). Jump-day rate: 4.4% on red-folder sessions vs 3.5% otherwise; 4 of 61 FOMC days. Median RTH realized vol
0.4-1.0% per year = ~41 NQ points.
- H1 size: model log RV_{t+1} = a + b1 log RV_t + b5 log RV5_t + b22 log RV22_t + g JS_t, JS = J/RV. If jump variance has
  ZERO persistence, log C_t = log RV_t + log(1-JS_t) ~ log RV_t - JS_t, so g ~ -b1 (b1 is typically 0.3-0.5). If jumps
  were as persistent as diffusion, g = 0. On a jump day (mean JS 0.18) the forecast changes by at most ~b1*0.18 ~ 6-9%
  of vol; on 96% of days not at all. Expected improvement of a full-sample forecast loss: tiny (jumps are 0.7% of
  variance). PREDICTION: g < 0 may be detectable in-sample (75 events, SE large); OOS loss gain from the decomposition
  will be small and possibly not significant. The jump channel cannot be worth much to Volta; that is stated now.
- H2 size: no prior number in the repo; the encompassing coefficient on log implied move should be > 0 and the
  realized block should add to the implied-only model.
- H3 size and power: discovery OOS window 2016-2021 ~1500 sessions. SE of a daily predictive correlation ~1/sqrt(1500)
  = 0.026 -> 80% power only for |corr| >= ~0.07. A plausible daily VRP-return correlation is below that, so H3 is
  expected to be UNDERPOWERED. A sign trade held 1 day costs 0.75 pt vs a daily sd of ~100+ pts (< 0.01 sd); a 0.05R
  edge needs corr ~0.06. Weekly (non-overlapping 5-day, ~300 obs): SE ~0.058.

### 3. Pre-registered tests (sessions 2014..2021 only; nothing from 2022 on)
Data alignment: realized measures of session t (known at its 15:00 CT close); brain_memory row of date t (l_impl,
l_rng, l_rng5, l_rng20, known at the close of t; target y_rng = range of the next session); next session t+1 in
strat_sessions order is the target session. Gaps where the brain's next date != the next strat session are dropped.
OOS scheme: expanding-window OLS refit every session, first forecast 2016-01-04 (>= ~2 years of training), last 2021-12-31.
Primary forecast loss: QLIKE on variance, F = exp(log-forecast + s^2/2), s^2 = in-sample residual variance; secondary
(reported, not in the FDR family): MSE of log RV. Diebold-Mariano with Newey-West (5 lags), one-sided.
Inference for regressions: OLS with Newey-West (10 lags) t, one-sided p in the predicted direction; stationary block
bootstrap over sessions (mean block 10, 2000 reps) 95% CI; per-year estimates.

H1 (jumps are less persistent than diffusion)
- H1a: g < 0 in log RV_{t+1} = a + b1 lrv1 + b5 lrv5 + b22 lrv22 + g JS_t (in-sample 2014-21).
- H1b: dose without the threshold: same with RJ_t = (RV-BV)/RV (continuous relative jump) instead of JS: coefficient < 0.
- H1c: OOS QLIKE of HAR-CJ (log C1, log C5, log C22, log(1 + J/RV22)) < HAR-RV (log RV1, RV5, RV22).
- H1d: scheduled-event jumps less persistent: in H1a add JS*E, E = 1[red-folder release in session t or FOMC day];
  coefficient on JS*E < 0. (24+ events: low power, stated.)
- Placebo H1: permute JS across sessions within deciles of RV_t (500 reps): the real g must be in the lower 5% tail.
H2 (implied and realized information)
- H2a: in-sample: coefficient on l_impl > 0 in log RV_{t+1} = HAR-CJ + d * l_impl.
- H2b: OOS QLIKE: HAR-CJ + l_impl beats HAR-CJ.
- H2c: OOS QLIKE: HAR-CJ + l_impl beats l_impl alone (log RV_{t+1} = a + d * l_impl).
- H2d: Volta's own inputs: OOS MSE of log y_rng (the brain's next-day range target): model A = a + l_impl + l_rng +
  l_rng5 + l_rng20; model B = A + lc1 + lc5 + lc22 + lj. B beats A.
- H2e: scheduled events: OOS HAR-CJ residual (log RV - forecast) on next sessions with a red-folder release or FOMC
  minus on other sessions > 0 (realized-only models under-forecast scheduled-event days); reported with how much of
  it the + l_impl model removes (descriptive).
- Placebo H2: replace l_impl by its value 22 sessions earlier (stale options information): the H2b gain should vanish.
H3 (VRP predicts returns)
- VRP_t = l_impl_t - 0.5 * f_t, f_t = OOS HAR-CJ forecast of log RV_{t+1} (log implied move minus log forecast RTH vol;
  the overnight share of variance is a near-constant offset absorbed by the intercept).
- H3a: slope > 0 of r_{t+1} (NQ close-to-close of the next session, same contract; % ) on standardized VRP_t, 2016-21.
- H3b: slope > 0 of the non-overlapping 5-session forward return on VRP at the start of each block.
- Placebo H3: block permutation of VRP (blocks of 20 sessions, 2000 reps); report the random-side cost-check only if H3a holds.
Family: 11 tests (H1a-d, H2a-e, H3a-b). Benjamini-Hochberg at q = 0.05 on the HAC one-sided p (DM p for OOS tests).
Verdict rules: a hypothesis is SUPPORTED if its primary test (H1a, H2b, H3a) has BH q < 0.05, the bootstrap CI excludes
0, the sign holds in >= 5 of the years tested, and it beats its placebo. Every variant run is listed in Part B.
Kill rule for strategies: only H3 is directional; no family proposal unless H3a is supported AND the 1-day sign trade
clears +0.05R net. H1/H2 can only produce forecast features (they change risk scaling, not direction).

## PART B - results (appended after running tools/vol_jump_vrp_study.py; raw output research_out/vol_jump_vrp_2014_21.json)

Sample: 1983 RTH sessions 2014-01-03 .. 2021-12-31; in-sample regressions use 1961 (1891 with l_impl). OOS window
2016-01-04 .. 2021-12-31: 1389 sessions where every model has a forecast (1442 for the range test H2d, 1425 for H3a,
285 non-overlapping 5-session blocks for H3b). Bootstrap 2000 reps (stationary, mean block 10). Seed 20261212; the
script is deterministic (re-run gives identical numbers).

### Deviations from Part A (logged, not hidden)
1. The jump test was first coded with the subsampled RV/BV inside the statistic (5 jump days in 8 years); fixed to the
   single 08:30 grid BEFORE any outcome was computed (already stated in Part A).
2. H2e event definition: Part A said "a red-folder release or FOMC" for the next session; implemented as k_red_any
   (any release that day, including 07:30 CT pre-market ones) OR k_fomc_day. That makes 815 of 1389 OOS sessions
   "event" days, so the contrast is "release day vs quiet day", not "rare big event".
3. The walk-forward fit in the feature builder uses lstsq instead of solve (a jump-free simulated history is singular);
   the study script does not use that function, so no number changes.

### Results table (FDR family of 11, Benjamini-Hochberg on HAC/DM one-sided p)
| test | estimate | t | 95% bootstrap CI | years right sign | BH q |
|---|---|---|---|---|---|
| H1a jump share JS -> next log RV (pred. < 0) | -0.711 (b1 = 0.496) | -1.85 | [-1.459, +0.128] | 4 of 8 | 0.050 |
| H1b relative jump RJ = (RV-BV)/RV (pred. < 0) | -0.782 | -3.90 | [-1.190, -0.391] | 6 of 8 | <0.001 |
| H1c OOS QLIKE: HAR-CJ better than HAR-RV | -0.0008 (-0.42%: WORSE) | -1.28 | [-0.0022, +0.0005] | 2 of 6 | 0.90 |
| H1d scheduled-event jumps less persistent (JS x E) | +0.054 | +0.07 | [-1.37, +1.54] | 4 of 8 | 0.65 |
| H2a implied move in HAR-CJ (pred. > 0) | +0.834 | +7.79 | [+0.626, +1.074] | 8 of 8 | <0.001 |
| H2b OOS: HAR-CJ + implied beats HAR-CJ | +0.0216 QLIKE (+10.9%) | +6.55 | [+0.0150, +0.0289] | 6 of 6 | <0.001 |
| H2c OOS: HAR-CJ + implied beats implied alone | +0.0201 QLIKE (+10.3%) | +3.45 | [+0.0085, +0.0321] | 5 of 6 | 0.001 |
| H2d OOS: realized block added to Volta's range inputs (log y_rng MSE) | +0.0061 (+4.2%) | +3.47 | [+0.0027, +0.0093] | 5 of 6 | 0.001 |
| H2e realized-only under-forecast on release days (log RV) | +0.140 | +4.32 | [+0.079, +0.198] | 6 of 6 | <0.001 |
| H3a VRP -> next-day NQ return (% per sd) | +0.028 (corr 0.021) | +0.81 | [-0.032, +0.092] | 4 of 6 | 0.29 |
| H3b VRP -> next 5-session return (% per sd) | -0.180 (corr -0.069) | -1.13 | [-0.555, +0.232] | 2 of 6 | 0.90 |

Per-year detail: H1a JS slope 2014-21: -1.81, -1.56, +1.21, +0.72, +0.36, -1.81, -0.44, +0.97. H1b: +0.11, -1.08, -1.10,
+0.31, -0.64, -1.41, -1.39, -0.54. H2a l_impl: 0.35, 0.66, 1.10, 0.62, 1.68, 1.38, 1.77, 1.61. H2b QLIKE gain 2016-21:
+0.019, +0.009, +0.024, +0.017, +0.031, +0.030. H2c: +0.041, +0.033, +0.025, +0.029, +0.007, -0.013. H2d: -0.004,
+0.010, +0.010, +0.006, +0.003, +0.012. H2e: +0.20, +0.07, +0.09, +0.14, +0.15, +0.17. H3a: -0.029, +0.067, -0.022,
+0.041, +0.021, +0.020.
Secondary loss (log-RV MSE, not in the family): H1c -0.0020 (t -1.71, HAR-CJ worse), H2b +0.033 (t 7.58), H2c +0.043 (t 4.36).
Placebos: H1a JS permuted within RV deciles (500 reps): p = 0.016 (null sd 0.357). H2b with l_impl 22 sessions stale:
gain -0.0003 QLIKE (t -0.97) - the implied gain disappears, so it is the fresh option information, not a level effect.
H3a block permutation (20-session blocks): p = 0.21.

### Exploratory (post-hoc, after seeing the family; NOT evidence; logged for the multiple-testing count: 4 more tests)
- X1 HAR on bipower variation (log BV1, BV5, BV22) vs HAR-RV, OOS QLIKE: +1.1% (t 2.01, CI [+0.0002, +0.0043]).
- X2 HAR with realized power variation, (sum|r_5m|)^2, as the daily term (Liu & Maheu's preferred predictor): +1.3% (t 1.43, CI incl. 0).
- X3 adding a calendar dummy (release/FOMC next session) to HAR-CJ + implied: +0.8% (t 1.58, CI incl. 0).
- X4 VRP level 2014-21 (QQQ, 1963 days): mean implied variance / mean realized squared next-day return = 0.92 (the
  implied move converted with E|r| = 0.798 sigma, which understates sigma under fat tails, so this ratio is biased
  down); median |move| / implied move = 0.77; 61% of days move less than the implied move. The 1-day premium is in
  the median, and the tails eat it in the mean.
With the 4 exploratory tests BH over 15 tests would keep every family result that is q < 0.05 above (smallest X p is 0.022).

### Reading
- H1 NOT SUPPORTED as pre-registered (primary H1a: q 0.050 at the line, CI includes 0, right sign in only 4 of 8
  years). The point estimate (-0.71, about -1.4 x b1) says significant jumps carry no persistence at all, and the
  within-RV-decile placebo agrees (p 0.016), but 75 jump days cannot pin it down. The decomposition does NOT improve
  out-of-sample forecasts (H1c: HAR-CJ 0.4% worse than plain HAR) - exactly the size argument in Part A: jumps are
  0.7% of RTH variance. H1b (unthresholded (RV-BV)/RV) is strong, but RV-BV is mostly measurement noise on no-jump days,
  so H1b says "bipower variation measures persistent volatility better than RV" (X1 agrees, +1.1% OOS), not "jumps
  mean-revert". H1d (event jumps): untestable with 24 event-jump days.
- H2 SUPPORTED. Options and realized measures each add to the other out of sample (+10.9% and +10.3% QLIKE), every
  year for H2b, stale-implied placebo dead. Release days are under-forecast by realized-only models by ~0.14 in log
  variance (~7% in vol), every year, and the implied move removes only ~7% of that gap (0.140 -> 0.131): the QQQ
  1-day implied move prices the release mostly into the overnight/close-to-close move, not into RTH variance.
  For Volta: adding the realized block (log C1, C5, C22, jump) to the brain's own range inputs (l_impl, l_rng, l_rng5,
  l_rng20) cuts the out-of-sample log-range RMSE from 0.380 to 0.372 (-4.2% MSE), 5 of 6 years.
- H3 NOT SUPPORTED (and underpowered, as predicted in Part A): VRP -> next-day return corr 0.021 (t 0.81, placebo p
  0.21); 5-day slope has the wrong sign. No directional strategy, no family proposal; the H3 cost check was not run
  (the Part A rule runs it only if H3a holds).
- Mechanism summary: the variance-risk / calendar channel (M2) is real and large in forecasting terms; the jump
  channel (M1) is real in sign but too small to matter at 5-minute RTH resolution; the risk-price channel (M3) is
  invisible at 1-5 days.

### What this means for Volta (no trading change made here)
- Volatility forecasts drive range forecasts and stop sizes. A ~4% lower range-forecast MSE is a risk-scaling
  improvement, not a directional edge; it can only matter through stop/target sizing, which F10's frozen forward test
  must NOT change. Any use is a NEW candidate (filed as a wish), validated on 2022+ by the owner's rules.
- 2022+ was not looked at. The 0DTE era may change both the jump share and the implied-vs-realized relation.

### Reusable output
- tools/realized_vol_table.py -> session_table.csv columns y_rv_vol, y_cv_vol, y_jump_share, y_jump_day, k_cv_vol5,
  k_cv_vol22, k_harcj_vol, k_rvfc_vol (p_ copies automatic); lookahead test tests/test_realized_vol_table.py.
- tools/vol_jump_vrp_study.py reproduces every number above (END hard-coded to 2021-12-31).
