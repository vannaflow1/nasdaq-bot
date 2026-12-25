# Volta operations audit, 25 December 2026

Recommendations only; nothing was changed. One row per job is in `jobs.csv`.
Sources: this branch, `origin/main` history from 1 December, and local runs.

## Main findings

1. **The strategy search is finished but still running.** All 56 December runs of shard 1 report "0 new strategies".
   The last result row is from 17 November. 20,000 random points from the 740,880-point NQ grid were all already tested.
   755,617 strategies are stored and 0 beat the luck bar. `prop_search.py` has no early exit, so each shard loops for 155 minutes.
   107 shard-runs were committed on 1-24 December: 107 x 155 = about 16,600 runner-minutes by configuration.
2. **The live session loop never stops outside market hours.** `[ "10#$ct" -lt 820 ]` gives "integer expression expected"
   in bash, so the exit test always fails. 966 of 2,499 session commits (1-24 December) fall outside 08:20-15:25 Chicago,
   and 845 of those only change log or plan files. Fix: `[[ "10#$ct" -lt 820 ]]`, for both time tests.
3. **Gemini drafts do not finish.** 49 attempts: 2 finished, 25 out of time, 21 errors, 1 gave up. December: 0 of 11.
   The job can hold the shared `state` queue for 75 minutes. `bar-archive` waits in that queue, and a newer waiting run replaces an older one.
4. **Most nightly wishes have no user.** Of 18 December wishes: 7 done, 5 blocked, 2 need the owner, 1 merged, 3 open.
   The vanna, delta, OI-flow and IV-spread series in `tools/chain_series.py` are called only by tests and by the file itself.
5. **The idea engine has dried up on NQ.** Weeks 44-52: 391 tested, 6 promising (1.5%), 120 failed translation (31%).
   Weeks 49-52: 131 tested, 0 promising. The 6 are facts about ranges, volatility or levels, not trades. 126 papers were read in weeks 44-52.
6. **The Saturday research session gives real answers.** Three pre-registered studies in December: hedging flows not supported,
   volatility forecasting supported (its RV1 follow-up passed validation), volume reversal not supported.

## What F10, F12 and F13 need

| Input | Written by | Read by |
|---|---|---|
| `knowledge/data/archive/NQ_*.csv.gz` | bar-archive | `sealed.archive_trades` |
| `brain_preds.csv` (`l_bot`, the stop input) | evening | `sealed.nq_fc_frac` |
| `brain_memory.csv` (`gex_rank`, F12's filter) | evening, once the day is graded | `test_engine.frame` |
| Warm-up days before the archive starts | Dukascopy feed through the families job's cache | `sealed.archive_trades` |
| `knowledge/frozen/*`, `families.json`, static bars and tables | repo | `families.py` |

- Required jobs: **evening, bar-archive, families**. The watchdog and the Cloudflare backstop protect them.
- `families.py` and `volta_level.py` import `prop_search.py`; `strategy_forward.py` does so through `optimize_edge.py`. Retire the workflow, not the module.
- Retraining changes coefficients in `brain_model.json`, not `l_bot`, so it does not touch these tests.
- Families, pool review and the idea engine queue Discord messages in `announce.json`. `learn-fetch` posts them.
  Pushes made with the workflow token do not trigger `learn-post`, so stopping `learn-fetch` completely would strand messages.

## Recommendation

- **Retire:** prop-search, gemini-agent, nerd-live (session runs the same command), and finished one-offs
  (ai-test, gemini-check, nq-full-convert, spx-morning-test, proxy-nq-detail).
- **Pause:** NQ idea testing inside learn-fetch (keep the reader and posting), quantleak-reports, bias (posting already paused),
  and brain-retrain to monthly (the model did not change in December).
- **Fix:** the session exit test.
- **Keep:** everything else, above all evening, bar-archive, families, chain-snap and macro.
- **Claude sessions:** keep one weekly session, built from deep research plus the weekly review. End the nightly self-upgrade.
  The weekly session must take over exam-pass reviews and rules-watch wishes.
- **In the same commit as any pause:** edit the rules in `tools/watchdog.py` (it lists prop-search, nerd-live, volflag and bias)
  and `worker/backstop.js` (nerd-live, bias, brain-retrain). Otherwise the owner gets false alerts and the worker tries restarts.

## Speed

Measured on 2 shared CPUs, 2014-2021 NQ sessions (1,983):

| Step | Time |
|---|---|
| `test_engine.frame` | 0.10 s |
| load NQ bars | 0.14 s |
| time-entry backtest | 0.05 s |
| level backtest | 0.08 s |
| noise-band backtest | 0.21 s |
| test suite (106 tests) | 6.7 s |

Speed is not the bottleneck; ideas and data are. One cheap gain exists for families: remember two values per session,
the slippage ticks and the noise-band sigma, instead of recomputing them for every variant. Tested in a scratch copy:

| 50 variants | Trades | Before | After | Gain | Exactly equal |
|---|---|---|---|---|---|
| F10 | 127,212 | 9.9 / 10.7 s | 4.1 / 4.1 s | 2.4-2.6x | yes |
| F5 | 31,855 | 1.6 / 1.6 s | 1.1 / 1.1 s | 1.4x | yes |

Equality is `DataFrame.equals` on every variant's trades. The same functions run the forward tests, so adopt it only after an
F10/F12/F13 before/after check. The cache must reset if a market's bars are replaced.

Repo size: 746 MB checked out, of which `knowledge/prop_search` is about 390 MB. A local shallow clone took 10.9 s with a 330 MB `.git`.
Every job pays for this. After retiring the search, move its results to a release file, but first give `volta_level` and `/search` a small summary to read.

## Proposed layout

```
research/
  README.md            rules and how to add a domain
  ledger.csv           every test ever run, append-only, all domains
  core/                data loading, costs, statistics, multiple-testing control, report writer
  domains/<name>/
    README.md          mechanism, data source, costs, kill rule
    design/*.json      frozen before results are seen
    fetch.py           data collection, no model needed
    study.py           takes one design, returns one ledger row
    results/
  ops/                 this audit
```

- Raw data over a few MB stays in the Actions cache or a release, not in git.
- `ledger.csv` columns: id, domain, date registered, design hash, data window, tests in the design, effect, error, p-value,
  adjusted p-value, net of costs, verdict, commit. A check like `tools/ledger_check.py` fails if old rows change.

## Weekly cycle

1. **Daily, Actions:** `fetch.py` for each live domain. No model.
2. **Weekdays, Actions:** `research-run.yml` runs every frozen design that has no result and writes ledger rows. It exits at once if there are none.
3. **Saturday, one Claude session:** read the week's ledger rows, review exam passes and rule changes, write one conclusion, then freeze the next designs.

### Actions minutes

| | Minutes a week | Basis |
|---|---|---|
| prop-search now | about 4,800 | 107 runs x 155 min over 24 days |
| session loop outside hours | about 1,350 | 966 commits x about 4.8 min over 24 days |
| New collectors | about 125 | assumed: 5 domains x 5 days x 5 min |
| New research runs | up to 150 | assumed: 5 days x 30-minute limit |

The first two rows are estimates from commits and settings. The last two are planning assumptions; compute is small
(a 50-variant family takes about 10 s), and downloads decide the real cost.

## Not verified

- Real run times, failures and billing: `gh run list` was refused (HTTP 403). Runs that commit nothing are not counted.
- Token use of the three Claude sessions, and their saved prompts.
- Whether the repo is public, which decides if Actions minutes cost anything.
- Whether anyone reads each Discord post.
- The live forward run: the proxy feed was not called.

## Red-team additions (2026-12-25)
- The ledger is `research/ledger/trials.jsonl` plus `events/`, not `ledger.csv`.
- Pausing nerd-live or bias also breaks `worker/backstop.test.mjs`, which hardcodes them.
- `tools/watchdog.py:58` alerts separately when `knowledge/prop_search` output stops.
- Discord `/search` reads `status.json["prop_search"]` and would show old numbers.
