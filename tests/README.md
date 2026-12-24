# Volta's self-check (tests)

Plain words: these are small automatic checks that run whenever the code changes (and once a night). Each one
feeds a piece of Volta a made-up situation with a known right answer and fails loudly if the answer changes.
They do not test whether a strategy makes money - they test that the machine does what it says.

Run them all:  `python -m unittest discover -s tests -v`   (about a minute)

| File | What it protects |
|---|---|
| `test_integrity.py` | frozen files and ledgers unchanged; every registered family still matches its frozen fingerprint; the alpha budget numbers |
| `test_status_merge.py`, `test_commit_helper.py` | two jobs saving at the same time never overwrite each other; a refused upload is retried |
| `test_bias.py` | the bias band rule; while paused nothing is ever posted but every check is still logged |
| `test_watchdog.py` | the watchdog flags a missing run or a missing result, skips holidays, alerts once not every hour |
| `test_scoreboard.py` | the weekly scoreboard counts right and labels small samples |
| `test_prop_sim.py` | the prop-account simulator: a losing strategy never gets paid, a blown account stops, fees are charged |
| `test_core_math.py` | p-values, sequential-test boundaries, the F10/F13 timer agreeing with the official forward numbers, London-open clock |
| `test_prop_search.py` | result files are parked before they reach GitHub's 100 MB limit |
| `worker/backstop.test.mjs` (Node) | the Cloudflare backstop starts only jobs GitHub really skipped, never on weekends, never without a token |
| `test_chain_vanna.py` | the intraday vanna proxy: vanna equals the slope of delta in vol (calls and puts), time runs to the 16:00 New York close |
| `test_cboe.py` | options downloads fall back to the Cloudflare relay when CBOE refuses GitHub |
| `test_options_daily.py` | the daily options table: GEX sign, ATM IV, term ratio, skew, rank looks only backwards |
| `test_plan_risk.py` | the plan halves size on ELEVATED/HIGH days even after Volta's XP level is saved, and when today's risk level is missing |
| `test_outlook_size.py` | the outlook's points follow today's volatility; the log and scoreboard keep old and new quotes apart |
| `test_eval_decision.py` | the eval calculator uses today's stops and Lucid's current Flex rules, and recomputes when it should |
| `test_payout_policy.py` | the payout strategy: account rules, no look-ahead, no payout value out of thin air, the paper test waits and retires as written; the account comparison pays only above the buffer and applies intraday trails |
| `test_sim_inputs.py` | the stop input published for the SIM script is the same number the forward test uses |

If a test fails after a change, the change broke something: undo it or fix it before trusting Volta's output.
