# Volta 6: the research operation
Agents with their own field work in parallel, all through one locked price door, one common test and one book each. A manager follows up the best leads, an independent reviewer attacks everything.
1. Search first: `python -m volta6.search "your idea"`. 2. Ask `harness.trades_needed(edge)` whether the test can see the edge at all. 3. `registry.register(...)`. 4. `harness.run(...)` and `harness.gate(...)`. 5. `registry.verdict(...)`. 6. `python -m volta6.board`.
Rules for agents: `research/volta6/CHARTER.md`. Results: `knowledge/volta6/REPORT.md` and `LEADERBOARD.md`. Old research: `knowledge/volta6/legacy.jsonl`.
Private bars (ES, YM, RTY, ZN, VIX futures, breadth, NQ flow) are not in the repo: `VOLTA_PRIVATE` points to them, `research/volta6/data_build/` shows how they were cut from the owner's files.
