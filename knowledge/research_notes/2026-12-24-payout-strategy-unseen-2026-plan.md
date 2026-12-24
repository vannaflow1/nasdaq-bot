# Unseen-data check of the payout strategy: plan written before looking (24 Dec 2026)

- **Question:** does the published noise-band rule, unchanged (`tools/paper_replication.py`, 14 sessions, multiplier 1, VWAP/band exit, 0.8 bp cost), still earn money on NQ in February to mid-October 2026? Volta has no bars for these months, so no family and no tuning has touched them.
- **Data:** TradingView NQ1! regular-session 30-minute bars. The rule only decides and fills on the half hour, so 30-minute bars carry every price it needs. VWAP is approximated from 30-minute typical prices. Roll days get no trade. First the same bars are compared with Volta's own 1-minute results wherever the two overlap.
- **Verdict on the average net result per session:** at least +1.7 bp (half of 2014-2021) = still alive; zero or below = not confirmed; in between = unclear.
- **One look, no variants.** Raw bars stay out of the repository.
