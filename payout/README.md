# Volta 5: the payout engine

One question decides everything: **which idea brings more cash out of prop accounts, sooner, after all fees?** Sharpe, win rate and pass rate only matter if they raise that number.

| File | What it does |
|---|---|
| `engine.py` | Lives whole accounts: evaluation, funded, payouts, blown, next one. Every fee counts. |
| `strategies.py` | Turns a strategy into a table of days. New strategies are registered here. |
| `score.py` | The judge. Searches account, strategy mix and risk, and writes the leaderboard. |
| `forward.py` | Nightly paper test of the frozen policies. No orders. |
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
The days used are only those between the first and the last trade in the file, so sealed years stay sealed.

**Gate:** together with the best policy it adds at least $250 a year, brings at least $500 a year of edge money alone, and stays positive with two points more cost. Passing the gate is not proof. It earns the next step: red team, confirmation, exam, paper test.

## Not modelled
Denied payouts beyond a flat 5%, reviews, live accounts after five payouts, and several accounts copying the same trades.
Policies pass through many accounts a year: read `cushion_needed` before dreaming about the average.
