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
