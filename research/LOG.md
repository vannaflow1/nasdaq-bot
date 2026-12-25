# Research log

## Round 1, 2026-12-25: audit of Volta
| Task | Result | Evidence | Status |
|---|---|---|---|
| Statistics audit | Family error limits add up to 0.23; F10/F12/F13 reuse seen years; power scoreboard runs at alpha 0; daily forward checks give 6.2% instead of 5.1% false confirmations | core/STATS_AUDIT.md, confirmed by red team | Defects open |
| Data audit | Contract roll inside the 14 Dec session; almost certainly false print 30 Oct 14:03 CT; forward days 12 and 23 Nov skipped; no news slippage in forward tests | core/DATA_AUDIT.md, confirmed by red team except the 58 to 56 trade effect | Defects open |
| Operations audit | Old search exhausted (111 December commits, 0 new); nightly session's option series unused; session loop runs outside market hours | ops/OPS_AUDIT.md, confirmed by red team | Needs owner decision |
| Domains | Auctions, insider filings, COT first; all have weak power or missing data | domains/ | No hypothesis tested |
| New tools | ledger, stats, dataquality | tests/test_research_*.py | Red team found 5 serious faults; fixed and covered by tests |

Not checked: official forward reruns (proxy feed blocked), run times and billing, a second source for the 30 Oct print.

## Decisions after round 1, 2026-12-25 (released as v4.0)
New tools merged. Off: NQ strategy search, option snapshots, Gemini agent, NQ idea tests with self-check, scheduled Claude sessions.
Bad-price rule drafted in `proposals/`, waiting for the owner. First research area: Treasury auctions.
