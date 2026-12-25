# Volta versions

How the numbers work: the first number changes when Volta's purpose changes (3 -> 4), the second when something useful is
added or repaired (4.0 -> 4.1). Daily data updates get no version. Versions before 4.0 were numbered afterwards, on
25 Dec 2026, from the project notes.

## 4.0 - Research Lab (25 Dec 2026) - current
Purpose: find real, explained effects outside NQ price patterns. First area: US Treasury auctions.
- New: one record of every test, shared statistics tools and automatic data checks (`research/core`).
- New: audit of the whole system by separate agents, then checked by a red team (`research/LOG.md`).
- Off: NQ strategy search, option-chain snapshots, Gemini coding agent, automatic NQ idea tests and self-check, and all
  scheduled Claude sessions.
- Unchanged: F10, F12 and F13 forward tests, price archive, Discord briefings.
- Known faults, not fixed yet: a contract roll inside the 14 Dec session, a suspect price on 30 Oct, two skipped forward
  days (12 and 23 Nov), no news slippage in forward tests, power scoreboard stuck at 0%.
- No proven edge.

## 3.2 - Reliability (15 Nov 2026)
Repaired a search that had saved nothing for three weeks. Added the watchdog, weekly scoreboard and automatic tests.
Paused the /bias direction call.

## 3.1 - Edge first (21-22 Oct 2026)
After outside reviews: ranks strategies by edge per trade, tests ideas as families, starts the first forward test (F10).
F12 and F13 followed.

## 3.0 - Prop mission (20 Oct 2026)
Purpose: find an automated strategy that passes prop-firm evaluations. Added the prop simulator, strategy search and
virtual account.

## 2.0 - Learning (19 Oct 2026)
Reads research papers and tests their ideas. Added the neural network for the day's range.

## 1.0 - Briefing bot (18 Oct 2026)
Daily Nasdaq briefing with option gamma, news and events, running in the cloud. Renamed Volta.
