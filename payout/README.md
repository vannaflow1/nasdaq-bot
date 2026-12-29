# Volta 5: the payout engine

One question decides everything: **which idea brings more cash out of prop accounts, sooner, after all fees?** Sharpe, win rate and pass rate only matter if they raise that number.

| File | What it does |
|---|---|
| `engine.py` | Lives whole accounts: evaluation, funded, payouts, blown, next one. Every fee counts. |
| `strategies.py` | Turns a strategy into a table of days. New strategies are registered here. |
| `score.py` | The judge. Searches account, strategy mix and risk, and writes the leaderboard. |
| `forward.py` | Nightly paper test of the frozen policies, and the daily gap limit for the NinjaTrader simulation. No orders. |
| `audit.py` | Checks the engine itself: where every dollar comes from, no and negative edge, thrown coins, worse costs, refused payouts, budgets. |
| `data.py` | The only door to prices for new ideas. Locks the sealed years. |
| `knowledge/payout/ideas.json` | Every idea and its status. |
| `knowledge/payout/plans.json` | Account rules, and which of them were read on the firm's own pages. |
| `knowledge/payout/leaderboard.json` | The best policy per account. |
| `knowledge/payout/forward_rules.json` | Rules of the paper test. **Frozen**, guarded by a test. |

## Three edge levels, always shown together
- **Half edge** is the planning case, because everything was picked on days that were seen before.
- **No edge** is the control. What is left there comes from the account's rules and can vanish when a firm changes them.
- **Two points worse** shows what bad fills do.

"Edge money" is half edge minus no edge: the part the strategy itself brings.

## Judge a new idea
Write its trades to a file, one row per day and `leg` (first trade of the day = leg 0, second = leg 1):
```
date,stop,result,low,peak,leg
2019-03-04,40,44,-15,44,0
```
Points at today's price level (NQ 28,128), result before costs, 2 points of cost are added. Other markets: points = dollars per micro contract divided by 2 (micro gold $10 a point, micro oil $100 a point), at today's price
level, with their own cost in an extra column `cost`. Then:
```
pip install -r requirements.txt numba
python -m payout.score --trades my_idea.csv --name my_idea
```
Trades outside 2017-2019 are refused, unless the idea has the right status in `ideas.json` (`--stage CONFIRMATION` or `--stage "FROZEN EXAM"`).

**Gate:** together with the best policy it adds at least $250 a year, brings at least $500 a year of edge money alone, and stays positive with two points more cost. Passing the gate is not proof. It earns the next step: red team, confirmation, exam, paper test.

## Is the engine right? (Volta 5.1)
`python -m payout.audit` (half a minute). `tests/reference_accounts.py` is a second set of account rules written separately; both agree on every event of every account.
**Where money without an edge comes from:** a lost account costs its fee, its trading loss stays with the firm. In the no-edge case trading makes about $0 a year, the firm absorbs about $36,000 of simulated losses, and about
$29,000 of simulated profit is given up when evaluations are passed. The rest pays the payouts. At the list price of $153 instead of $107 that money is gone. It is a discount effect, not an edge.

## What "$750" means
The most a **single day's single trade** may lose, costs included. Contracts = floor($750 / (2 x (stop + cost))), at most 40 micros and never beyond the plan's daily loss limit. It is not the firm's daily loss limit ($1,000 on Builder) and not
an account allocation. It is 37.5% of the account's $2,000 loss limit: three losses in a row end an account.

## Limits of the engine
- Refused payouts are a setting (`deny`), not a forecast: nobody knows the real rate. The standard is a flat 5% that never arrives.
- The 48-hour wait before the first Builder request, live accounts after five payouts, and copying to several accounts are not modelled.
- Read `cushion_needed` and `year_middle` before the average.
